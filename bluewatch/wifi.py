"""Wi-Fi recognition: parse 802.11 management frames heard by a monitor-mode
adapter and pick out the few things worth keeping.

Listen-only, like everything else in BlueWatch: frames are read, never sent.
Only management-frame headers and information elements are looked at. Of
data frames, only the EAPOL key handshake header is read (which message of
the handshake it is), to spot PMKID/handshake harvesting; no payload. And unlike Bluetooth, ordinary networks and phones are not
stored at all; only matches are (cameras, attack tools, drones), plus alerts
for attacks that are not a device (deauthentication floods, evil twins).

The capture side lives in wifi_sniffer.py. Everything here is pure and
testable without hardware.
"""

from __future__ import annotations

import json
import re
import struct
import time
import zlib
from collections import deque
from dataclasses import dataclass, field
from typing import Optional

from .classifier import DRONE_REMOTE_ID_SERVICE_DATA_UUID, DRONE_REMOTE_ID_AD_APP_CODE

# 802.11 management subtypes
SUBTYPE_PROBE_REQ = 4
SUBTYPE_PROBE_RESP = 5
SUBTYPE_BEACON = 8
SUBTYPE_DISASSOC = 10
SUBTYPE_AUTH = 11
SUBTYPE_DEAUTH = 12
SUBTYPE_ACTION = 13
# Not an 802.11 subtype: a data frame carrying an EAPOL-Key message.
SUBTYPE_EAPOL = 0x100

IE_SSID = 0
IE_DS_PARAMS = 3
IE_CSA = 37
IE_QUIET = 40
IE_EXT_CSA = 60
IE_RSN = 48
IE_INTERWORKING = 107
IE_PWNAGOTCHI = 222
IE_VENDOR = 221

# Tags stored in service_uuids for Wi-Fi devices; classifier.classify_wifi()
# maps them to a type.
TAG_PREFIX = "wifi-sig:"

# SSID prefixes, case-insensitive. Axon body cameras and Flock setup
# networks from SquachWatch-CYD (skizzophrenic) and Flock-You
# (colonelpanichacks, MIT); Pineapple and deauther are the tools' documented
# defaults.
SSID_PREFIXES = (
    ("ab2-", "axon-ssid", "Axon Body 2"),
    ("ab3-", "axon-ssid", "Axon Body 3"),
    ("ab4-", "axon-ssid", "Axon Body 4"),
    ("axon-", "axon-ssid", "Axon"),
    ("flock-", "flock-ssid", "Flock setup network"),
    ("pineapple_", "pineapple", "WiFi Pineapple"),
    ("pwned", "deauther", "ESP deauther"),
    # Setup networks (Fieldwatch catalog 111): an ExpressLRS RC link or
    # backpack, and an EZVIZ home camera waiting to be set up.
    ("expresslrs", "elrs-ssid", "ExpressLRS setup network"),
    ("ezviz_", "ezviz-ssid", "EZVIZ camera setup network"),
    # Fieldwatch catalog 112-113: a DJI Osmo camera's own network, and an
    # Icom IC-705 transceiver in access point mode.
    ("osmo_", "osmo-ssid", "DJI Osmo camera network"),
    # Fieldwatch catalog 114: thermal optic, truck logger, RC link, car hotspots.
    ("hikmicro_", "optic-ssid", "HIKMICRO thermal optic"),
    ("iosix eld", "eld-ssid", "IOSiX ELD truck logger"),
    ("tbs_xf_ap_", "rc-ssid", "TBS Crossfire RC link"),
    ("direct-bmw", "car-ssid", "BMW car"),
    ("mb hotspot", "car-ssid", "Mercedes MBUX hotspot"),
    ("carlink_", "car-ssid", "CarLink adapter"),
    ("my rogue", "car-ssid", "Nissan Rogue hotspot"),
    # SquachWatch-CYD v1.50: a dashcam's own network for its phone app, and
    # cheap hidden / mini cameras waiting in setup mode, by their app's prefix.
    ("viofo", "dashcam-ssid", "VIOFO dashcam"),
    ("blackvue", "dashcam-ssid", "BlackVue dashcam"), ("70mai_", "dashcam-ssid", "70mai dashcam"),
    ("thinkware", "dashcam-ssid", "Thinkware dashcam"), ("nextbase ", "dashcam-ssid", "Nextbase dashcam"),
    ("rove_r", "dashcam-ssid", "Rove dashcam"), ("redtiger_", "dashcam-ssid", "Redtiger dashcam"),
    ("redtiger-", "dashcam-ssid", "Redtiger dashcam"),
    ("dgk-", "hidden-cam-ssid", "HDWifiCam camera"), ("accq-", "hidden-cam-ssid", "LookCam camera"),
    ("bccq-", "hidden-cam-ssid", "LookCam camera"), ("xccq-", "hidden-cam-ssid", "LookCam camera"),
    ("hcam-", "hidden-cam-ssid", "TinyCam camera"), ("cloudcam_", "hidden-cam-ssid", "YCC365 camera"),
    ("meye_", "hidden-cam-ssid", "Sricam camera"), ("gw_ipc", "hidden-cam-ssid", "Yoosee camera"),
    ("ipc_ap_", "hidden-cam-ssid", "Zosi camera"),
    # Drones' own networks (Kismet kismet_uav.conf, GPL-2: names as facts)
    ("propel ", "drone-ssid", "Propel drone"), ("sky rider", "drone-ssid", "Propel Sky Rider"),
    ("360 flight-", "drone-ssid", "360 Flight drone"), ("360-l flight-", "drone-ssid", "360 Flight drone"),
    ("sololink_", "drone-ssid", "3DR Solo"), ("phantom3_", "drone-ssid", "DJI Phantom 3"),
    ("mavic_", "drone-ssid", "DJI Mavic"), ("mavic-", "drone-ssid", "DJI Mavic"), ("dji-mavic", "drone-ssid", "DJI Mavic"),
    ("dji-mini", "drone-ssid", "DJI Mini"), ("spark-", "drone-ssid", "DJI Spark"), ("tello", "drone-ssid", "DJI Tello"),
    ("yd_ufo", "drone-ssid", "Attop UFO drone"), ("yd-ufo", "drone-ssid", "Attop UFO drone"),
    ("xbm-720p-", "drone-ssid", "XBM drone"), ("bebopdrone", "drone-ssid", "Parrot Bebop"), ("bebop2", "drone-ssid", "Parrot Bebop 2"),
    ("jumpingsumo-", "drone-ssid", "Parrot Jumping Sumo"), ("ardrone", "drone-ssid", "Parrot AR.Drone"),
    ("skycontroller", "drone-ssid", "Parrot SkyController"),
    # Fieldwatch catalogs 115-118: toy drones, car hotspots and tuners, setup
    # networks (only on while pairing), ISP gateways and shop networks.
    ("wifi_ufo", "drone-ssid", "Toy camera drone"), ("fly-ufo-", "drone-ssid", "Toy camera drone"),
    ("ezlynk", "car-ssid", "EZ Lynk vehicle tuner"), ("kia_", "car-ssid", "Kia hotspot"),
    ("motive ", "car-ssid", "Motive truck hotspot"), ("motive_", "car-ssid", "Motive truck hotspot"),
    ("keeptruckin", "car-ssid", "Motive truck hotspot"),
    ("udm setup", "router-ssid", "UniFi Dream Machine in setup"),
    ("net_ac_", "smart-setup-ssid", "Midea air conditioner in setup"),
    ("hughesnet", "router-ssid", "HughesNet satellite gateway"), ("hns_", "router-ssid", "HughesNet satellite gateway"),
    ("ubee", "router-ssid", "Ubee cable gateway"), ("sonicwall", "router-ssid", "SonicWall access point"),
    ("myoptimum", "router-ssid", "Optimum gateway"), ("myaltice", "router-ssid", "Optimum gateway"),
    ("optimumwifi", "router-ssid", "Optimum Wi-Fi"),
    # Fieldwatch catalogs 119-170: cameras, dashcams, printers, home gear,
    # pocket hotspots and work gear, by the network they put up.
    ("dap-amc", "camera-ssid", "Amcrest camera"), ("kasa_cam_", "camera-ssid", "Kasa camera"),
    ("vigi_ipc_", "camera-ssid", "TP-Link VIGI camera"), ("fosbaby_", "camera-ssid", "FosBaby camera"),
    ("strn_", "camera-ssid", "CloudEdge camera"),
    ("obd_ancel", "car-ssid", "ANCEL OBD reader"), ("ddpai_", "dashcam-ssid", "DDPAI dashcam"),
    ("driveri", "dashcam-ssid", "Netradyne Driveri fleet camera"), ("direct-nexar", "dashcam-ssid", "Nexar dashcam"),
    ("miofive_", "dashcam-ssid", "Miofive dashcam"), ("type_s_dvr", "dashcam-ssid", "Type S dashcam"),
    ("vantrue_", "dashcam-ssid", "Vantrue dashcam"), ("peztio-", "dashcam-ssid", "Peztio dashcam"),
    ("botslab-", "dashcam-ssid", "Botslab dashcam"), ("smartbox-", "car-ssid", "SmartBox car device"),
    ("equipmentshare ", "car-ssid", "EquipmentShare tracker"), ("hm400-5-", "car-ssid", "Komatsu dump truck"),
    ("contixo-f22-", "drone-ssid", "Contixo F22 drone"),
    ("canon_ij_", "printer-ssid", "Canon printer"), ("ix500-", "printer-ssid", "ScanSnap scanner"),
    ("ix1600-", "printer-ssid", "ScanSnap scanner"),
    ("aquanta-", "smart-ssid", "Aquanta water heater"), ("blink-l1-", "smart-ssid", "Blink EV charger"),
    ("blink-l2-", "smart-ssid", "Blink EV charger"), ("bond config ", "smart-setup-ssid", "Bond hub in setup"),
    ("ecovacs_", "smart-ssid", "Ecovacs robot vacuum"), ("enpower/", "smart-ssid", "Enphase solar"),
    ("envoy /", "smart-ssid", "Enphase solar"), ("encharg/", "smart-ssid", "Enphase battery"),
    ("flightwall-", "smart-ssid", "FlightWall display"), ("modernformsfan_", "smart-ssid", "Modern Forms fan"),
    ("pwrview-", "smart-ssid", "PWRview energy monitor"), ("rachio-", "smart-ssid", "Rachio sprinkler"),
    ("rainbird", "smart-ssid", "Rain Bird sprinkler"), ("chime-", "smart-ssid", "Ring Chime"),
    ("scenxus-", "smart-ssid", "ScenXus"), ("sitesage2_0", "smart-ssid", "SiteSage energy monitor"),
    ("sumpalarm", "smart-ssid", "Sump pump alarm"), ("twinkly_", "smart-ssid", "Twinkly lights"),
    ("at_401_win_", "smart-ssid", "Winix air purifier"), ("wizconfig_", "smart-setup-ssid", "WiZ light in setup"),
    ("shelly1pmminig4-", "smart-ssid", "Shelly relay"), ("shellyplus1-", "smart-ssid", "Shelly relay"),
    ("sp548e_", "smart-ssid", "LED controller"), ("lg_speaker_sc9s_", "speaker-ssid", "LG soundbar"),
    ("dbit_2.4g_", "router-ssid", "Dbit router"), ("dbit_5g_", "router-ssid", "Dbit router"),
    ("glocalme_", "router-ssid", "GlocalMe pocket hotspot"), ("ryoko_", "router-ssid", "Ryoko pocket hotspot"),
    ("ufi_", "router-ssid", "uFi pocket hotspot"),
    ("oxxo-", "router-ssid", "OXXO shop network"),
)
# Whole-name shapes, case-sensitive as the devices send them.
SSID_PATTERNS = (
    # Fieldwatch catalogs 119-170: whole-name shapes
    (re.compile(r'^BLINK-.{4}$'), "camera-ssid", "Blink camera in setup"),
    (re.compile(r'^NVR.{12}$'), "camera-ssid", "Night Owl recorder"),
    (re.compile(r'^Dash-.{4}$'), "dashcam-ssid", "Dashcam"),
    (re.compile(r'^V100_.{8}$'), "dashcam-ssid", "V100 dashcam"),
    (re.compile(r'^DIRECT-..MFC-|^DIRECT-.{5}_QL-1110NWB$'), "printer-ssid", "Brother printer"),
    (re.compile(r'^DIRECT-.{4}-(TR4700|G6000)series$'), "printer-ssid", "Canon printer"),
    (re.compile(r'^(DIRECT-..)?(DESKTOP|LAPTOP)-[A-Z0-9]{7}'), "pc-ssid", "Windows PC hotspot"),
    (re.compile(r'^SL370-21.{4}$'), "smart-ssid", "SeaConnect boat monitor"),
    (re.compile(r'ClickShare-'), "smart-ssid", "Barco ClickShare"),
    (re.compile(r'^RUT(9[5]\d|24\d|X\d\d)?_[0-9A-Fa-f]{4}'), "router-ssid", "Teltonika router"),   # not "Ruter"
    # CS2/PPPP camera apps name the hotspot after the camera UID, ABCD-123456-ABCDE
    (re.compile(r'^[A-Z]{3,4}-\d{6}-[A-Z]{5}$'), "hidden-cam-ssid", "P2P camera (UID as network name)"),
    (re.compile(r'^MV\d{6,}$'), "hidden-cam-ssid", "V380 camera"),
    (re.compile(r'_VANTRUE_'), "dashcam-ssid", "Vantrue dashcam"),
    (re.compile(r'^GoogleHome\d{4}$'), "speaker-ssid", "Google Home speaker in setup"),
    (re.compile(r'^FPV_WIFI__[0-9A-F]{4}$'), "drone-ssid", "Syma FPV drone"),
    (re.compile(r'^GMC.{4}$'), "car-ssid", "GM hotspot"),
    (re.compile(r'^SmartLife[-_].{4}$'), "smart-setup-ssid", "Tuya / Smart Life device in setup"),
    (re.compile(r'_TOAST$'), "router-ssid", "Toast point-of-sale network"),
    # Peplink's factory network name (Peplink forum, via the Scrying Glass SD card)
    (re.compile(r'^PEPWAVE_[0-9A-F]{4}$'), "fleet-router-ssid", "Peplink router (vehicles, buses, sites)"),
    # Pulsar thermal / night-vision optics (Stream Vision app), Fieldwatch catalog 114
    (re.compile(r'^((Accolade 2 LRF|Axion2?|Digex|Forward F|Helion2?|Krypton2?|Merger|Talion|Telos|Thermion2?|ThermionDuo)_.{4}|(Oryx|Symbion)_.+)$'),
     "optic-ssid", "Pulsar thermal optic"),
)
# A provisioned Flock camera's bare network name (Flock-You), exact.
SSID_EXACT = {"flock": ("flock-ssid", "Flock camera network"),
              "ic-705": ("radio-ssid", "Icom IC-705 network"),
              "porkchop": ("porkchop", "M5Porkchop")}

# Address blocks that name the maker. Generic module vendors (Liteon,
# Espressif, ...) that Flock also uses are not here: alone they would flag
# every gadget built on the same module.
OUI_TAGS = {
    "B4:1E:52": ("flock-oui", "Flock Safety"),
    "00:25:DF": ("axon-oui", "Axon"),
    # Each checked against the IEEE MA-L registry by SquachWatch-CYD
    # (v1.37-1.39). Body cams, gunshot sensors, cameras and drones from the
    # maker's own blocks; generic module makers stay out.
    "00:1D:96": ("bodycam-oui", "WatchGuard Video"),
    "00:23:BD": ("bodycam-oui", "Digital Ally"),
    "D4:11:D6": ("shotspotter-oui", "ShotSpotter"),
    "FC:9C:98": ("camera-oui", "Arlo"), "48:62:64": ("camera-oui", "Arlo"), "A4:11:62": ("camera-oui", "Arlo"),
    "3C:A0:70": ("camera-oui", "Blink"), "70:AD:43": ("camera-oui", "Blink"), "74:13:48": ("camera-oui", "Blink"),
    "74:AB:93": ("camera-oui", "Blink"), "C8:19:D8": ("camera-oui", "Blink"), "F0:74:C1": ("camera-oui", "Blink"),
    "D4:2D:C5": ("camera-oui", "i-PRO"),
    # SquachWatch-CYD v1.50 (IEEE MA-L, Nov 2026): newer Wyze blocks,
    # SimpliSafe, dashcam makers' own blocks, fleet cameras in vans and
    # trucks, and the in-vehicle routers in patrol cars (also buses and
    # ambulances, so a weak hint), Rokid / Vuzix glasses and Sonos speakers.
    "F0:C8:8B": ("camera-oui", "Wyze"), "80:48:2C": ("camera-oui", "Wyze"),
    "F8:51:28": ("camera-oui", "SimpliSafe"),
    # Security / CCTV camera makers' own blocks (AirHound builtin pack, MIT)
    "70:1A:D5": ("camera-oui", "Avigilon"),
    "00:40:8C": ("camera-oui", "Axis"), "AC:CC:8E": ("camera-oui", "Axis"), "B8:A4:4F": ("camera-oui", "Axis"),
    "E8:27:25": ("camera-oui", "Axis"),
    "00:40:7F": ("camera-oui", "FLIR"), "00:1B:D8": ("camera-oui", "FLIR"), "00:13:56": ("camera-oui", "FLIR"),
    "00:13:E2": ("camera-oui", "GeoVision"),
    "44:B4:23": ("camera-oui", "Hanwha Vision"), "8C:1D:55": ("camera-oui", "Hanwha Vision"), "E4:30:22": ("camera-oui", "Hanwha Vision"),
    "00:10:BE": ("camera-oui", "March Networks"), "00:12:81": ("camera-oui", "March Networks"),
    "00:03:C5": ("camera-oui", "Mobotix"), "00:1C:27": ("camera-oui", "Sunell"),
    "00:25:42": ("dashcam-oui", "BlackVue"), "44:27:F3": ("dashcam-oui", "70mai"),
    "B8:59:C8": ("dashcam-oui", "70mai"), "00:1F:4F": ("dashcam-oui", "Thinkware"),
    "00:16:B2": ("fleetcam-oui", "Lytx DriveCam"), "2C:42:05": ("fleetcam-oui", "Lytx"),
    "50:DF:95": ("fleetcam-oui", "Lytx"), "70:E4:6E": ("fleetcam-oui", "Lytx"), "58:A7:48": ("fleetcam-oui", "Lytx"),
    "FC:DB:21": ("fleetcam-oui", "Samsara"), "28:EA:5B": ("fleetcam-oui", "Samsara"),
    "00:30:44": ("fleet-router-oui", "Cradlepoint vehicle router"), "00:E0:1C": ("fleet-router-oui", "Cradlepoint vehicle router"),
    "00:A0:D5": ("fleet-router-oui", "Sierra AirLink router"), "28:A3:31": ("fleet-router-oui", "Sierra AirLink router"),
    "50:13:9D": ("fleet-router-oui", "Sierra AirLink router"), "64:CE:6E": ("fleet-router-oui", "Sierra AirLink router"),
    "84:DB:2F": ("fleet-router-oui", "Sierra AirLink router"), "CC:93:4A": ("fleet-router-oui", "Sierra AirLink router"),
    "28:E8:88": ("glasses-oui", "Rokid (Lingban)"), "98:DA:92": ("glasses-oui", "Vuzix"),
    **{o: ("speaker-oui", "Sonos") for o in (
        "00:0E:58", "34:7E:5C", "38:42:0B", "48:A6:B8", "54:2A:1B", "5C:AA:FD", "60:F6:20", "74:CA:60",
        "78:28:CA", "80:4A:F2", "94:9F:3E", "B8:E9:37", "C4:38:75", "F0:F6:C1", "F8:5C:24")},
    "98:59:49": ("glasses-oui", "Luxottica (Ray-Ban/Oakley Meta)"),
    "38:1D:14": ("drone-oui", "Skydio"),
    "60:60:1F": ("drone-oui", "DJI"), "34:D2:62": ("drone-oui", "DJI"), "48:1C:B9": ("drone-oui", "DJI"),
    "E4:7A:2C": ("drone-oui", "DJI"), "58:B8:58": ("drone-oui", "DJI"), "04:A8:5A": ("drone-oui", "DJI"),
    "8C:58:23": ("drone-oui", "DJI"), "0C:9A:E6": ("drone-oui", "DJI"), "88:29:85": ("drone-oui", "DJI"),
    "4C:43:F6": ("drone-oui", "DJI"),
    "90:03:B7": ("drone-oui", "Parrot"), "90:3A:E6": ("drone-oui", "Parrot"), "A0:14:3D": ("drone-oui", "Parrot"),
    # HaleHound SD pack drone_oui.db (2026-11-11) and the Scrying Glass CYD
    # SD card: drone makers' own MA-L blocks, each checked against the IEEE
    # registrant name. Blocks that belong to the IEEE Registration Authority
    # (shared MA-M/MA-S space: Autel, Yuneec, FIMI, ...) and makers with
    # many other products (Baidu, Yamaha, defence groups) are left out.
    "34:91:F0": ("drone-oui", "DJI"), "9C:5A:8A": ("drone-oui", "DJI"), "C8:A1:62": ("drone-oui", "DJI"),
    "EC:72:F7": ("drone-oui", "DJI"), "00:12:1C": ("drone-oui", "Parrot"), "00:26:7E": ("drone-oui", "Parrot"),
    "00:1A:F9": ("drone-oui", "AeroVironment"), "14:DD:48": ("drone-oui", "Shield AI"),
    "3C:67:16": ("drone-oui", "Lily Robotics"), "5C:D5:B5": ("drone-oui", "SIYI (drone video link)"),
    "74:B8:0F": ("drone-oui", "Zipline"), "84:83:19": ("drone-oui", "Zero Zero Robotics"),
    "A4:51:29": ("drone-oui", "XAG"), "B0:30:C8": ("drone-oui", "Teal Drones"), "EC:71:5E": ("drone-oui", "Freefly"),
    # Scrying Glass CYD SD card, oui_le.csv (sources there: IEEE, OUI-Spy,
    # FlipDeFlock), checked against the IEEE registrant names.
    **{o: ("camera-oui", "Ring") for o in (
        "18:7F:88", "24:2B:D6", "34:3E:A4", "54:E0:19", "5C:47:5E", "64:9A:63", "90:48:6C", "9C:76:13",
        "AC:9F:C3", "C4:DB:AD", "CC:3B:FB")},
    "E0:A7:00": ("camera-oui", "Verkada"), "00:BF:15": ("camera-oui", "Genetec"), "0C:BF:15": ("camera-oui", "Genetec"),
    "94:7B:BE": ("camera-oui", "Ubicquia streetlight node"),
    "00:09:BC": ("bodycam-oui", "Utility Inc"), "00:16:ED": ("bodycam-oui", "Utility Inc"),
    **{o: ("fleet-router-oui", "Peplink vehicle router") for o in ("00:11:6E", "10:56:CA", "6C:A3:D3", "D4:13:F8")},
    "00:14:3E": ("fleet-router-oui", "Sierra AirLink router"),
    "80:AA:1C": ("glasses-oui", "Luxottica (Ray-Ban/Oakley Meta)"), "38:47:12": ("glasses-oui", "Luxottica (Ray-Ban/Oakley Meta)"),
    **{o: ("radio-oui", "Motorola Solutions") for o in (
        "00:04:7D", "00:18:85", "00:1F:92", "4C:CC:34", "10:74:6F", "B8:E2:8C", "9C:86:2B")},
    "00:0D:CA": ("radio-oui", "Tait"), "00:90:C7": ("radio-oui", "Icom"), "00:12:E0": ("radio-oui", "Codan"),
    "9C:06:6E": ("radio-oui", "Hytera"), "64:69:BC": ("radio-oui", "Hytera"),
}
# Hak5 habits: locally administered, so anybody can use them. Only shown
# next to a Pineapple SSID, never a match alone.
HAK5_LA_OUIS = ("02:C0:CA", "02:13:37")

PWNAGOTCHI_BSSID = "DE:AD:BE:EF:DE:AD"
REMOTE_ID_OUI = bytes.fromhex("fa0bbc")
REMOTE_ID_VENDOR_TYPE = 0x0D
# French Direct Remote ID (arrete du 27 decembre 2019): OUI 6A:5C:35, type 1,
# big-endian TLVs. DJI's older DroneID beacon: OUI 26:37:12 (names the maker,
# position not decoded). Source: OffGridPete/Fieldwatch v1.1.44.
FRENCH_RID_OUI = bytes.fromhex("6a5c35")
DJI_DRONEID_OUI = bytes.fromhex("263712")
WFA_OUI = bytes.fromhex("506f9a")
MS_OUI = bytes.fromhex("0050f2")

# Standard elements carried under a vendor OUI: not products.
_STANDARD_VENDOR_IES = {
    (MS_OUI, 1): "WPA", (MS_OUI, 2): "WMM", (MS_OUI, 4): "WPS",
    (WFA_OUI, 0x09): "Wi-Fi Direct", (WFA_OUI, 0x0A): "Miracast", (WFA_OUI, 0x10): "Hotspot 2.0",
    (WFA_OUI, 0x16): "MBO-OCE", (WFA_OUI, 0x1B): "EasyMesh", (WFA_OUI, 0x1C): "OWE transition",
}

_ACCESS_NETWORK_TYPES = {
    0: "private", 1: "private with guest access", 2: "chargeable public", 3: "free public",
    4: "personal device", 5: "emergency services only", 14: "test", 15: "wildcard",
}
_VENUE_GROUPS = {
    1: "Assembly", 2: "Business", 3: "Educational", 4: "Factory/industrial", 5: "Institutional",
    6: "Mercantile", 7: "Residential", 8: "Storage", 9: "Utility", 10: "Vehicular", 11: "Outdoor",
}
_VENUE_TYPES = {
    (1, 3): "passenger terminal", (1, 10): "restaurant", (1, 12): "bar", (1, 13): "coffee shop",
    (2, 3): "fire station", (2, 4): "police station", (5, 1): "hospital", (5, 5): "prison",
    (6, 1): "retail store", (6, 5): "gas station", (7, 1): "private residence", (7, 2): "hotel",
    (10, 1): "car or truck", (10, 2): "airplane", (10, 3): "bus", (10, 4): "ferry",
    (10, 5): "ship or boat", (10, 6): "train", (10, 7): "motorbike", (11, 5): "bus stop",
}


@dataclass
class Frame:
    subtype: int
    addr1: str
    addr2: str
    addr3: str
    rssi: Optional[int] = None
    channel: Optional[int] = None
    ssid: Optional[str] = None
    security: Optional[str] = None  # "open", "wep" or "protected"
    ies: list[tuple[int, bytes]] = field(default_factory=list)
    eapol_msg: Optional[int] = None  # 1-4 for an EAPOL-Key handshake message
    pmkid: bool = False              # message 1 carries a PMKID
    duration: int = 0                # header Duration/ID field
    seq_ctrl: int = 0                # header Sequence Control field (raw)
    reason: Optional[int] = None     # deauth/disassoc reason code
    auth_alg: Optional[int] = None   # authentication algorithm (3 = SAE/WPA3)
    tsf: bytes = b""                 # beacon/probe response timestamp
    beacon_interval: Optional[int] = None
    nan_rid: Optional[bytes] = None  # Remote ID message pack from a NAN action frame


@dataclass
class Hit:
    """Something worth storing as a device."""
    mac: str
    name: Optional[str]
    tags: list[str]
    rssi: Optional[int]
    state: dict
    service_data: Optional[dict] = None


@dataclass
class Event:
    """An attack that is not a device: shown as an alert."""
    kind: str  # "deauth_flood", "deauth_tool", "auth_flood", "probe_flood", "forged_beacon",
               # "evil_twin", "trusted_network", "beacon_flood", "karma", "eapol_harvest"
    key: str
    title: str
    message: str


def _mac(raw: bytes) -> str:
    return ":".join(f"{b:02X}" for b in raw)


def freq_to_channel(freq: Optional[int]) -> Optional[int]:
    if not freq:
        return None
    if freq == 2484:
        return 14
    if 2412 <= freq <= 2472:
        return (freq - 2407) // 5
    if 5000 <= freq <= 5900:
        return (freq - 5000) // 5
    if 5955 <= freq <= 7115:
        return (freq - 5950) // 5
    return None


# Radiotap fields up to antenna signal: (alignment, size)
_RADIOTAP_FIELDS = [(8, 8), (1, 1), (1, 1), (2, 4), (2, 2), (1, 1)]


def parse_radiotap(packet: bytes) -> Optional[tuple[Optional[int], Optional[int], bytes]]:
    """(rssi dBm, frequency MHz, 802.11 frame) from a radiotap packet."""
    if len(packet) < 8 or packet[0] != 0:
        return None
    length = struct.unpack_from("<H", packet, 2)[0]
    if length > len(packet) or length < 8:
        return None
    # The present words chain while bit 31 is set; fields start after them.
    words = []
    pos = 4
    while True:
        if pos + 4 > length:
            return None
        word = struct.unpack_from("<I", packet, pos)[0]
        words.append(word)
        pos += 4
        if not word & 0x80000000:
            break
    present = words[0]
    rssi = freq = None
    fcs = False
    for bit, (align, size) in enumerate(_RADIOTAP_FIELDS):
        if not present & (1 << bit):
            continue
        pos = (pos + align - 1) & ~(align - 1)
        if pos + size > length:
            break
        if bit == 1:
            fcs = bool(packet[pos] & 0x10)
        elif bit == 3:
            freq = struct.unpack_from("<H", packet, pos)[0]
        elif bit == 5:
            rssi = struct.unpack_from("<b", packet, pos)[0]
        pos += size
    frame = packet[length:]
    if fcs and len(frame) >= 4:
        frame = frame[:-4]
    return rssi, freq, frame


def _walk_ies(body: bytes) -> list[tuple[int, bytes]]:
    ies = []
    pos = 0
    while pos + 2 <= len(body):
        ie_id, ie_len = body[pos], body[pos + 1]
        if pos + 2 + ie_len > len(body):
            break
        ies.append((ie_id, body[pos + 2:pos + 2 + ie_len]))
        pos += 2 + ie_len
    return ies


_LLC_EAPOL = b"\xaa\xaa\x03\x00\x00\x00\x88\x8e"
_PMKID_KDE = b"\xdd\x14\x00\x0f\xac\x04"


def parse_eapol(frame: bytes, rssi: Optional[int] = None, freq: Optional[int] = None) -> Optional[Frame]:
    """An unencrypted data frame carrying an EAPOL-Key message: which of the
    four handshake messages it is, and whether message 1 carries a PMKID.
    Nothing else of the frame is read."""
    fc, flags = frame[0], frame[1]
    if (fc >> 2) & 0x3 != 2 or flags & 0x40:  # data, not protected
        return None
    hdr = 24 + (6 if flags & 0x03 == 0x03 else 0) + (2 if (fc >> 4) & 0x8 else 0)
    if frame[hdr:hdr + 8] != _LLC_EAPOL or len(frame) < hdr + 8 + 4 + 3:
        return None
    eap = frame[hdr + 8:]
    if eap[1] != 3:  # EAPOL-Key
        return None
    info = struct.unpack_from(">H", eap, 5)[0]
    if not info & 0x0008:  # group key handshake, not the 4-way one
        return None
    ack, mic, install, secure = info & 0x0080, info & 0x0100, info & 0x0040, info & 0x0200
    if ack and not mic:
        msg = 1
    elif ack and mic and install:
        msg = 3
    elif mic and not ack:
        msg = 4 if secure else 2
    else:
        return None
    f = Frame(subtype=SUBTYPE_EAPOL, addr1=_mac(frame[4:10]), addr2=_mac(frame[10:16]),
              addr3=_mac(frame[16:22]), rssi=rssi, channel=freq_to_channel(freq), eapol_msg=msg)
    f.pmkid = msg == 1 and _PMKID_KDE in eap[4 + 95:]
    return f


def parse_frame(frame: bytes, rssi: Optional[int] = None, freq: Optional[int] = None) -> Optional[Frame]:
    """A management frame we care about, or None."""
    if len(frame) < 24:
        return None
    fc = frame[0]
    if (fc >> 2) & 0x3 == 2:
        try:
            return parse_eapol(frame, rssi, freq)
        except (IndexError, struct.error):
            return None
    if (fc >> 2) & 0x3 != 0:  # management frames only
        return None
    subtype = (fc >> 4) & 0xF
    if subtype not in (SUBTYPE_PROBE_REQ, SUBTYPE_PROBE_RESP, SUBTYPE_BEACON, SUBTYPE_DISASSOC, SUBTYPE_DEAUTH,
                       SUBTYPE_AUTH, SUBTYPE_ACTION):
        return None
    f = Frame(subtype=subtype, addr1=_mac(frame[4:10]), addr2=_mac(frame[10:16]),
              addr3=_mac(frame[16:22]), rssi=rssi, channel=freq_to_channel(freq),
              duration=struct.unpack_from("<H", frame, 2)[0], seq_ctrl=struct.unpack_from("<H", frame, 22)[0])
    if subtype in (SUBTYPE_DEAUTH, SUBTYPE_DISASSOC):
        if len(frame) >= 26:
            f.reason = struct.unpack_from("<H", frame, 24)[0]
        return f
    if subtype == SUBTYPE_AUTH:
        if len(frame) < 30:
            return None
        f.auth_alg = struct.unpack_from("<H", frame, 24)[0]
        return f
    if subtype == SUBTYPE_ACTION:
        f.nan_rid = nan_remote_id_pack(frame)
        return f if f.nan_rid else None
    if subtype == SUBTYPE_PROBE_REQ:
        f.ies = _walk_ies(frame[24:])
    else:
        if len(frame) < 36:
            return None
        capability = struct.unpack_from("<H", frame, 34)[0]
        f.tsf = bytes(frame[24:32])
        f.beacon_interval = struct.unpack_from("<H", frame, 32)[0]
        f.ies = _walk_ies(frame[36:])
        has_wpa = any(i == IE_RSN or (i == IE_VENDOR and d[:4] == b"\x00\x50\xf2\x01") for i, d in f.ies)
        f.security = "protected" if has_wpa else ("wep" if capability & 0x0010 else "open")
    for ie_id, data in f.ies:
        if ie_id == IE_SSID and f.ssid is None:
            ssid = data.decode("utf-8", errors="replace").replace("\x00", "")
            f.ssid = ssid if ssid.isprintable() else ssid.encode("unicode_escape").decode()
        elif ie_id == IE_DS_PARAMS and data:
            f.channel = data[0]
    return f


def pwnagotchi_info(f: Frame) -> Optional[dict]:
    """The JSON a Pwnagotchi announces about itself in IE 222, if any."""
    chunks = b"".join(d for i, d in f.ies if i == IE_PWNAGOTCHI)
    if not chunks:
        return None
    for decode in (lambda b: b, zlib.decompress, lambda b: zlib.decompress(b, 16 + zlib.MAX_WBITS)):
        try:
            info = json.loads(decode(chunks))
        except (ValueError, zlib.error):
            continue
        if isinstance(info, dict) and ("pwnd_tot" in info or "identity" in info or "name" in info):
            return info
    return None


def _clean(text, limit: int = 32) -> Optional[str]:
    if not isinstance(text, str):
        return None
    text = "".join(c for c in text if c.isprintable())[:limit].strip()
    return text or None


NAN_DEST = bytes.fromhex("516f9a010000")
# First 6 bytes of SHA-256("org.opendroneid.remoteid"): the NAN service ID
# ASTM F3411 uses. Layout checked against opendroneid-core-c (Apache-2.0)
# odid_wifi_receive_message_pack_nan_action_frame().
NAN_RID_SERVICE_ID = bytes.fromhex("8869199d9209")


def nan_remote_id_pack(frame: bytes) -> Optional[bytes]:
    """Remote ID over Wi-Fi NAN: a public action frame to the NAN cluster
    address carrying a Service Descriptor attribute for the Remote ID
    service. Returns message counter + message pack, else None."""
    if len(frame) < 24 + 6 + 3 or frame[4:10] != NAN_DEST:
        return None
    body = frame[24:]
    if body[0] != 0x04 or body[1] != 0x09 or body[2:5] != WFA_OUI or body[5] != 0x13:
        return None
    pos = 6
    while pos + 3 <= len(body):
        attr_id, length = body[pos], struct.unpack_from("<H", body, pos + 1)[0]
        data = body[pos + 3:pos + 3 + length]
        pos += 3 + length
        if attr_id != 0x03 or len(data) < 10 or data[:6] != NAN_RID_SERVICE_ID:
            continue
        info_len = data[9]
        info = data[10:10 + info_len]
        return bytes(info) if len(info) >= 2 else None
    return None


def _rid_messages(counter: int, body: bytes) -> Optional[dict]:
    messages = []
    if body and body[0] >> 4 == 0xF and len(body) >= 3:  # message pack
        size, count = body[1], body[2]
        for n in range(count):
            start = 3 + n * size
            if size < 1 or start + size > len(body):
                break
            messages.append(body[start:start + size])
    elif body:
        messages.append(body[:25])
    if not messages:
        return None
    messages.sort(key=lambda m: {1: 0, 0: 1}.get(m[0] >> 4, 2))
    return {DRONE_REMOTE_ID_SERVICE_DATA_UUID: bytes([DRONE_REMOTE_ID_AD_APP_CODE, counter]) + messages[0],
            "_uas_ids": [m[2:22].split(b"\x00", 1)[0].decode("ascii", "replace").strip()
                         for m in messages if m[0] >> 4 == 0 and len(m) >= 22]}


def remote_id_service_data(f: Frame) -> Optional[dict]:
    """A Remote ID beacon's messages, shaped like the Bluetooth service data
    classifier.decode_drone_remote_id() reads. A Location message wins, so
    the drone's position is what gets stored; otherwise the Basic ID."""
    for ie_id, data in f.ies:
        if ie_id != IE_VENDOR or data[:3] != REMOTE_ID_OUI or len(data) < 5 or data[3] != REMOTE_ID_VENDOR_TYPE:
            continue
        return _rid_messages(data[4], data[5:])
    if f.nan_rid:
        return _rid_messages(f.nan_rid[0], f.nan_rid[1:])
    return None


def interworking_info(f: Frame) -> dict:
    """What an access point says about itself in the Interworking element
    (802.11u) and the Hotspot 2.0 tag. Set by the access point, not checked."""
    out: dict = {}
    for ie_id, data in f.ies:
        if ie_id == IE_INTERWORKING and len(data) in (1, 3, 7, 9):
            out["network_type"] = _ACCESS_NETWORK_TYPES.get(data[0] & 0x0F, f"type {data[0] & 0x0F}")
            out["internet"] = bool(data[0] & 0x10)
            if len(data) in (3, 9) and data[1]:
                group = _VENUE_GROUPS.get(data[1], f"group {data[1]}")
                kind = _VENUE_TYPES.get((data[1], data[2]))
                out["venue"] = f"{group}, {kind}" if kind else group
            if len(data) in (7, 9):
                out["hotspot_id"] = _mac(data[-6:])
        elif ie_id == IE_VENDOR and data[:3] == WFA_OUI and len(data) >= 4 and data[3] == 0x10:
            out["hotspot2"] = True
    return out


IE_BSS_LOAD = 11
IE_RNR = 201   # Reduced Neighbor Report: the other radios of the same box
_WPS_ATTRS = {0x1021: "maker", 0x1023: "model", 0x1024: "model_number", 0x1011: "device_name"}


def beacon_details(f: Frame) -> dict:
    """What an access point says about itself in its beacon, after
    Fieldwatch 1.2.7: maker, model and device name (WPS), connected
    devices and channel load (BSS Load), mesh backhaul (Wi-Fi EasyMesh
    Multi-AP element) and the channels of the other radios in the same box
    (Reduced Neighbor Report). Set by the access point, not checked."""
    out: dict = {}
    others: list[int] = []
    for ie_id, data in f.ies:
        if ie_id == IE_VENDOR and data[:4] == MS_OUI + b"\x04":
            pos = 4
            while pos + 4 <= len(data):
                kind, n = int.from_bytes(data[pos:pos + 2], "big"), int.from_bytes(data[pos + 2:pos + 4], "big")
                value = data[pos + 4:pos + 4 + n]
                pos += 4 + n
                key = _WPS_ATTRS.get(kind)
                text = _clean(bytes(value).decode("utf-8", "replace")) if key else None
                if key and text and key not in out:
                    out[key] = text
        elif ie_id == IE_BSS_LOAD and len(data) >= 3:
            out["clients"] = int.from_bytes(data[0:2], "little")
            out["channel_load"] = f"{data[2] * 100 // 255} %"
        elif ie_id == IE_VENDOR and data[:4] == WFA_OUI + b"\x1b":
            pos = 4
            while pos + 2 <= len(data):
                sub, n = data[pos], data[pos + 1]
                if sub == 0x06 and n >= 1:
                    bits = data[pos + 2]
                    roles = [r for b, r in ((0x40, "backhaul"), (0x20, "fronthaul")) if bits & b]
                    if roles:
                        out["mesh"] = " and ".join(roles)
                pos += 2 + n
        elif ie_id == IE_RNR:
            pos = 0
            while pos + 4 <= len(data):
                hdr = int.from_bytes(data[pos:pos + 2], "little")
                count, size = ((hdr >> 4) & 0x0F) + 1, hdr >> 8
                if data[pos + 3] and data[pos + 3] not in others:
                    others.append(data[pos + 3])
                pos += 4 + count * size
    if others:
        out["other_radios"] = "channel " + ", ".join(str(c) for c in others[:6])
    return out


def vendor_elements(f: Frame) -> list[str]:
    """Standard elements carried under a vendor OUI (WPA, WMM, WPS, ...)."""
    seen = []
    for ie_id, data in f.ies:
        if ie_id == IE_VENDOR and len(data) >= 4:
            label = _STANDARD_VENDOR_IES.get((bytes(data[:3]), data[3]))
            if label and label not in seen:
                seen.append(label)
    return seen


def french_remote_id(f: Frame) -> Optional[dict]:
    """French Direct Remote ID plate: id, aircraft position, height above
    takeoff, speed, course and the takeoff point. Coordinates are 1e-5 deg."""
    for ie_id, data in f.ies:
        if ie_id != IE_VENDOR or data[:3] != FRENCH_RID_OUI or len(data) < 4 or data[3] != 1:
            continue
        body, i, out = data[4:], 0, {}
        while i + 2 <= len(body):
            t, n = body[i], body[i + 1]
            v = body[i + 2:i + 2 + n]
            if len(v) != n:
                break
            i += 2 + n
            if t == 0x01 and n == 1:
                out["version"] = v[0]
            elif t == 0x02 and n:
                out["french_id"] = _clean(v.rstrip(b"\x00").decode("utf-8", "replace"), 40)
            elif t == 0x03 and n:
                out["serial"] = _clean(v.rstrip(b"\x00").decode("utf-8", "replace"), 40)
            elif t in (0x04, 0x05, 0x08, 0x09) and n == 4:
                key = {0x04: "latitude", 0x05: "longitude", 0x08: "takeoff_latitude", 0x09: "takeoff_longitude"}[t]
                out[key] = round(int.from_bytes(v, "big", signed=True) / 1e5, 5)
            elif t == 0x06 and n == 2:
                out["altitude_m"] = int.from_bytes(v, "big", signed=True)
            elif t == 0x07 and n == 2:
                out["height_above_takeoff_m"] = int.from_bytes(v, "big", signed=True)
            elif t == 0x0A and n == 1:
                out["speed_m_s"] = v[0]
            elif t == 0x0B and n == 2:
                course = int.from_bytes(v, "big")
                if course < 360:
                    out["course_deg"] = course
        for a, b in (("latitude", "longitude"), ("takeoff_latitude", "takeoff_longitude")):
            if out.get(a) == 0 and out.get(b) == 0:
                out.pop(a), out.pop(b)
        return {k: v for k, v in out.items() if v is not None} or None
    return None


class WifiWatch:
    """Turns frames into hits and events. Keeps a little state for the
    attacks that only show up across frames."""

    DEAUTH_WINDOW = 10.0       # seconds
    DEAUTH_PER_SENDER = 30     # frames from one transmitter in the window; access
                               # points kicking clients (band steering, mesh) stay below
    DEAUTH_BCAST = 6           # ...or this many to the broadcast address, which routers
                               # almost never send and attack tools almost always do
                               # (SquachWatch-CYD v1.38)
    # Ideas from lukeswitz/AntiHunter (Sentinel); thresholds our own.
    BEACON_FLOOD_WINDOW = 10.0   # seconds
    BEACON_FLOOD_NEW = 40        # access points never heard before, within the window
    BEACON_WARMUP = 180.0        # the first minutes everything is new
    KARMA_WINDOW = 60.0
    KARMA_SSIDS = 5              # one transmitter answering probes for this many names
    EAPOL_WINDOW = 60.0
    EAPOL_APS = 5                # one client sent message 1 by this many access points
                                 # (a phone roaming a mesh meets two or three)
    EAPOL_UNANSWERED = 4         # or one access point sending message 1 this often, no reply
    # More from AntiHunter's Sentinel (ideas only; thresholds ours).
    AUTH_WINDOW = 5.0
    AUTH_SOURCES = 16            # distinct (spoofed) senders authenticating to one AP
    AUTH_FRAMES = 60             # or this many authentication frames to one AP
    PROBE_WINDOW = 10.0
    PROBE_PER_SENDER = 100       # one transmitter; a phone's scan is a burst of 10-20
    CSA_MIN_COUNT = 50           # channel-switch countdown no real AP announces this far out
    QUIET_MIN_TU = 1000          # quiet period this long silences a whole cell
    TOOL_ALT = 6                 # deauth/disassoc alternations (mdk4, ESP deauther)
    TOOL_REASON7 = 12            # aireplay-ng's reason 7 + duration 314
    TOOL_SAWTOOTH = 8            # bettercap: sequence numbers counting up from 0
    EVENT_COOLDOWN = 900.0     # seconds before the same event fires again
    TWIN_WINDOW = 300.0        # an open and a protected copy within this long

    def __init__(self, trusted: Optional["TrustedNetworks"] = None) -> None:
        self._tsf: dict[str, list] = {}
        self.watch_names: list = []   # watchnames.compile_names(), set by the daemon
        self.trusted = trusted
        self._deauth: dict[str, deque[float]] = {}
        self._ssids: dict[str, dict[str, tuple[str, float]]] = {}  # ssid -> bssid -> (security, when)
        self._fired: dict[str, float] = {}
        self._deauth_bcast: dict[str, deque[float]] = {}
        self._known_aps: dict[str, float] = {}       # bssid -> last heard
        self._new_aps: deque[float] = deque()
        self._started: Optional[float] = None
        self._karma: dict[str, dict[str, float]] = {}  # transmitter -> ssid -> when
        self._m1_by_client: dict[str, dict[str, float]] = {}  # client -> ap -> when
        self._m1_pairs: dict[tuple[str, str], deque[float]] = {}
        self._auth: dict[str, deque[tuple[float, str, int]]] = {}  # ap -> (when, sender, algorithm)
        self._probes: dict[str, deque[float]] = {}
        self._tool: dict[str, dict] = {}  # deauth sender -> fingerprint counters
        self.eapol = 0
        self.frames = 0
        self.beacons = 0
        self.deauths = 0

    def _fire(self, key: str, now: float, cooldown: Optional[float] = None) -> bool:
        if now - self._fired.get(key, -1e9) < (cooldown or self.EVENT_COOLDOWN):
            return False
        self._fired[key] = now
        return True

    def feed(self, f: Frame, now: float) -> tuple[Optional[Hit], Optional[Event]]:
        self.frames += 1
        if self._started is None:
            self._started = now
        if f.subtype == SUBTYPE_EAPOL:
            self.eapol += 1
            return None, self._eapol_event(f, now)
        if f.subtype in (SUBTYPE_DEAUTH, SUBTYPE_DISASSOC):
            self.deauths += 1
            tool = self._deauth_tool_event(f, now)
            flood = self._deauth_event(f, now)  # always counted, even when a tool was named
            return None, tool or flood
        if f.subtype == SUBTYPE_AUTH:
            return None, self._auth_flood_event(f, now)
        if f.subtype == SUBTYPE_PROBE_REQ:
            return None, self._probe_flood_event(f, now)  # phones asking for networks: never stored
        if f.subtype == SUBTYPE_ACTION:
            return self._hit(f), None  # Remote ID over NAN
        self.beacons += 1
        event = self._karma_event(f, now) if f.subtype == SUBTYPE_PROBE_RESP else self._beacon_flood_event(f, now)
        if event is None:
            event = self._forged_beacon_event(f, now)
        if event is None:
            event = self._malformed_event(f, now)
        if event is None and f.subtype == SUBTYPE_BEACON:
            event = self._tsf_event(f, now)
        if event is None:
            event = self._twin_event(f, now)
        if event is None and self.trusted is not None:
            event = self.trusted.hear(f, time.time())
            if event is not None and not self._fire("trusted:" + event.key, now, 6 * 3600):
                event = None
        return self._hit(f), event

    def _deauth_event(self, f: Frame, now: float) -> Optional[Event]:
        times = self._deauth.setdefault(f.addr2, deque())
        times.append(now)
        while times and now - times[0] > self.DEAUTH_WINDOW:
            times.popleft()
        if len(self._deauth) > 2000:
            for mac in [m for m, t in self._deauth.items() if not t or now - t[-1] > self.DEAUTH_WINDOW]:
                del self._deauth[mac]
        bcast = self._deauth_bcast.setdefault(f.addr2, deque())
        if f.addr1 == "FF:FF:FF:FF:FF:FF":
            bcast.append(now)
        while bcast and now - bcast[0] > self.DEAUTH_WINDOW:
            bcast.popleft()
        if len(self._deauth_bcast) > 2000:
            for mac in [m for m, t in self._deauth_bcast.items() if not t]:
                del self._deauth_bcast[mac]
        if (len(times) < self.DEAUTH_PER_SENDER and len(bcast) < self.DEAUTH_BCAST) \
                or not self._fire("deauth:" + f.addr2, now):
            return None
        target = "everyone on the network" if f.addr1 == "FF:FF:FF:FF:FF:FF" else f.addr1
        return Event("deauth_flood", f.addr2, "⚠ Wi-Fi deauthentication flood",
                     f"{len(times)} deauth/disassoc frames in {self.DEAUTH_WINDOW:.0f}s claiming to come from "
                     f"{f.addr2} (channel {f.channel or '?'}), aimed at {target}. Used to knock devices off "
                     "Wi-Fi, often to capture their reconnect.")

    def _deauth_tool_event(self, f: Frame, now: float) -> Optional[Event]:
        """Name the tool behind deauth frames from how it fills the header.
        Signatures from lukeswitz/AntiHunter's classifyDeauthTool and
        behavioural counters (AGPL, facts only):
        - Marauder: reason 2 with sequence control 0xFFF0, one frame is enough.
        - aireplay-ng: reason 7 with duration 314 (0x013A), repeated.
        - mdk4 / ESP deauther: deauth and disassoc frames alternating; mdk4
          uses a different reason code for each.
        - bettercap: sequence numbers counting up from 0 again and again."""
        tool = None
        if f.subtype == SUBTYPE_DEAUTH and f.reason == 2 and f.seq_ctrl == 0xFFF0:
            tool = "ESP32 Marauder"
        st = self._tool.setdefault(f.addr2, {"alt": 0, "r7": 0, "saw": 0, "last_sub": None, "last_seq": None,
                                              "deauth_reason": None, "disassoc_reason": None, "at": now})
        if now - st["at"] > self.DEAUTH_WINDOW * 3:
            st.update(alt=0, r7=0, saw=0, last_sub=None, last_seq=None)
        st["at"] = now
        if st["last_sub"] is not None and f.subtype != st["last_sub"]:
            st["alt"] += 1
        st["last_sub"] = f.subtype
        st["deauth_reason" if f.subtype == SUBTYPE_DEAUTH else "disassoc_reason"] = f.reason
        if f.reason == 7 and f.duration == 0x013A:
            st["r7"] += 1
        seq = f.seq_ctrl >> 4
        if st["last_seq"] is not None and seq == st["last_seq"] + 1 and seq <= 0x3F:
            st["saw"] += 1
        elif st["last_seq"] is not None and seq != st["last_seq"]:
            st["saw"] = 0
        st["last_seq"] = seq
        if len(self._tool) > 2000:
            self._tool = {m: v for m, v in self._tool.items() if now - v["at"] <= self.DEAUTH_WINDOW * 3}
        if tool is None:
            if st["alt"] >= self.TOOL_ALT:
                both = st["deauth_reason"] is not None and st["disassoc_reason"] is not None
                tool = "mdk4" if both and st["deauth_reason"] != st["disassoc_reason"] else "ESP deauther"
            elif st["r7"] >= self.TOOL_REASON7:
                tool = "aireplay-ng"
            elif st["saw"] >= self.TOOL_SAWTOOTH:
                tool = "bettercap"
        if tool is None or not self._fire("tool:" + f.addr2, now):
            return None
        return Event("deauth_tool", f.addr2, f"⚠ Wi-Fi attack tool: {tool}",
                     f"Deauthentication frames claiming to come from {f.addr2} (channel {f.channel or '?'}) carry "
                     f"the header fingerprint of {tool}. Someone nearby is knocking devices off Wi-Fi with it.")

    def _auth_flood_event(self, f: Frame, now: float) -> Optional[Event]:
        """Authentication flood: many made-up senders authenticating to one
        access point in seconds (mdk4 mode a), or a WPA3 SAE commit flood
        that ties the access point up with expensive crypto."""
        ap = f.addr1
        q = self._auth.setdefault(ap, deque())
        q.append((now, f.addr2, f.auth_alg or 0))
        while q and now - q[0][0] > self.AUTH_WINDOW:
            q.popleft()
        if len(self._auth) > 2000:
            self._auth = {a: v for a, v in self._auth.items() if v and now - v[-1][0] <= self.AUTH_WINDOW}
        senders = {s for _, s, _ in q}
        if (len(senders) < self.AUTH_SOURCES and len(q) < self.AUTH_FRAMES) or not self._fire("auth:" + ap, now):
            return None
        sae = sum(1 for _, _, alg in q if alg == 3) * 2 >= len(q)
        what = "WPA3 SAE commit flood" if sae else "authentication flood"
        return Event("auth_flood", ap, f"⚠ Wi-Fi {what}",
                     f"{len(q)} authentication frames from {len(senders)} senders to {ap} within "
                     f"{self.AUTH_WINDOW:.0f}s (channel {f.channel or '?'}). "
                     + ("Each SAE commit costs the access point heavy crypto; a flood of them is a denial of service."
                        if sae else "Made-up clients filling the access point's table is a denial-of-service attack."))

    def _probe_flood_event(self, f: Frame, now: float) -> Optional[Event]:
        """One transmitter sending probe requests far faster than any phone
        scans (Marauder/ESP32 "probe flood")."""
        q = self._probes.setdefault(f.addr2, deque())
        q.append(now)
        while q and now - q[0] > self.PROBE_WINDOW:
            q.popleft()
        if len(self._probes) > 5000:
            self._probes = {m: v for m, v in self._probes.items() if v and now - v[-1] <= self.PROBE_WINDOW}
        if len(q) < self.PROBE_PER_SENDER or not self._fire("probe:" + f.addr2, now):
            return None
        return Event("probe_flood", f.addr2, "⚠ Wi-Fi probe request flood",
                     f"{f.addr2} sent {len(q)} probe requests within {self.PROBE_WINDOW:.0f}s (channel "
                     f"{f.channel or '?'}). A phone scanning sends a burst of 10-20; this rate is an attack tool "
                     "flooding access points.")

    # Forged-beacon constants seen in attack firmware (AntiHunter detect.cpp).
    FORGED_TSF = bytes.fromhex("8351f78f0f000000")
    BRUCE_KARMA_BSSID = "12:34:56:78:9A:BC"

    def _forged_beacon_event(self, f: Frame, now: float) -> Optional[Event]:
        """Beacons a real access point never sends: a fixed timestamp or BSSID
        hard-coded in attack firmware, a channel switch announced absurdly far
        ahead or with count 255 (pushes clients to the attacker's channel),
        or a Quiet element that silences the cell."""
        reason = None
        if f.addr3 == self.BRUCE_KARMA_BSSID:
            reason = "the fixed BSSID of the Bruce firmware's Karma attack"
        elif f.tsf == self.FORGED_TSF:
            reason = "a hard-coded timestamp used by beacon-forging firmware"
        else:
            for ie_id, data in f.ies:
                if ie_id == IE_CSA and len(data) >= 3 and (data[2] == 0xFF or data[2] >= self.CSA_MIN_COUNT):
                    reason = f"a channel switch to channel {data[1]} with countdown {data[2]}"
                elif ie_id == IE_EXT_CSA and len(data) >= 4 and (data[3] == 0xFF or data[3] >= self.CSA_MIN_COUNT):
                    reason = f"a channel switch to channel {data[2]} with countdown {data[3]}"
                elif ie_id == IE_QUIET and len(data) >= 4:
                    quiet = struct.unpack_from("<H", data, 2)[0]
                    if quiet >= self.QUIET_MIN_TU:
                        reason = f"a Quiet element of {quiet} TU that silences every client"
                if reason:
                    break
        if reason is None or not self._fire("forged:" + f.addr3, now):
            return None
        return Event("forged_beacon", f.addr3, "⚠ Forged Wi-Fi beacon",
                     f"\"{f.ssid or '(hidden)'}\" from {f.addr3} (channel {f.channel or '?'}) carries {reason}. "
                     "Real access points do not send this; attack firmware does.")

    # Kismet-style checks (kismetwireless/kismet alerts LONGSSID,
    # FORMATSTRING, AIRJACKSSID, BSSTIMESTAMP; ideas only, own code).
    FORMAT_STRING_MARKS = ("%n", "%s%s", "%x%x", "%p%p")
    TSF_JUMPS = 3            # timestamp going back this many times...
    TSF_WINDOW = 60.0        # ...within this many seconds

    def _malformed_event(self, f: Frame, now: float) -> Optional[Event]:
        """Network names built to crash drivers: longer than the 32 bytes the
        standard allows, or carrying printf format strings; and AirJack's
        default name."""
        raw = next((d for i, d in f.ies if i == IE_SSID), b"")
        reason = None
        if len(raw) > 32:
            reason = f"a {len(raw)}-byte network name (the limit is 32), a known driver-crash trick"
        elif any(m in (f.ssid or "") for m in self.FORMAT_STRING_MARKS):
            reason = "printf format codes in the network name, a known driver-exploit trick"
        elif (f.ssid or "") == "AirJack":
            reason = "the default name of the AirJack attack tool"
        if reason is None or not self._fire("malformed:" + f.addr3, now):
            return None
        return Event("malformed_beacon", f.addr3, "⚠ Malicious Wi-Fi beacon",
                     f"{f.addr3} (channel {f.channel or '?'}) sends {reason}.")

    def _tsf_event(self, f: Frame, now: float) -> Optional[Event]:
        """Two transmitters with one BSSID (a spoofed access point): the
        beacon timestamp of a real AP only counts up; a second radio copying
        its address makes it jump back and forth."""
        if len(f.tsf) != 8:
            return None
        tsf = int.from_bytes(f.tsf, "little")
        state = self._tsf.get(f.addr3)
        if state is None:
            if len(self._tsf) > 4000:
                self._tsf.clear()
            self._tsf[f.addr3] = [tsf, []]
            return None
        last, jumps = state
        state[0] = tsf
        if tsf + 1_000_000 < last and tsf > 30_000_000:    # back by over 1 s, and not a reboot to ~0
            jumps.append(now)
        jumps[:] = [t for t in jumps if now - t < self.TSF_WINDOW]
        if len(jumps) < self.TSF_JUMPS or not self._fire("tsf:" + f.addr3, now):
            return None
        return Event("bssid_spoof", f.addr3, "⚠ Spoofed access point",
                     f"Two radios are sending beacons as {f.addr3} (\"{f.ssid or '(hidden)'}\", channel {f.channel or '?'}): "
                     "its timestamp keeps jumping back. One of them is copying the other's address.")

    def _beacon_flood_event(self, f: Frame, now: float) -> Optional[Event]:
        """Dozens of access points nobody heard before, all at once: a beacon
        spammer (mdk4, ESP32 "beacon spam") filling phones' Wi-Fi lists."""
        if f.subtype != SUBTYPE_BEACON:
            return None
        bssid = f.addr3
        new = bssid not in self._known_aps
        self._known_aps[bssid] = now
        if len(self._known_aps) > 20000:
            for b in [b for b, t in self._known_aps.items() if now - t > 3600]:
                del self._known_aps[b]
        if not new or now - self._started < self.BEACON_WARMUP:
            return None
        self._new_aps.append(now)
        while self._new_aps and now - self._new_aps[0] > self.BEACON_FLOOD_WINDOW:
            self._new_aps.popleft()
        if len(self._new_aps) < self.BEACON_FLOOD_NEW or not self._fire("beacon_flood", now):
            return None
        return Event("beacon_flood", "beacons", "⚠ Wi-Fi beacon flood",
                     f"{len(self._new_aps)} access points never heard before appeared within "
                     f"{self.BEACON_FLOOD_WINDOW:.0f}s (latest \"{f.ssid or '(hidden)'}\" on channel {f.channel or '?'}). "
                     "That is what a beacon spammer looks like: fake networks to fill Wi-Fi lists or hide a real trap.")

    def _karma_event(self, f: Frame, now: float) -> Optional[Event]:
        """One transmitter answering probe requests for many different
        network names: a Karma/MANA rogue access point (Pineapple and
        similar) pretending to be whatever a phone asks for."""
        if not f.ssid:
            return None
        names = self._karma.setdefault(f.addr2, {})
        names[f.ssid] = now
        for ssid in [n for n, t in names.items() if now - t > self.KARMA_WINDOW]:
            del names[ssid]
        if len(self._karma) > 5000:
            for mac in [m for m, n in self._karma.items() if not n]:
                del self._karma[mac]
        if len(names) < self.KARMA_SSIDS or not self._fire("karma:" + f.addr2, now):
            return None
        shown = ", ".join(f'"{n}"' for n in list(names)[:5])
        return Event("karma", f.addr2, "⚠ Rogue access point answering for many networks",
                     f"{f.addr2} answered probe requests as {len(names)} different networks within "
                     f"{self.KARMA_WINDOW:.0f}s ({shown}). A real access point answers only for its own name; this "
                     "is how a Karma/MANA rogue AP lures phones that remember an open network.")

    def _eapol_event(self, f: Frame, now: float) -> Optional[Event]:
        """Handshake harvesting: one client getting message 1 from several
        access points in a minute (hcxdumptool-style PMKID collection), or
        one access point sending message 1 over and over with no reply."""
        if f.eapol_msg == 1:
            ap, client = f.addr2, f.addr1
            aps = self._m1_by_client.setdefault(client, {})
            aps[ap] = now
            for a in [a for a, t in aps.items() if now - t > self.EAPOL_WINDOW]:
                del aps[a]
            pair = self._m1_pairs.setdefault((ap, client), deque())
            pair.append(now)
            while pair and now - pair[0] > self.EAPOL_WINDOW:
                pair.popleft()
            if len(self._m1_by_client) > 5000:
                self._m1_by_client = {c: a for c, a in self._m1_by_client.items() if a}
            if len(self._m1_pairs) > 5000:
                self._m1_pairs = {k: v for k, v in self._m1_pairs.items() if v}
            pmkid = " with a PMKID" if f.pmkid else ""
            if len(aps) >= self.EAPOL_APS and self._fire("eapol:" + client, now):
                return Event("eapol_harvest", client, "⚠ Wi-Fi handshake harvesting",
                             f"{client} started a handshake with {len(aps)} different access points within "
                             f"{self.EAPOL_WINDOW:.0f}s (latest {ap}{pmkid}). A normal device joins one network; "
                             "collecting handshakes or PMKIDs from many is how Wi-Fi passwords are cracked offline.")
            if len(pair) >= self.EAPOL_UNANSWERED and self._fire("eapol:" + ap + client, now):
                return Event("eapol_harvest", ap + client, "⚠ Wi-Fi handshake harvesting",
                             f"{ap} sent the first handshake message{pmkid} to {client} {len(pair)} times within "
                             f"{self.EAPOL_WINDOW:.0f}s without an answer. A client that keeps starting to join and "
                             "never finishes is how PMKIDs are collected for offline password cracking.")
        elif f.eapol_msg == 2:
            # The client answered: this handshake was real, start over.
            self._m1_pairs.pop((f.addr1, f.addr2), None)
        return None

    def _twin_event(self, f: Frame, now: float) -> Optional[Event]:
        if not f.ssid or f.security is None:
            return None
        seen = self._ssids.setdefault(f.ssid, {})
        seen[f.addr3] = (f.security, now)
        for bssid in [b for b, (_, t) in seen.items() if now - t > self.TWIN_WINDOW]:
            del seen[bssid]
        if len(self._ssids) > 5000:
            for ssid in [s for s, b in self._ssids.items() if not b]:
                del self._ssids[ssid]
        kinds = {sec for sec, _ in seen.values()}
        if "open" in kinds and "protected" in kinds and self._fire("twin:" + f.ssid, now):
            open_ones = [b for b, (sec, _) in seen.items() if sec == "open"]
            return Event("evil_twin", f.ssid, "⚠ Possible evil twin Wi-Fi",
                         f"\"{f.ssid}\" is broadcast both with a password and open, from {len(seen)} access "
                         f"points (open: {', '.join(open_ones[:3])}). An open copy of a protected network is "
                         "a classic trap for devices that join by name.")
        return None

    def _hit(self, f: Frame) -> Optional[Hit]:
        bssid = f.addr3 if f.subtype == SUBTYPE_BEACON else f.addr2
        tags: list[str] = []
        evidence: list[str] = []
        name = f.ssid or None
        state: dict = {"ssid": f.ssid or "(hidden)", "channel": f.channel, "security": f.security}
        service_data = None

        info = pwnagotchi_info(f)
        if info is not None or bssid == PWNAGOTCHI_BSSID and f.ies and any(i == IE_PWNAGOTCHI for i, _ in f.ies):
            info = info or {}
            tags.append("pwnagotchi")
            evidence.append("Pwnagotchi beacon")
            name = _clean(info.get("name")) or "Pwnagotchi"
            if isinstance(info.get("pwnd_tot"), int):
                state["handshakes"] = info["pwnd_tot"]
            if _clean(info.get("version")):
                state["version"] = _clean(info.get("version"))

        rid = remote_id_service_data(f)
        if rid:
            uas_ids = [u for u in rid.pop("_uas_ids") if u]
            service_data = rid
            tags.append("remote-id")
            evidence.append("Remote ID (Wi-Fi NAN)" if f.subtype == SUBTYPE_ACTION else "Remote ID beacon")
            name = _clean(uas_ids[0]) if uas_ids else (name or "Drone")

        french = french_remote_id(f)
        if french:
            tags.append("remote-id-fr")
            evidence.append("French Remote ID beacon")
            state.update(french)
            if not rid:
                name = french.get("french_id") or french.get("serial") or name or "Drone"
        if any(i == IE_VENDOR and d[:3] == DJI_DRONEID_OUI for i, d in f.ies):
            tags.append("dji-droneid")
            evidence.append("DJI DroneID beacon")
        # M5Porkchop marks its frames with vendor element 50:52:4B ("PRK"),
        # Fieldwatch catalog 118.
        if any(i == IE_VENDOR and d[:3] == b"PRK" for i, d in f.ies):
            tags.append("porkchop")
            evidence.append("M5Porkchop vendor element")

        lssid = (f.ssid or "").lower()
        for prefix, tag, label in SSID_PREFIXES:
            if lssid.startswith(prefix):
                tags.append(tag)
                evidence.append(label + " SSID")
                break
        else:
            if lssid in SSID_EXACT:
                tag, label = SSID_EXACT[lssid]
                tags.append(tag)
                evidence.append(label)
            else:
                for pattern, tag, label in SSID_PATTERNS:
                    if f.ssid and pattern.search(f.ssid):
                        tags.append(tag)
                        evidence.append(label + " SSID")
                        break
        if self.watch_names and f.ssid:
            from .watchnames import match as _watch_match
            line = _watch_match(f.ssid, self.watch_names)
            if line:
                tags.append("watch-name")
                evidence.append(f"name you watch for ({line})")
        oui = bssid[:8]
        if oui in OUI_TAGS:
            tag, label = OUI_TAGS[oui]
            tags.append(tag)
            evidence.append(label + " OUI")
        if "pineapple" in tags and oui in HAK5_LA_OUIS:
            evidence.append("Hak5 address habit")

        if not tags:
            return None
        state.update(interworking_info(f))
        state.update(beacon_details(f))
        elements = vendor_elements(f)
        if elements:
            state["elements"] = ", ".join(elements)
        state["evidence"] = ", ".join(evidence)
        return Hit(mac=bssid, name=name, tags=[TAG_PREFIX + t for t in tags], rssi=f.rssi,
                   state={k: v for k, v in state.items() if v is not None}, service_data=service_data)


def _is_locally_administered(mac: str) -> bool:
    try:
        return bool(int(mac[:2], 16) & 0x02)
    except ValueError:
        return False


class TrustedNetworks:
    """Watch the Wi-Fi names the operator trusts (their own network, the
    neighbours'). For the first days after a name is added, every access
    point that sends it is learned. After that, a new access point with that
    name warns when it looks unlike the learned ones: weaker security (open
    or WEP where the learned ones use a password), a maker the learned ones
    do not share (or a made-up address), or far louder than any of them.
    A new access point from a learned maker (another mesh node) is learned
    quietly. BlueWatch never joins the network or asks for its password.
    Idea from OffGridPete/Fieldwatch v1.1.35 (Trusted networks)."""

    LOUDER_DB = 15
    MAX_APS = 64
    _SEC_RANK = {"open": 0, "wep": 1, "protected": 2}

    def __init__(self, book: Optional[dict] = None) -> None:
        # ssid -> {"added": epoch, "aps": {bssid: {"sec": str, "rssi": int|None, "seen": epoch}}}
        self.book: dict = book if isinstance(book, dict) else {}
        self.learn_days = 3
        self.dirty = False

    def sync(self, ssids: list[str], learn_days: int, now: float) -> None:
        """Follow the list in settings: add new names (learning starts now),
        forget removed ones."""
        self.learn_days = max(0, int(learn_days))
        wanted = [s for s in dict.fromkeys(x.strip() for x in ssids) if s]
        for ssid in list(self.book):
            if ssid not in wanted:
                del self.book[ssid]
                self.dirty = True
        for ssid in wanted:
            if ssid not in self.book:
                self.book[ssid] = {"added": now, "aps": {}}
                self.dirty = True

    def learning(self, ssid: str, now: float) -> bool:
        net = self.book.get(ssid)
        return bool(net) and now < net["added"] + self.learn_days * 86400

    def status(self, now: float) -> list[dict]:
        return [{"ssid": ssid, "access_points": len(net["aps"]),
                 "learning_hours_left": max(0, round((net["added"] + self.learn_days * 86400 - now) / 3600, 1))}
                for ssid, net in self.book.items()]

    def _learn(self, net: dict, bssid: str, f: Frame, now: float) -> None:
        aps = net["aps"]
        ap = aps.get(bssid)
        if ap is None:
            if len(aps) >= self.MAX_APS:
                return
            ap = aps[bssid] = {"sec": f.security, "rssi": f.rssi, "seen": now}
            self.dirty = True
        else:
            if f.rssi is not None and (ap.get("rssi") is None or f.rssi > ap["rssi"]):
                ap["rssi"] = f.rssi
            if now - ap.get("seen", 0) > 3600:
                ap["seen"] = now
                self.dirty = True

    def hear(self, f: Frame, now: float) -> Optional[Event]:
        if f.subtype not in (SUBTYPE_BEACON, SUBTYPE_PROBE_RESP) or not f.ssid:
            return None
        net = self.book.get(f.ssid)
        if net is None:
            return None
        bssid = f.addr3 if f.subtype == SUBTYPE_BEACON else f.addr2
        if bssid in net["aps"] or self.learning(f.ssid, now):
            self._learn(net, bssid, f, now)
            return None
        known = net["aps"]
        if not known:
            self._learn(net, bssid, f, now)  # nothing learned yet: start with this one
            return None
        reasons = []
        best_sec = max(self._SEC_RANK.get(a.get("sec"), 2) for a in known.values())
        if self._SEC_RANK.get(f.security, 2) < best_sec:
            reasons.append(f"it is {f.security}, the known access points use a password")
        ouis = {b[:8] for b in known}
        if _is_locally_administered(bssid) and not any(_is_locally_administered(b) for b in known):
            reasons.append("its address is made up (locally administered)")
        elif bssid[:8] not in ouis:
            reasons.append(f"its maker block {bssid[:8]} is not one of the known access points'")
        loudest = max((a["rssi"] for a in known.values() if a.get("rssi") is not None), default=None)
        if f.rssi is not None and loudest is not None and f.rssi >= loudest + self.LOUDER_DB:
            reasons.append(f"it is {f.rssi - loudest} dB louder than any known one")
        if not reasons:
            self._learn(net, bssid, f, now)  # same maker, same security: another node
            return None
        return Event("trusted_network", f"{f.ssid}|{bssid}", "⚠ Unknown access point on a trusted network",
                     f"\"{f.ssid}\" is now also sent by {bssid} (channel {f.channel or '?'}"
                     f"{', ' + str(f.rssi) + ' dBm' if f.rssi is not None else ''}), and {'; '.join(reasons)}. "
                     "It could be a new router or a copy set up to catch devices that join by name. "
                     "BlueWatch cannot tell which; check it yourself.")
