"""Device type classification based on vendor and patterns."""

import re

from . import advdecode as _advdecode
from typing import Optional

from . import rtl433
from . import sigtypes as _sigtypes
from .fastpair_models import identify_fastpair_device

# macOS CoreBluetooth provides UUIDs instead of real MAC addresses for privacy.
# These are 36-character strings like "460649E9-2306-1FF2-1272-A8D9B9D9143D".
_MACOS_UUID_RE = re.compile(
    r'^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$'
)

# Tesla's phone-key/key-fob BLE advertisement uses an iBeacon-format
# frame (via a Texas Instruments BLE chip, not an Apple one) with a
# fixed-shape local name: "S" + 16 lowercase hex chars + "C", e.g.
# "S60845be37d53334eC". Checked before the generic iBeacon classification
# below so a Tesla doesn't get labeled as a generic beacon.
_TESLA_KEY_RE = re.compile(r'^S[0-9a-f]{16}C$')

# Tesla's iBeacon frame also carries a fixed proximity UUID
# (74278bda-b644-4520-8f0c-720eaf059935) -- unlike major/minor, which
# rotate, this UUID is the constant part of the frame and identifies the
# beacon format as Tesla's specifically. A second, independent signal
# alongside the name-pattern match above (source: blesploit device
# library, https://blesplo.it/docs/device-library/).
TESLA_IBEACON_UUID = "74278bda-b644-4520-8f0c-720eaf059935"
_TESLA_IBEACON_UUID_HEX = TESLA_IBEACON_UUID.replace("-", "")

# HPE Aruba access points also identify via a fixed iBeacon proximity
# UUID, same idea as Tesla's above (source: blesploit device-library).
ARUBA_IBEACON_UUID = "4152554e-f99b-4a3b-86d0-947070693a78"
_ARUBA_IBEACON_UUID_HEX = ARUBA_IBEACON_UUID.replace("-", "")

# Atrius (Acuity) shopping-cart tags -- a plain iBeacon with a fixed
# proximity UUID. Still TYPE_BEACON; this only names it. The advertisement
# does not say which store. Source: OffGridPete/Fieldwatch Catalog 89
# (v1.1.19, MIT licensed).
ATRIUS_IBEACON_UUID = "5993a94c-7d97-4df7-9abf-e493bfd5d000"
_ATRIUS_IBEACON_UUID_HEX = ATRIUS_IBEACON_UUID.replace("-", "")

# Aruba AP local names follow "AP-" + 12 hex chars (source: same manifest).
_ARUBA_NAME_RE = re.compile(r'^AP-[0-9a-f]{12}$', re.IGNORECASE)

# Meta Quest: "Quest", "Quest 3S", "Quest-...", "Meta Quest ...".
_QUEST_NAME_RE = re.compile(r'^(Quest|Quest[ -].*|Meta Quest.*)$')
# Benshi-platform radios (BTECH/Radioddity/Vero), Icom ID-52 and VS-3,
# Kenwood KHS-55BT/56BT, Yaesu SSM-BT10/20, VGC BHM-88, and phone PTT
# buttons (Pryme, MobilitySound). Exact published names.
_TWO_WAY_RADIO_RE = re.compile(
    r'^(UV-PRO|UV-50PRO|GA-5WB|VR-N75|VR-N76|VR-N7500|VR-N7600|DB50-B|'
    r'ICOM BT\(ID-52\)|ICOM BT-002|KHS-55BT|KHS-56BT.*|SSM-BT10|SSM-BT20|BHM-88|'
    r'PTT-Z|PTT-AZ|PTT-Z01|'
    # Fieldwatch catalog 113: Icom IC-705 / ID-5200 / UT-137, the exact
    # Wireless-CPS name a handheld uses, TIDRADIO TD-H9, AINA PTT button.
    r'ICOM BT\(IC-705\)|ICOM BT\(ID-5200\)|ICOM BT-003|walkie-talkie|TD-H9.*|ASB[0-9A-Za-z]{6}|'
    # Motorola Solutions WM500 wireless mic, name ends in the last 4 of its
    # address (Motorola manual MN006039A01, via the Scrying Glass SD card)
    r'WM500_[0-9A-F]{4})$')
# BLE KISS TNC (packet-radio modem for APRS/Winlink apps) and Coda-style
# PTT buttons (Blu-PTT), by service UUID (Fieldwatch catalog 113).
TWO_WAY_RADIO_SERVICE_UUIDS = ("00000001ba2a46c9ae4901b0961f68bb", "2320ae588394465295f70a872ac0958f")


def is_macos_uuid(address: str) -> bool:
    """Check if a device address is a macOS CoreBluetooth UUID.

    macOS does not expose real MAC addresses for BLE devices. Instead,
    CoreBluetooth assigns a per-device UUID that Bleak passes through.
    """
    return bool(_MACOS_UUID_RE.match(address))


def is_randomized_mac(mac: str) -> bool:
    """Check if MAC address is locally administered (randomized for privacy).

    Modern devices randomize their MAC addresses by setting the
    locally administered bit (bit 1 of first byte).

    Returns False for macOS UUID-format addresses since the bit-checking
    logic is not applicable to UUIDs.
    """
    if is_macos_uuid(mac):
        return False
    try:
        first_byte = int(mac.split(":")[0], 16)
        return bool(first_byte & 0x02)
    except (ValueError, IndexError):
        return False


def behavioral_fingerprint(
    service_uuids: Optional[list[str]],
    manufacturer_data: Optional[dict],
    service_data: Optional[dict],
    appearance: Optional[int],
) -> Optional[str]:
    """A stable signature from an advertisement's *shape* (which service
    UUIDs/manufacturer IDs/appearance it carries), independent of MAC or
    name -- inspired by AntiHunter's randomized-MAC correlation (IE
    fingerprinting/channel/timing/RSSI). We don't have raw 802.11-style
    frame access via bleak (no sequence numbers, no channel), so this is a
    reduced-fidelity version: the advertised field *set* only. Used as a
    fallback identity-linking signal when a device has no stable name to
    match rotations by (see upsert_device()).

    Deliberately returns None (no fingerprint, don't even try to link) when
    the signal is too weak to be distinctive -- a single generic field like
    "manufacturer 0x004C" alone matches roughly half of all Apple devices
    in the area, so linking on that alone would merge unrelated phones.
    Requires at least 2 independent signals before it will identify.
    """
    parts = set()
    for u in (service_uuids or []):
        parts.add(f"uuid:{u.lower()}")
    for cid in (manufacturer_data or {}):
        parts.add(f"mfg:{cid:#06x}" if isinstance(cid, int) else f"mfg:{cid}")
    for sid in (service_data or {}):
        parts.add(f"svc:{str(sid).lower()}")
    if appearance is not None:
        parts.add(f"appearance:{appearance}")
    if len(parts) < 2:
        return None
    return "|".join(sorted(parts))


# Device type constants
TYPE_PHONE = "phone"
TYPE_TABLET = "tablet"
TYPE_LAPTOP = "laptop"
TYPE_COMPUTER = "computer"
TYPE_WATCH = "watch"
TYPE_HEADPHONES = "audio"
TYPE_SPEAKER = "speaker"
TYPE_TV = "tv"
TYPE_VEHICLE = "vehicle"
TYPE_SMART_HOME = "smart"
TYPE_WEARABLE = "wearable"
TYPE_GAMING = "gaming"
TYPE_CAMERA = "camera"
TYPE_PRINTER = "printer"
TYPE_NETWORK = "network"
TYPE_TRACKER = "tracker"
TYPE_FLIPPER = "flipper"
TYPE_GLASSES = "glasses"
TYPE_BEACON = "beacon"
TYPE_MESH = "mesh"
TYPE_SKIMMER = "skimmer"
TYPE_DRONE = "drone"
TYPE_ATTACK = "attack"
TYPE_LOCK = "lock"
TYPE_METER = "meter"
TYPE_RADIO = "radio"
TYPE_HEALTH = "health"
TYPE_UNKNOWN = "unknown"

# Rotation handover check for behavioral_fingerprint() links. Idea from
# lukeswitz/AntiHunter's randomization.cpp (rotation gap, RSSI consistency;
# AGPL, idea only, no code); thresholds are BlueWatch's own. A phone that
# rotates its address goes quiet on the old one and shows up on the new one
# within seconds, from the same spot, so its signal barely moves.
ROTATION_MAX_RSSI_JUMP = 15     # dB between the old address's last reading and the new one
ROTATION_AMBIGUITY_MARGIN = 5   # score points the best candidate must win by


def pick_rotation_match(candidates: list[dict], new_rssi: Optional[int]) -> Optional[dict]:
    """Choose which quiet address a new randomized address most likely took
    over from, or None when no candidate fits or two fit about equally well.

    Each candidate is a dict with `gap_s` (seconds since it was last seen,
    i.e. how long before the new address appeared) and `last_rssi` (its last
    reading, or None). Lower score is better: one point per dB of RSSI change
    and one per minute of silence. Unknown RSSI counts as a middling 10 dB.
    Refusing ambiguous cases is deliberate: two identical earbuds in the same
    room must not be merged into one identity."""
    scored = []
    for cand in candidates:
        last = cand.get("last_rssi")
        if last is not None and new_rssi is not None:
            jump = abs(int(new_rssi) - int(last))
            if jump > ROTATION_MAX_RSSI_JUMP:
                continue
        else:
            jump = 10
        scored.append((jump + max(0.0, float(cand.get("gap_s") or 0)) / 60.0, cand))
    if not scored:
        return None
    scored.sort(key=lambda x: x[0])
    if len(scored) > 1 and scored[1][0] - scored[0][0] < ROTATION_AMBIGUITY_MARGIN:
        return None
    return scored[0][1]


# GAP Appearance (advertising AD type 0x19) is a Bluetooth SIG-standardized
# 16-bit device-category code -- the high 10 bits are a category, e.g.
# 192 = "Watch", 832 = "Heart Rate Sensor", 2112 = "Audio Sink". Unlike
# every other signal in this file it's vendor-independent, so it's a
# useful generic fallback for devices with no company-ID/UUID/name match.
# Not every peripheral includes it, and bleak only exposes it via the
# BlueZ backend's raw D-Bus properties (see scanner.py's
# _extract_appearance()). Idea from blesploit's device_type_meta manifest
# ("has_gap_device_type_hints"), category values from the Bluetooth SIG
# Assigned Numbers "Appearance Values" table. Only unambiguous categories
# are mapped -- e.g. "Remote Control"/"Control Device" are deliberately
# left out, too broad to guess a type from.
APPEARANCE_CATEGORY_MAP = {
    1: TYPE_PHONE,          # Phone
    2: TYPE_COMPUTER,       # Computer
    3: TYPE_WATCH,          # Watch
    5: TYPE_TV,             # Display
    7: TYPE_GLASSES,        # Eye-glasses
    8: TYPE_TRACKER,        # Tag
    9: TYPE_TRACKER,        # Keyring (key finders)
    12: TYPE_WEARABLE,      # Thermometer
    13: TYPE_WEARABLE,      # Heart Rate Sensor
    14: TYPE_WEARABLE,      # Blood Pressure
    15: TYPE_GAMING,        # Human Interface Device
    16: TYPE_WEARABLE,      # Glucose Meter
    17: TYPE_WEARABLE,      # Running/Walking Sensor
    18: TYPE_WEARABLE,      # Cycling
    20: TYPE_NETWORK,       # Network Device
    21: TYPE_SMART_HOME,    # Sensor
    22: TYPE_SMART_HOME,    # Light Fixtures
    23: TYPE_SMART_HOME,    # Fan
    24: TYPE_SMART_HOME,    # HVAC
    25: TYPE_SMART_HOME,    # Air Conditioning
    26: TYPE_SMART_HOME,    # Humidifier
    27: TYPE_SMART_HOME,    # Heating
    28: TYPE_SMART_HOME,    # Access Control
    30: TYPE_SMART_HOME,    # Power Device
    31: TYPE_SMART_HOME,    # Light Source
    32: TYPE_SMART_HOME,    # Window Covering
    33: TYPE_HEADPHONES,    # Audio Sink
    34: TYPE_HEADPHONES,    # Audio Source
    35: TYPE_VEHICLE,       # Motorized Vehicle
    36: TYPE_SMART_HOME,    # Domestic Appliance
    37: TYPE_HEADPHONES,    # Wearable Audio Device
    39: TYPE_TV,            # AV Equipment
    40: TYPE_TV,            # Display Equipment
    41: TYPE_WEARABLE,      # Hearing aid
    42: TYPE_GAMING,        # Gaming
}


def classify_by_appearance(appearance: Optional[int]) -> Optional[str]:
    """Classify a device from its GAP Appearance value. Returns device
    type or None if absent/unmapped."""
    if appearance is None:
        return None
    category = appearance >> 6
    return APPEARANCE_CATEGORY_MAP.get(category)


# Google Fast Pair's "Device type" category, as it appears in the bundled
# Model ID registry (see fastpair_models.py), mapped onto BlueWatch's own
# TYPE_* constants. Most rows use the named enum string; a handful of
# rarer categories only ever appear as a raw numeric ordinal in the source
# data (see fastpair_models.py's comment for how those were identified).
FASTPAIR_DEVICE_TYPE_MAP = {
    "TRUE_WIRELESS_HEADPHONES": TYPE_HEADPHONES,
    "HEADPHONES": TYPE_HEADPHONES,
    "SPEAKER": TYPE_SPEAKER,
    "WEAR_OS": TYPE_WATCH,
    "AUTOMOTIVE": TYPE_VEHICLE,
    "ANDROID_AUTO": TYPE_VEHICLE,
    "INPUT_DEVICE": TYPE_GAMING,
    "WEARABLE": TYPE_WEARABLE,
    "10": TYPE_GLASSES,   # Google Glass Enterprise Edition 2
    "11": TYPE_TRACKER,   # Tags/finders
    "12": TYPE_COMPUTER,  # Chromebook/Chromebox/Chromebase
    "13": TYPE_PHONE,     # Galaxy phones
    "16": TYPE_PRINTER,   # instax mini Link photo printers
    "17": TYPE_GAMING,    # Wireless mice (HID)
}


def identify_fastpair_type(service_data: Optional[dict]) -> Optional[str]:
    """Resolve a device type from a Fast Pair Model ID broadcast in
    service_data, via the bundled Model ID registry. Returns None if
    there's no Fast Pair service_data, the Model ID isn't in the
    registry, or its category doesn't map to a known type."""
    match = identify_fastpair_device(service_data)
    if not match or not match.get("device_type_raw"):
        return None
    return FASTPAIR_DEVICE_TYPE_MAP.get(match["device_type_raw"])

# Icons for each device type (using simple ASCII for terminal compatibility)
TYPE_ICONS = {
    TYPE_PHONE: "[PHN]",
    TYPE_TABLET: "[TAB]",
    TYPE_LAPTOP: "[LAP]",
    TYPE_COMPUTER: "[PC]",
    TYPE_WATCH: "[WCH]",
    TYPE_HEADPHONES: "[AUD]",
    TYPE_SPEAKER: "[SPK]",
    TYPE_TV: "[TV]",
    TYPE_VEHICLE: "[CAR]",
    TYPE_SMART_HOME: "[IOT]",
    TYPE_WEARABLE: "[WRB]",
    TYPE_GAMING: "[GAM]",
    TYPE_CAMERA: "[CAM]",
    TYPE_PRINTER: "[PRT]",
    TYPE_NETWORK: "[NET]",
    TYPE_TRACKER: "[TRK]",
    TYPE_FLIPPER: "[FLP]",
    TYPE_GLASSES: "[GLS]",
    TYPE_BEACON: "[BCN]",
    TYPE_MESH: "[MSH]",
    TYPE_SKIMMER: "[SKM]",
    TYPE_DRONE: "[UAS]",
    TYPE_ATTACK: "[ATK]",
    TYPE_LOCK: "[LCK]",
    TYPE_METER: "[MTR]",
    TYPE_RADIO: "[RAD]",
    TYPE_HEALTH: "[MED]",
    TYPE_UNKNOWN: "[---]",
}

# Human-readable labels
TYPE_LABELS = {
    TYPE_PHONE: "Phone",
    TYPE_TABLET: "Tablet",
    TYPE_LAPTOP: "Laptop",
    TYPE_COMPUTER: "Computer",
    TYPE_WATCH: "Watch",
    TYPE_HEADPHONES: "Audio",
    TYPE_SPEAKER: "Speaker",
    TYPE_TV: "TV/Display",
    TYPE_VEHICLE: "Vehicle",
    TYPE_SMART_HOME: "Smart Home",
    TYPE_WEARABLE: "Wearable",
    TYPE_GAMING: "Gaming",
    TYPE_CAMERA: "Camera",
    TYPE_PRINTER: "Printer",
    TYPE_NETWORK: "Network",
    TYPE_TRACKER: "Tracker",
    TYPE_FLIPPER: "Flipper Zero",
    TYPE_GLASSES: "Smart Glasses (Meta)",
    TYPE_BEACON: "Beacon (iBeacon)",
    TYPE_MESH: "Mesh Radio",
    TYPE_SKIMMER: "Possible Skimmer",
    TYPE_DRONE: "Drone (Remote ID)",
    TYPE_ATTACK: "Attack Tool",
    TYPE_LOCK: "Smart Lock",
    TYPE_METER: "Utility Meter",
    TYPE_RADIO: "Two-way Radio",
    TYPE_HEALTH: "Health Device",
    TYPE_UNKNOWN: "Unknown",
}

# Bluetooth SIG company identifiers (manufacturer-specific data), used for
# fingerprints that are far more specific than a vendor-OUI/name guess --
# see https://bitbucket.org/bluetooth-SIG/public/raw/main/assigned_numbers/company_identifiers/company_identifiers.yaml
COMPANY_ID_APPLE = 0x004C
COMPANY_ID_FLIPPER = 0x0E29
# Flipper Devices' own IEEE MAC-OUI, independent of the company ID above --
# some firmware/advert modes carry a fixed vendor MAC without the company-ID
# manufacturer-data field, so this is checked as a second, unrelated signal
# for the same device. Verified directly against IEEE's own MA-L registry
# (standards-oui.ieee.org/oui/oui.csv) and Wireshark's manuf database.
# Source: OffGridPete/Fieldwatch (MIT licensed).
FLIPPER_MAC_OUI = "0C:FA:22"
# The older, pre-IEEE-assignment MAC prefix -- Flipper Devices' own
# official account confirmed 0C:FA:22 is the NEW prefix ("From this
# moment our new products will have MAC addresses starting from
# 0C:FA:22", Sept 2024), implying every unit sold before that still
# advertises 80:E1:26. Missing this one is a confirmed real gap: a real
# Flipper Zero seen live (name "Uw1n1p") was misclassified until this was
# added, caught by comparing against blesploit's own detection of the
# same physical device. Independently cross-checked against a second,
# unrelated source (InnerFireZ/flipper-detector, a dedicated bluetoothctl-
# based Flipper detector script that greps for this exact same prefix) --
# not in the IEEE MA-L registry at all, which fits a pre-assignment
# firmware-chosen prefix rather than a registered one.
FLIPPER_MAC_OUI_LEGACY = "80:E1:26"
# Flock Safety ALPR (automatic license-plate reader) camera BLE radio --
# IEEE OUI, cross-referenced against Fieldwatch's own Catalog 82 (v1.1.15,
# 28 Sep 2026, MIT licensed): "Extra attention is IEEE B4:1E:52 and
# Flock / FLCK / Flock-* / Condor / Falcon / Sparrow names only." Their
# notes also mention dropping a previously-used UGSI OUI (E0:4F:43) because
# it caused false positives on Ring- SSIDs -- that OUI is deliberately not
# included here for the same reason.
FLOCK_MAC_OUI = "B4:1E:52"
# Flock BLE names, matched whole rather than as substrings. "Flock" used
# to match anywhere in a name, as did the bird codenames Condor/Falcon/
# Sparrow, which hit ordinary products. Now the specific names below are
# medium evidence on their own. Bird codenames (whole word) and "flock"
# inside a longer name are only low evidence, so they need a second clue.
# Sources: dagnazty/awokxdag camera_signatures.h (v1.7.8, MIT) and
# OffGridPete/Fieldwatch Catalog 82 (MIT).
_FLOCK_NAME_RE = re.compile(
    r'^(flock|flck|flockcam|pigvision|penguin|fs ext battery'
    r'|(flock|flck)[-_ ].+|penguin-\d{1,12}|fs-[0-9a-f]{4,8})$',
    re.IGNORECASE)
_FLOCK_WEAK_NAME_RE = re.compile(r'flock|\b(condor|falcon|sparrow)\b', re.IGNORECASE)
# Axon Enterprise (body cameras, fleet cameras, docks). IEEE MA-L block.
AXON_MAC_OUI = "00:25:DF"
_AXON_NAME_RE = re.compile(r'^(axon (body|flex|fleet|dock)|axon-x)', re.IGNORECASE)  # Axon-X: Kismet's bodycam rule
# Bluetooth SIG company ID "TASER International" (= Axon), and the 16-bit
# member service UUIDs registered to TASER (0xFE6B, 0xFE6C) and Axon
# (0xFC81). Unlike the OUI these still match on randomized addresses.
# Source: colonelpanichacks/axeoff (MIT), checked against the SIG registry.
COMPANY_ID_AXON = 0x034D
AXON_SERVICE_SHORT_UUIDS = frozenset({0xFC81, 0xFE6B, 0xFE6C})
# The tag a real Axon body camera puts in its advertisement, in either byte
# order, independent of its (randomized) address; and Utility's BodyWorn
# body-cam remote by name. Source: skizzophrenic/SquachWatch-CYD v1.37
# (field captures via all-cameras-are-beacons / nite-oui-collection).
AXON_BWC_TAGS = (b"BWCDEVICE", b"BWCDEVICE"[::-1])
_BODYWORN_NAME_RE = re.compile(r'bodyworn', re.IGNORECASE)
# Flipper Devices: a Flipper Zero advertises one of its service UUIDs
# 0x3080-0x3083 (and its name). Flipper's company ID 0x0E29 and UUID 0x308A
# are what the BUSY Bar, Flipper's desk sign, sends; a Zero never does.
# Source: SquachWatch-CYD (bench test, busybar-firmware ble_advertise.c).
FLIPPER_ZERO_SHORT_UUIDS = frozenset({0x3080, 0x3081, 0x3082, 0x3083})
BUSY_BAR_SHORT_UUID = 0x308A
# XUNTONG, possibly the Flock external battery pack. The company ID is
# not specific to Flock, so it is low evidence on its own.
COMPANY_ID_XUNTONG = 0x09C8
# Custom services seen on Flock Raven (acoustic gunshot sensor). One is low
# evidence, two or more distinct services are medium. Generic services
# (0x180A/0x1809/0x1819) are deliberately left out. The whole range
# 0x3100-0x3500 counts, not only the round values: 0x3101/0x3102 are the
# ones that report its GPS position. The SIG has assigned nothing there.
# Source: colonelpanichacks/flock-you (MIT), via SquachWatch-CYD #15.
RAVEN_SERVICE_RANGE = (0x3100, 0x3500)
# Flock accessory GATT service, from the GATT table in a Flock camera's
# firmware dump (flock-you, MIT). Specific enough to be medium alone.
FLOCK_GATT_SERVICE_UUID = "e8ccbb38-9532-46a8-9fe5-1814df172e6f"
# A Penguin battery pack on its other firmware names itself by its bare
# ten-digit serial (flock-you). Any gadget could be called that, so low.
_FLOCK_SERIAL_NAME_RE = re.compile(r'^\d{10}$')

SURVEILLANCE_LOW = "low"
SURVEILLANCE_MEDIUM = "medium"
SURVEILLANCE_HIGH = "high"
# Swapfiets e-bike lock (source: blesploit device-library)
COMPANY_ID_SWAPFIETS = 0x020F
# Smart-lock company IDs -- each names a lock maker specifically enough to
# classify without a name/UUID check (unlike the generic vendor-company-ID
# fallback map further down, these only ever mean "this is a smart lock").
# Source: OffGridPete/Fieldwatch (MIT licensed), cross-verified against the
# Bluetooth SIG's own company_identifiers registry (see URL above):
#   0x012E -> "ASSA ABLOY" (exact match)
#   0x0124 -> "HID Global" (exact match -- ASSA ABLOY subsidiary)
#   0x0BDE -> "Yale" (exact match -- ASSA ABLOY brand)
#   0x0199 -> "SALTO SYSTEMS S.L." (exact match)
#   0x01D1 -> "August Home, Inc" (exact match)
#   0x013B -> "Allegion" (exact match -- Schlage's parent company)
COMPANY_ID_ASSA_ABLOY = 0x012E
COMPANY_ID_HID_GLOBAL = 0x0124
COMPANY_ID_YALE = 0x0BDE
COMPANY_ID_SALTO = 0x0199
COMPANY_ID_AUGUST = 0x01D1
COMPANY_ID_ALLEGION = 0x013B
# Second batch, source: OffGridPete/Fieldwatch (MIT licensed), each
# cross-verified against the Bluetooth SIG's own company_identifiers
# registry (see URL above):
#   0x0725 -> "Tedee Sp. z o.o." (exact match)
#   0x05BA -> "igloohome" (exact match)
#   0x014B -> "Master Lock" (exact match -- Bluetooth padlocks)
#   0x015E -> "Unikey Technologies, Inc." (exact match -- makes the BLE
#             module inside Kwikset's Kevo lock line)
#   0x0C64 -> "dormakaba Holding AG" (exact match -- Saflok/Oracode
#             hotel and commercial door hardware)
#   0x0196 -> "Paxton Access Ltd" (exact match -- Net2 commercial door
#             readers/access-control panels)
COMPANY_ID_TEDEE = 0x0725
COMPANY_ID_IGLOOHOME = 0x05BA
COMPANY_ID_MASTER_LOCK = 0x014B
COMPANY_ID_KEVO = 0x015E
COMPANY_ID_DORMAKABA = 0x0C64
COMPANY_ID_PAXTON = 0x0196
SMART_LOCK_COMPANY_IDS = frozenset({
    COMPANY_ID_ASSA_ABLOY,
    COMPANY_ID_HID_GLOBAL,
    COMPANY_ID_YALE,
    COMPANY_ID_SALTO,
    COMPANY_ID_AUGUST,
    COMPANY_ID_ALLEGION,
    COMPANY_ID_TEDEE,
    COMPANY_ID_IGLOOHOME,
    COMPANY_ID_MASTER_LOCK,
    COMPANY_ID_KEVO,
    COMPANY_ID_DORMAKABA,
    COMPANY_ID_PAXTON,
})

# Smart-home hub/appliance company IDs that aren't locks themselves but
# are close cousins of the lock list above (same "vendor-strength, no
# name/UUID needed" tier). Source: OffGridPete/Fieldwatch (MIT
# licensed), cross-verified against the Bluetooth SIG registry:
#   0x0878 -> "The Chamberlain Group, Inc." (exact match -- myQ garage
#             door hub/opener)
#   0x0434 -> "Hatch Baby, Inc." (exact match -- Hatch Rest/Restore
#             nursery sound machines)
COMPANY_ID_CHAMBERLAIN = 0x0878
COMPANY_ID_HATCH_BABY = 0x0434
SMART_HOME_COMPANY_IDS = frozenset({
    COMPANY_ID_CHAMBERLAIN,
    COMPANY_ID_HATCH_BABY,
    0x06A8,  # GD Midea Air-Conditioning (Fieldwatch catalog 112)
})

# Commercial fleet/vehicle telematics -- a genuinely different category
# from the phone-as-key/infotainment OEM list below (this is a
# third-party tracking unit bolted onto a vehicle, not the vehicle
# maker's own BLE), but resolves to the same TYPE_VEHICLE output.
# Source: OffGridPete/Fieldwatch (MIT licensed); 0x0B6B -> "Samsara
# Networks, Inc" (exact match against the Bluetooth SIG registry).
COMPANY_ID_SAMSARA = 0x0B6B
COMPANY_ID_META_PLATFORMS = 0x01AB
COMPANY_ID_META_PLATFORMS_TECH = 0x058E
# Dedicated smart-glasses makers only -- deliberately not including
# multi-product companies (Google, Samsung, Amazon, Lenovo, etc.) since
# they'd misclassify unrelated phones/earbuds/laptops as glasses too.
COMPANY_ID_EVEN_REALITIES = 0x10F9
COMPANY_ID_VUZIX = 0x060C
# Luxottica (Ray-Ban Meta's actual eyewear manufacturer, a joint
# venture with Meta) and Snapchat Inc (Spectacles is its only BLE
# hardware product) are both dedicated-enough to add bare, same tier
# as the two above. Source: BenGeorgie55/BLE-Scanner (AGPLv3 -- company
# ID *values* only were taken, not any code/structure, and each was
# independently cross-verified against the Bluetooth SIG registry
# rather than trusted from that repo):
#   0x0D53 -> "Luxottica Group S.p.A" (exact match)
#   0x03C2 -> "Snapchat Inc" (exact match)
COMPANY_ID_LUXOTTICA = 0x0D53
COMPANY_ID_SNAP = 0x03C2
COMPANY_ID_MICROSOFT = 0x0006

# More vendor company IDs (source: blesploit device-library vendor
# manifests -- each is just an icon/name match there, ported here as a
# vendor-strength signal equivalent to the existing VENDOR_PATTERNS name
# guesses, but working even when the advertised name doesn't contain the
# brand name).
COMPANY_ID_GARMIN = 0x0087
COMPANY_ID_XIAOMI = 0x038F
COMPANY_ID_SONOS = 0x05A7
COMPANY_ID_POLAR = 0x006B
COMPANY_ID_SAMSUNG = 0x0075
COMPANY_ID_SONY = 0x012D
COMPANY_ID_HUAWEI = 0x027D
COMPANY_ID_ONEPLUS = 0x072F
COMPANY_ID_LG = 0x00C4
# HPE Aruba access points (enterprise WiFi infra, not a personal device --
# useful to flag distinctly as Network rather than Unknown/generic beacon).
COMPANY_ID_ARUBA = 0x011B

# Vehicle OEM phone-as-key / infotainment company IDs -- each covers a
# manufacturer's whole BLE product line (phone-as-key systems, in-car
# infotainment units), same "vendor-strength" tier as the block above.
# Source: OffGridPete/Fieldwatch (MIT licensed, https://github.com/OffGridPete/Fieldwatch,
# formerly Spectre-APK), an Android BLE/WiFi signal-identification app --
# its DefaultCatalog.kt oemVehicle() fleet definitions. Cross-checked
# every ID below against the Bluetooth SIG's own company_identifiers.yaml
# registry (see URL above) and confirmed each resolves to the expected
# automaker. Tesla already has a much more specific detector (its key
# fob's iBeacon proximity UUID, see TESLA_IBEACON_UUID below) so isn't
# duplicated here as a bare company-ID match.
COMPANY_ID_FORD = 0x0723
COMPANY_ID_HONDA = 0x0915
COMPANY_ID_HYUNDAI = 0x0826
COMPANY_ID_TOYOTA = 0x0977
COMPANY_ID_NISSAN = 0x0BA6
COMPANY_ID_SUBARU = 0x0A10
COMPANY_ID_BMW = 0x05EB
COMPANY_ID_VOLKSWAGEN = 0x011F
COMPANY_ID_PORSCHE = 0x0120
COMPANY_ID_JAGUAR_LAND_ROVER = 0x020B
COMPANY_ID_BYD = 0x0C34

VEHICLE_OEM_COMPANY_IDS = frozenset({
    COMPANY_ID_FORD,
    COMPANY_ID_HONDA,
    COMPANY_ID_HYUNDAI,
    COMPANY_ID_TOYOTA,
    COMPANY_ID_NISSAN,
    COMPANY_ID_SUBARU,
    COMPANY_ID_BMW,
    COMPANY_ID_VOLKSWAGEN,
    COMPANY_ID_PORSCHE,
    COMPANY_ID_JAGUAR_LAND_ROVER,
    COMPANY_ID_BYD,
})

# Same OEMs' phone-as-key/infotainment advertised local-name substrings
# (case-insensitive) -- a fallback for scanners that don't surface
# manufacturer data (e.g. iOS, same limitation noted for Tesla's
# iOS-fallback name check elsewhere in this file). Source: same
# Fieldwatch catalog, its bleName() (name-contains) rules for these OEMs.
VEHICLE_OEM_NAME_PATTERNS = (
    "ford", "lincoln", "honda", "acura", "hyundai", "genesis",
    "toyota", "lexus", "nissan", "infiniti", "subaru", "bmw",
    "volkswagen", "porsche", "jaguar", "land rover", "range rover", "byd",
)

# BLE tire-pressure sensors (TPMS) -- a genuinely separate thing from the
# phone-as-key/infotainment OEM patterns above, and from the vast
# majority of TPMS in the wild: most factory-fitted valve-stem TPMS is a
# proprietary 315/433 MHz RF protocol (not Bluetooth at all -- would need
# an SDR, not BLE hardware BlueWatch has, same dead-end conclusion as
# this session's earlier Zigbee/butterfly research). These specific
# aftermarket/specialty sensors are confirmed genuinely BLE. Source:
# OffGridPete/Fieldwatch (MIT licensed), its goodyearTpms()/
# schraderTpms()/pacificTpms()/teslaTstpms() fleet definitions --
# company IDs cross-checked against the Bluetooth SIG registry (see URL
# above):
#   0x0B99 -> "The Goodyear Tire & Rubber Company" (exact match)
#   0x0601 -> "Schrader Electronics" (exact match) -- their aftermarket
#             BLE TPMS (AirCheck, trailer, RV), not factory valve stems
#   0x0E32 -> "PACIFIC INDUSTRIAL CO., LTD." (exact match) -- OEM tire
#             electronics used as BLE TPMS on some newer vehicles
# Fieldwatch's "Huf" entry (company ID 0x070A) is NOT included here --
# that ID doesn't appear anywhere in the current Bluetooth SIG registry
# snapshot, and an unverifiable ID isn't worth the false-positive risk.
# Its FOBO entry (aftermarket BLE tire-pressure sensor) is also skipped
# as a company-ID match: Fieldwatch's own 0x0127 resolves in the SIG
# registry to "Salutica Allied Solutions", a BLE module/chipset OEM --
# i.e. that ID identifies FOBO's chip *supplier*, not FOBO exclusively,
# so trusting it alone risks misclassifying other Salutica-chipset
# products (earbuds, health devices, etc.) as vehicle TPMS. FOBO and
# Tesla's own tsTPMS sensor are instead only matched by their advertised
# name below, which is specific enough alone.
VEHICLE_TPMS_COMPANY_IDS = frozenset({
    0x0B99,  # Goodyear intelligent-tire BLE
    0x0601,  # Schrader aftermarket BLE TPMS
    0x0E32,  # Pacific Industrial OEM tire electronics
})
# Tesla's tire sensor ("tsTPMS...") and FOBO's aftermarket sensor line
# both self-identify clearly enough in the advertised name alone.
VEHICLE_TPMS_NAME_PREFIXES = ("tsTPMS", "FOBO")

# Apple's Continuity/manufacturer-data "type" byte (first byte of the
# payload after the company ID) that identifies an offline-finding /
# Find My network broadcast -- this is what an AirTag (or any other
# Find My accessory) sends while separated from its owner. Checking for
# this specific byte (rather than just company ID 0x004C, which matches
# every Apple device) is what actually distinguishes an AirTag from an
# iPhone/AirPods/etc.
APPLE_FINDMY_TYPE_BYTE = 0x12

# Apple's Continuity "Proximity Pairing" message (type 0x07 -- the same
# message type used for the AirPods pairing popup) carries a product-id
# byte at payload offset 2 (offset 4 in the raw advert, minus the 2-byte
# company ID). 0x05 there specifically means "new/unpaired AirTag" --
# the broadcast that triggers the "Connect New AirTag?" popup on a
# nearby iPhone. This catches a brand-new AirTag someone just unboxed
# nearby, before it would ever start Find My/offline-finding broadcasts
# (type 0x12 above), which only start once it's actually separated from
# an owner. Cross-checked against cifertech/ESP32-DIV's AirTag Sniffer.
APPLE_PROXIMITY_PAIRING_TYPE_BYTE = 0x07
APPLE_NEW_AIRTAG_PRODUCT_BYTE = 0x05

# When the Proximity Pairing prefix byte (payload offset 2) is 0x01 rather
# than the AirTag-setup value above, the next two bytes are a big-endian
# device-model code identifying the specific AirPods/Beats model -- cross-
# verified against two independent reverse-engineering sources that agree
# on both the byte layout and the six known model codes: furiousMAC/
# continuity (Naval Postgraduate School, GPLv2 Wireshark dissector --
# github.com/furiousMAC/continuity/blob/master/messages/proximity_pairing.md,
# value_string table in dissector/4.4.0/packet-bthci_cmd.c) and seemoo-lab/
# BTLEmap-Framework (github.com/seemoo-lab/BTLEmap-Framework,
# AirPodsBLEDecoder.swift). These are bare hex-code -> product-name facts,
# independently reimplemented here in Python, not copied source code.
APPLE_AIRPODS_PREFIX_BYTE = 0x01
APPLE_AIRPODS_MODEL_MAP: dict[int, tuple[str, str]] = {
    0x0220: ("AirPods (1st generation)", TYPE_HEADPHONES),
    0x0f20: ("AirPods (2nd generation)", TYPE_HEADPHONES),
    0x0e20: ("AirPods Pro", TYPE_HEADPHONES),
    0x0320: ("Powerbeats3", TYPE_HEADPHONES),
    0x0520: ("BeatsX", TYPE_HEADPHONES),
    0x0620: ("Beats Solo3", TYPE_HEADPHONES),
}

# Apple concatenates multiple independent Continuity messages back-to-back
# in a single manufacturer-data blob under company ID 0x004C -- each its
# own type(1)+length(1)+payload(length) TLV, not one fixed-format message
# as earlier code here assumed. Confirmed against two independent
# authoritative sources that agree byte-for-byte on the walk algorithm:
# furiousMAC/continuity's Wireshark dissector (dissector/4.4.0/
# packet-bthci_cmd.c) and, more directly, blesploit's own real shipping
# firmware/device-library implementation (vendors/apple/apple_dispatcher/
# observer/adv_decode.lua's extract/scan loop, and apple_nearby_info's own
# adv_decode.lua parse() loop -- both walk `type, len = data[pos],
# data[pos+1]; pos += 2; if len == 0 or pos+len-1 > #data then break; ...
# pos += len`, i.e. a zero-length TLV terminates the walk, not just an
# overrun). Real-world evidence: a device seen broadcasting both a "0x09"
# and a "0x16" message in the same advert (blesploit app, observed by the
# user), and a real Apple Watch capture (user's own ESP32-S3 running
# blesploit's firmware) whose advert is Handoff (0x0C) followed by Nearby
# Info (0x10) -- confirming both that chaining happens in practice and
# that 0x0C really is Handoff (blesploit's own `continuity_has_handoff`
# attribute, backed by a dedicated apple_handoff/ observer). Every
# function below that reads an Apple payload walks the full chain via
# this helper instead of only inspecting the first message.
def _walk_apple_tlvs(payload: bytes) -> list[tuple[int, bytes]]:
    """Split an Apple Continuity manufacturer-data payload into its
    constituent (message_type, message_body) TLVs. message_body excludes
    the type/length header bytes -- e.g. for a Nearby Info message this is
    the same as the old code's payload[2:], for Proximity Pairing the same
    as the old code's payload[2:], etc. (every existing byte offset in this
    file that indexed into "payload" starting at 2 maps 1:1 onto indexing
    into a message's body starting at 0.) Stops cleanly -- rather than
    raising -- at a zero-length TLV (treated as a chain terminator, same
    as blesploit's own parser) or at the first TLV whose declared length
    would overrun the remaining bytes (truncated/corrupt advert)."""
    messages: list[tuple[int, bytes]] = []
    offset = 0
    n = len(payload)
    while offset + 2 <= n:
        msg_type = payload[offset]
        length = payload[offset + 1]
        if length == 0:
            break
        start = offset + 2
        end = start + length
        if end > n:
            break
        messages.append((msg_type, payload[start:end]))
        offset = end
    return messages


def identify_apple_model(manufacturer_data: Optional[dict]) -> Optional[tuple[str, str]]:
    """Identify the specific AirPods/Beats model from Apple's Continuity
    Proximity Pairing message (type 0x07), when present anywhere in the
    advert's TLV chain (see _walk_apple_tlvs).

    Returns (model_name, device_type) or None if no recognized AirPods-
    family Proximity Pairing message is present.
    """
    if not manufacturer_data:
        return None
    payload = manufacturer_data.get(COMPANY_ID_APPLE)
    if not payload:
        return None
    for msg_type, body in _walk_apple_tlvs(payload):
        if msg_type != APPLE_PROXIMITY_PAIRING_TYPE_BYTE or len(body) < 3:
            continue
        if body[0] != APPLE_AIRPODS_PREFIX_BYTE:
            continue
        model_code = (body[1] << 8) | body[2]
        result = APPLE_AIRPODS_MODEL_MAP.get(model_code)
        if result:
            return result
    return None


# Apple Continuity "Nearby Info" message (type 0x10) broadcasts a LIVE
# activity snapshot on every advertisement -- unlike everything else in
# this file (which classifies a device's fixed type), this is transient
# state that changes moment to moment, so it's never folded into
# device_type. Byte layout and the status/action nibble split verified
# against two independent sources that agree exactly: furiousMAC/
# continuity's dissector docs (github.com/furiousMAC/continuity/blob/
# master/messages/nearby_info.md) and seemoo-lab/BTLEmap-Framework's
# NearbyDecoder.swift (statusFlags = byte >> 4, actionCode = byte & 0x0F).
APPLE_NEARBY_INFO_TYPE_BYTE = 0x10

APPLE_ACTION_CODE_LABELS: dict[int, str] = {
    0x00: "unknown",
    0x01: "activity reporting disabled",
    0x03: "idle",
    0x05: "audio playing (screen locked)",
    0x07: "active (screen on)",
    0x09: "screen on, video playing",
    0x0A: "watch worn & unlocked",
    0x0B: "recent interaction",
    0x0D: "driving",
    0x0E: "phone/FaceTime call",
}
# Action codes where the screen is confirmed on vs. confirmed off -- other
# codes (unknown/disabled/driving/call/watch) don't map cleanly to a
# screen state either way, left as None rather than guessed.
_APPLE_SCREEN_ON_CODES = {0x07, 0x09}
_APPLE_SCREEN_OFF_CODES = {0x03, 0x05}


def decode_apple_activity(manufacturer_data: Optional[dict]) -> Optional[dict]:
    """Decode Apple's Continuity "Nearby Info" message (type 0x10) into a
    live activity snapshot: whether the screen is on, idle/driving/call
    state, and a couple of lower-confidence flags. Returns None if this
    isn't an Apple Nearby Info advertisement.

    Caller should recompute this on every sighting rather than caching it
    like device_type -- it reflects the device's state at the moment of
    that specific advertisement, not a fixed property of the device.
    """
    if not manufacturer_data:
        return None
    payload = manufacturer_data.get(COMPANY_ID_APPLE)
    if not payload:
        return None

    for msg_type, body in _walk_apple_tlvs(payload):
        if msg_type != APPLE_NEARBY_INFO_TYPE_BYTE or len(body) < 2:
            continue

        flags_action = body[0]
        status_flags = flags_action >> 4
        action_code = flags_action & 0x0F

        # Data Flags byte (body[1], old code's payload[3]): 0x04 (wifi) and
        # 0x01 (AirPods connected) are confirmed by two independent sources
        # that agree exactly -- furiousMAC's docs and blesploit's own
        # device-library decoder (vendors/apple/apple_nearby_info/observer/
        # adv_decode.lua's decode_nearby_info(), which also independently
        # confirms the status_flags/action_code nibble split above byte-
        # for-byte). 0x20 (watch locked) and 0x80 (auto-unlock enabled) are
        # furiousMAC-only -- blesploit's decoder doesn't address those bits
        # either way, so they're not contradicted, just less independently
        # confirmed than the others -- exposed as best-effort.
        data_flags = body[1]

        return {
            "action_code": action_code,
            "activity": APPLE_ACTION_CODE_LABELS.get(action_code, f"unknown (0x{action_code:02x})"),
            "screen_on": action_code in _APPLE_SCREEN_ON_CODES if (
                action_code in _APPLE_SCREEN_ON_CODES or action_code in _APPLE_SCREEN_OFF_CODES
            ) else None,
            "primary_icloud_device": bool(status_flags & 0x01),
            "airdrop_receiving": bool(status_flags & 0x04),
            "wifi_on": bool(data_flags & 0x04),
            "airpods_connected": bool(data_flags & 0x01),
            "watch_locked": bool(data_flags & 0x20),
            "auto_unlock_enabled": bool(data_flags & 0x80),
        }

    return None

# Samsung's manufacturer-data format for its "VD" product line (TVs,
# AV/soundbar equipment, monitors, and some appliances like fridges) --
# byte layout verified against blesploit/device-library's
# vendors/samsung/observer/adv_decode.lua (decode_vd()):
#   payload[0] = 0x42 (fixed marker), payload[1] = family (0x04 = VD)
#   payload[2] low nibble = device class, payload[3] = power state
SAMSUNG_VD_MARKER_BYTE = 0x42
SAMSUNG_VD_FAMILY_BYTE = 0x04

SAMSUNG_VD_CLASS_MAP: dict[int, tuple[str, str]] = {
    # class label -> (label, BlueWatch TYPE_*)
    0x01: ("tv", TYPE_TV),
    0x03: ("av", TYPE_SPEAKER),        # AV receiver / soundbar
    0x05: ("refrigerator", TYPE_SMART_HOME),
    0x06: ("monitor", TYPE_TV),        # "TV/Display" fits a computer monitor too
}

SAMSUNG_VD_POWER_MAP: dict[int, str] = {
    0x01: "on",
    0x40: "standby",
    0x80: "off",
}


# Samsung devices are also matchable via this service_data UUID -- a
# second, independent signal alongside the VD-family manufacturer-data
# check above (source: blesploit device-library's samsung manifest.json).
# Unlike the manufacturer-data path, this alone doesn't reveal a specific
# device class (tv/fridge/etc.), just "this is a Samsung device" -- so
# it's a weaker fallback, checked only when the manufacturer-data path
# didn't resolve one.
SAMSUNG_SERVICE_DATA_UUID_PREFIX = "0000fd69"


def identify_samsung_type(manufacturer_data: Optional[dict], service_data: Optional[dict] = None) -> Optional[str]:
    """Resolve a device type from Samsung's VD-family manufacturer data,
    when the device class byte is present and recognized. Static/one-time
    signal (device category doesn't change), unlike decode_samsung_status()
    below (live power state)."""
    payload = (manufacturer_data or {}).get(COMPANY_ID_SAMSUNG)
    if payload and len(payload) >= 3 and payload[0] == SAMSUNG_VD_MARKER_BYTE and payload[1] == SAMSUNG_VD_FAMILY_BYTE:
        class_info = SAMSUNG_VD_CLASS_MAP.get(payload[2] & 0x0F)
        if class_info:
            return class_info[1]

    if service_data:
        for key in service_data:
            if key.lower().replace("-", "").startswith(SAMSUNG_SERVICE_DATA_UUID_PREFIX):
                return TYPE_PHONE

    return None


def decode_samsung_status(manufacturer_data: Optional[dict]) -> Optional[dict]:
    """Decode Samsung's VD-family manufacturer data into a live power-state
    snapshot (on/standby/off). Returns None if this isn't a recognized
    Samsung VD advertisement or the state byte isn't one of the three
    known power states (e.g. it's an 0x20 "extension frame" -- metadata
    continuation, not a state to report).

    Caller should recompute this on every sighting rather than caching it
    like device_type -- power state changes over time, it's not a fixed
    property of the device."""
    if not manufacturer_data:
        return None
    payload = manufacturer_data.get(COMPANY_ID_SAMSUNG)
    if not payload or len(payload) < 4 or payload[0] != SAMSUNG_VD_MARKER_BYTE or payload[1] != SAMSUNG_VD_FAMILY_BYTE:
        return None

    class_info = SAMSUNG_VD_CLASS_MAP.get(payload[2] & 0x0F)
    power = SAMSUNG_VD_POWER_MAP.get(payload[3])
    if power is None:
        return None

    return {
        "device_class": class_info[0] if class_info else "unknown",
        "power": power,
    }


# ASTM F3411 / OpenDroneID "Remote ID" -- a regulatory broadcast standard
# (FAA Remote ID rule and equivalents elsewhere) that drones are legally
# required to transmit, specifically DESIGNED to be publicly readable by
# anyone nearby for airspace safety/transparency -- unlike every other
# decoder in this file, there's no privacy question here at all, this
# data is meant to be listened to. Broadcast over BLE as Service Data
# under UUID 0xFFFA, an AD Application Code byte (0x0D = "Open Drone ID",
# the only code this decoder recognizes), a message counter byte, then a
# 25-byte ASTM message (byte 0 = [MessageType:4][ProtocolVersion:4]).
#
# Byte layout verified against two independent primary sources:
# opendroneid/opendroneid-core-c's opendroneid.h (Apache-2.0, the
# reference C implementation's packed wire structs -- ODID_BasicID_encoded/
# ODID_Location_encoded/ODID_SelfID_encoded/ODID_System_encoded/
# ODID_OperatorID_encoded) for the message-internal offsets, and
# opendroneid/receiver-android's BluetoothScanner.java (Apache-2.0) for
# the outer AD Application Code (0x0D) and service UUID. Cross-checked
# against OffGridPete/Fieldwatch's CatalogDecodes.kt (MIT), an Android app
# that flagged this as a passively-decodable signal worth surfacing --
# its own offsets agree with the two Apache-2.0 sources above once
# adjusted for its 2-byte (app-code + counter) header prefix.
# DJI's own manufacturer-data model ID -- a company ID (0x08AA, verified
# exact match against the Bluetooth SIG registry: "SZ DJI TECHNOLOGY
# CO.,LTD") plus a 16-bit little-endian model-ID field at payload offset
# 0. NOT drone-specific on its own: DJI uses the exact same company ID
# and field layout for its Osmo handheld/action-camera line, so a blind
# "company ID present -> TYPE_DRONE" would misclassify Osmo cameras.
# Routes by the decoded model ID instead: recognized aircraft IDs ->
# TYPE_DRONE, recognized Osmo IDs -> TYPE_CAMERA, an unrecognized ID ->
# no type guess (vendor is still filled in by the caller's DJI vendor-
# pattern/company-ID-fallback path regardless). Source: OffGridPete/
# Fieldwatch's CatalogDecodes.kt (MIT licensed) -- its DJI_MODELS table,
# fetched and reproduced directly, not guessed/approximated.
COMPANY_ID_DJI = 0x08AA
DJI_DRONE_MODEL_IDS = frozenset({112, 126})  # Mavic 3, Neo 2
DJI_CAMERA_MODEL_IDS = frozenset({6, 16, 18, 20, 21, 23, 24, 25, 32, 33, 34})  # Osmo Action/Pocket/360/Nano line
# DJI Power portable power stations share the DJI company ID -- not an
# aircraft (Fieldwatch Catalog 91, v1.1.19: model 4500 = Power 2000).
DJI_POWER_MODEL_IDS = frozenset({4500})


def _short_uuid(uuid: str) -> Optional[int]:
    """16-bit form of a Bluetooth-base UUID, or None for a custom 128-bit one."""
    u = str(uuid).lower()
    if len(u) == 4:
        try:
            return int(u, 16)
        except ValueError:
            return None
    if len(u) == 36 and u.startswith("0000") and u.endswith("-0000-1000-8000-00805f9b34fb"):
        try:
            return int(u[4:8], 16)
        except ValueError:
            return None
    return None


def surveillance_evidence(mac: Optional[str], name: Optional[str],
                          manufacturer_data: Optional[dict] = None,
                          service_uuids: Optional[list[str]] = None,
                          service_data: Optional[dict] = None) -> Optional[dict]:
    """Collect Flock/Axon/Raven radio clues and grade them.

    The grade says how specific and corroborated the clues are, not how
    likely it is to be a camera. Names can be spoofed, and an OUI names the
    radio's address block, not the product. OUIs are only trusted on
    non-randomized addresses. Returns {"vendor", "level", "evidence",
    "registered_oui"} or None. Scheme from dagnazty/awokxdag
    camera_signatures.h (v1.7.8, MIT).
    """
    clues = set()
    if mac and not is_macos_uuid(mac) and not is_randomized_mac(mac):
        mac_norm = mac.upper().replace("-", ":")
        if mac_norm.startswith(FLOCK_MAC_OUI):
            clues.add("flock_oui")
        elif mac_norm.startswith(AXON_MAC_OUI):
            clues.add("axon_oui")
    if name:
        n = name.strip()
        if _FLOCK_NAME_RE.match(n):
            clues.add("flock_name")
        elif _AXON_NAME_RE.match(n):
            clues.add("axon_name")
        elif _BODYWORN_NAME_RE.search(n):
            clues.add("bodyworn_name")
        elif _FLOCK_WEAK_NAME_RE.search(n):
            clues.add("flock_weak_name")
        elif _FLOCK_SERIAL_NAME_RE.match(n):
            clues.add("flock_serial_name")
    if manufacturer_data and COMPANY_ID_XUNTONG in manufacturer_data:
        clues.add("xuntong")
    if manufacturer_data and COMPANY_ID_AXON in manufacturer_data:
        clues.add("axon_cid")
    blobs = [v for v in list((manufacturer_data or {}).values()) + list((service_data or {}).values())
             if isinstance(v, (bytes, bytearray))]
    if any(tag in bytes(b) for b in blobs for tag in AXON_BWC_TAGS):
        clues.add("axon_bwc")
    raven = set()
    for u in list(service_uuids or []) + list((service_data or {}).keys()):
        if str(u).lower() == FLOCK_GATT_SERVICE_UUID:
            clues.add("flock_gatt")
            continue
        short = _short_uuid(u)
        if short is not None and RAVEN_SERVICE_RANGE[0] <= short <= RAVEN_SERVICE_RANGE[1]:
            raven.add(short)
        elif short in AXON_SERVICE_SHORT_UUIDS:
            clues.add("axon_uuid")
    if raven:
        clues.add("raven_uuids" if len(raven) >= 2 else "raven_uuid")
    # A bird codename or "flock" inside a longer name, with nothing else,
    # is too common to be worth showing.
    if not clues or clues == {"flock_weak_name"}:
        return None

    flock_name = "flock_name" in clues
    flock_named = clues & {"flock_name", "flock_weak_name", "flock_serial_name"}
    if (flock_named and clues & {"flock_oui", "xuntong", "raven_uuid", "raven_uuids", "flock_gatt"}) \
            or ("flock_gatt" in clues and "flock_oui" in clues) \
            or len(clues & {"axon_name", "axon_oui", "axon_cid", "axon_uuid"}) >= 2 \
            or "axon_bwc" in clues:
        level = SURVEILLANCE_HIGH
    elif flock_name or clues & {"axon_name", "axon_cid", "axon_uuid", "flock_gatt", "bodyworn_name"} \
            or "raven_uuids" in clues:
        level = SURVEILLANCE_MEDIUM
    else:
        level = SURVEILLANCE_LOW

    labels = {
        "flock_oui": "Flock OUI", "axon_oui": "Axon OUI",
        "flock_name": "Flock name", "flock_weak_name": "Flock-like name",
        "flock_serial_name": "10-digit serial name", "flock_gatt": "Flock GATT service",
        "axon_name": "Axon name", "xuntong": "mfg 0x09C8",
        "axon_cid": "Axon/TASER mfg 0x034D", "axon_uuid": "Axon service UUID",
        "raven_uuid": "Raven UUID", "raven_uuids": "2+ Raven UUIDs",
        "axon_bwc": "Axon body-cam tag (BWCDEVICE)", "bodyworn_name": "BodyWorn name",
    }
    if clues & {"axon_oui", "axon_name", "axon_cid", "axon_uuid", "axon_bwc"}:
        vendor = "Axon"
    elif "bodyworn_name" in clues:
        vendor = "BodyWorn (Utility)"
    elif clues & {"raven_uuid", "raven_uuids"} and not clues & {"flock_oui", "flock_name", "flock_weak_name"}:
        vendor = "Flock Raven?"
    elif clues == {"xuntong"}:
        vendor = "Xuntong / Flock?"
    elif clues == {"flock_serial_name"}:
        vendor = "Flock battery?"
    else:
        vendor = "Flock Safety"
    return {
        "vendor": vendor,
        "level": level,
        "evidence": [labels[c] for c in sorted(clues)],
        "registered_oui": bool(clues & {"flock_oui", "axon_oui"}),
    }


def classify_dji_manufacturer_data(payload: bytes) -> Optional[str]:
    """Route a DJI (company ID 0x08AA) manufacturer-data payload to
    TYPE_DRONE or TYPE_CAMERA by its model-ID field, or None for an
    unrecognized model (still a DJI device, just not one this table
    knows how to categorize -- see this section's module-level comment
    above for why a bare company-ID match isn't enough on its own)."""
    if len(payload) < 2:
        return None
    model_id = int.from_bytes(payload[0:2], "little")
    if model_id in DJI_DRONE_MODEL_IDS:
        return TYPE_DRONE
    if model_id in DJI_CAMERA_MODEL_IDS:
        return TYPE_CAMERA
    if model_id in DJI_POWER_MODEL_IDS:
        return TYPE_SMART_HOME
    return None


# Lowercase name prefixes for drones/controllers with no better signal:
# Ryze Tello and Tello Talent (RMTT), Potensic, Holy Stone, Hubsan,
# Yuneec, SwellPro, Bitcraze Crazyflie. Source: OffGridPete/Fieldwatch
# Catalog 90 (v1.1.18, MIT licensed). Tello/RMTT need the dash that the
# real "TELLO-XXXXXX" names carry, so words like "Tellows" don't match.
DRONE_NAME_PREFIXES = (
    "tello-", "rmtt-", "potensic", "holystone", "holy stone", "hubsan",
    "yuneec", "swellpro", "crazyflie",
)

DRONE_REMOTE_ID_SERVICE_DATA_UUID = "0000fffa-0000-1000-8000-00805f9b34fb"
DRONE_REMOTE_ID_AD_APP_CODE = 0x0D

_DRONE_MSG_TYPE_BASIC_ID = 0x0
_DRONE_MSG_TYPE_LOCATION = 0x1
_DRONE_MSG_TYPE_AUTH = 0x2
_DRONE_MSG_TYPE_SELF_ID = 0x3
_DRONE_AUTH_TYPE_LABELS = {
    0: "none", 1: "UAS ID signature", 2: "operator ID signature",
    3: "message set signature", 4: "network remote ID", 5: "specific method",
}
_DRONE_MSG_TYPE_SYSTEM = 0x4
_DRONE_MSG_TYPE_OPERATOR_ID = 0x5

_DRONE_UA_TYPE_LABELS = {
    0x0: "none",
    0x1: "aeroplane",
    0x2: "helicopter/multirotor",
    0x3: "gyroplane",
    0x4: "hybrid lift",
    0x6: "glider",
    0xA: "airship",
    0xF: "other",
}

# ANSI/CTA-2063-A serial numbers start with a 4-char manufacturer code
# plus a length char, so the prefix names the maker. Only meaningful when
# the Basic ID's ID type is 1 (serial number). Source: OffGridPete/
# Fieldwatch Catalog 92 (v1.1.20, MIT licensed).
_DRONE_ID_TYPE_SERIAL = 1
_DRONE_SERIAL_MAKERS = (
    ("1748C", "Autel EVO II / Lite, Dragonfish"),
    ("1748F", "Autel EVO Max"),
    ("1668B", "Skydio 2+ / X2E"),
    # HaleHound SD pack drone_rid.db (2026-11-11), the same 13 makers as on
    # the Scrying Glass SD card.
    ("1581F", "DJI Mavic / Air / Mini / M30 / Agras"),
    ("1587A", "AgEagle eBee X"),
    ("1588E", "Parrot ANAFI Ai / USA"),
    ("1644F", "Microdrones md4"),
    ("1701A", "Percepto AirMax"),
    ("1701D", "Percepto AirMax"),
    ("17444", "Wingtra WingtraOne"),
    ("17915", "Inspired Flight IF1200A"),
    ("18136", "Harris Aerial Carrier H6 / H8E"),
    ("1863F", "XAG P100"),
)

_DRONE_STATUS_LABELS = {
    0x0: "undeclared",
    0x1: "ground",
    0x2: "airborne",
    0x3: "emergency",
    0x4: "remote ID system failure",
}

# System message extras (ASTM F3411 / ASD-STAN prEN 4709-002): where the
# operator position comes from, and the EU category/class the drone
# declares. Source: OffGridPete/Fieldwatch Catalog 96 (v1.1.27, MIT
# licensed), checked against the opendroneid-core-c field layout.
_DRONE_OPERATOR_LOCATION_LABELS = {
    0x0: "takeoff point",
    0x1: "pilot (live GNSS)",
    0x2: "fixed point",
}
_DRONE_EU_CATEGORY_LABELS = {1: "Open", 2: "Specific", 3: "Certified"}


def _drone_remote_id_payload(service_data):
    """Raw Remote ID service_data bytes (the full payload after the
    0xFFFA UUID key, i.e. AD Application Code onward), or None if this
    device isn't broadcasting Remote ID at all, or the leading byte isn't
    the Open Drone ID application code this decoder understands."""
    if not service_data:
        return None
    for key, value in service_data.items():
        if key.lower().replace("-", "") == DRONE_REMOTE_ID_SERVICE_DATA_UUID.replace("-", ""):
            if value and value[0] == DRONE_REMOTE_ID_AD_APP_CODE:
                return value
    return None


def is_drone_remote_id(service_data) -> bool:
    """True if this advertisement carries an ASTM F3411/OpenDroneID
    Remote ID broadcast -- checked as its own, unambiguous device-type
    signal (see classify_device())."""
    return _drone_remote_id_payload(service_data) is not None


def decode_drone_remote_id(service_data):
    """Decode whatever ASTM F3411 message is present in this
    advertisement's Remote ID broadcast into a live-state snapshot --
    UAS ID/type from a Basic ID message, position/altitude/status from a
    Location message, self-description text, or operator position/ID
    from System/Operator ID messages. Only one message type is broadcast
    per advertisement in legacy (non-extended) BLE, so a device's full
    picture builds up across several sightings -- this returns only what
    THIS specific advertisement carries, not an accumulated history.

    Caller should recompute this on every sighting rather than caching it
    like device_type -- a drone's position changes continuously, it's not
    a fixed property of the device. Returns None if the payload isn't
    present or isn't long enough to contain a message body.
    """
    payload = _drone_remote_id_payload(service_data)
    if not payload or len(payload) < 3:
        return None

    # payload[0] = AD Application Code, payload[1] = message counter,
    # payload[2:] = the 25-byte ASTM message (byte 0 of the message here
    # is payload[2]: [MessageType:hi-nibble][ProtocolVersion:lo-nibble]).
    message = payload[2:]
    if not message:
        return None

    msg_type = (message[0] >> 4) & 0x0F
    result = {"message_type": msg_type}

    if msg_type == _DRONE_MSG_TYPE_BASIC_ID and len(message) >= 22:
        id_type = (message[1] >> 4) & 0x0F
        ua_type = message[1] & 0x0F
        uas_id = message[2:22].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
        result["uas_id"] = uas_id
        result["ua_type"] = _DRONE_UA_TYPE_LABELS.get(ua_type, f"unknown (0x{ua_type:x})")
        result["id_type"] = id_type
        if id_type == _DRONE_ID_TYPE_SERIAL:
            for prefix, maker in _DRONE_SERIAL_MAKERS:
                if uas_id.upper().startswith(prefix):
                    result["maker"] = maker
                    break

    elif msg_type == _DRONE_MSG_TYPE_LOCATION and len(message) >= 19:
        status = (message[1] >> 4) & 0x0F
        latitude = int.from_bytes(message[5:9], "little", signed=True) * 1e-7
        longitude = int.from_bytes(message[9:13], "little", signed=True) * 1e-7
        alt_geo_raw = int.from_bytes(message[15:17], "little", signed=False)
        height_raw = int.from_bytes(message[17:19], "little", signed=False)
        result["status"] = _DRONE_STATUS_LABELS.get(status, f"unknown (0x{status:x})")
        # A drone with no GPS fix yet broadcasts the ASTM "unknown" sentinel
        # (both lat and lon exactly 0) rather than omitting the message --
        # not a real position, so leave it out instead of reporting (0, 0).
        if not (latitude == 0.0 and longitude == 0.0):
            result["latitude"] = round(latitude, 7)
            result["longitude"] = round(longitude, 7)
        # 0xFFFF is the ASTM "unknown/not populated" sentinel for both
        # altitude fields -- excluded rather than decoded into a bogus
        # value via the scale/offset formula below.
        if alt_geo_raw != 0xFFFF:
            result["altitude_m"] = round(alt_geo_raw * 0.5 - 1000, 1)
        if height_raw != 0xFFFF:
            result["height_m"] = round(height_raw * 0.5 - 1000, 1)

    elif msg_type == _DRONE_MSG_TYPE_AUTH and len(message) >= 2:
        # Authentication: type (high nibble) and page (low nibble). Page 0
        # also carries the last page, the data length and a timestamp in
        # seconds since 2019-01-01 UTC. The signature bytes are not kept
        # and not checked (source: ASTM F3411; Fieldwatch v1.1.44).
        auth_type = message[1] >> 4
        result["auth_type"] = _DRONE_AUTH_TYPE_LABELS.get(
            auth_type, f"reserved ({auth_type})" if auth_type < 10 else f"private ({auth_type})")
        result["auth_page"] = message[1] & 0x0F
        if result["auth_page"] == 0 and len(message) >= 8:
            result["auth_last_page"] = message[2]
            result["auth_length"] = message[3]
            stamp = int.from_bytes(message[4:8], "little")
            if stamp:
                from datetime import datetime, timezone
                result["auth_time"] = datetime.fromtimestamp(
                    stamp + 1546300800, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    elif msg_type == _DRONE_MSG_TYPE_SELF_ID and len(message) >= 25:
        result["self_id"] = message[2:25].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()

    elif msg_type == _DRONE_MSG_TYPE_SYSTEM and len(message) >= 10:
        # OperatorLatitude/Longitude sit at message bytes 2-9 (right after
        # the header byte and the OperatorLocationType/Classification byte)
        # -- NOT the same offset as the Location message's own lat/lon
        # above, which has three single-byte fields (Direction/Speed*) in
        # between its header and position fields that System doesn't have.
        op_lat = int.from_bytes(message[2:6], "little", signed=True) * 1e-7
        op_lon = int.from_bytes(message[6:10], "little", signed=True) * 1e-7
        if not (op_lat == 0.0 and op_lon == 0.0):
            result["operator_latitude"] = round(op_lat, 7)
            result["operator_longitude"] = round(op_lon, 7)
            location_type = message[1] & 0x03
            result["operator_location"] = _DRONE_OPERATOR_LOCATION_LABELS.get(
                location_type, f"unknown (0x{location_type:x})")
        # Classification type 1 is EU; byte 17 is then category (high
        # nibble) and class (low nibble, 1 = class C0 ... 7 = C6).
        if (message[1] >> 2) & 0x07 == 1 and len(message) >= 18:
            category = _DRONE_EU_CATEGORY_LABELS.get(message[17] >> 4)
            eu_class = message[17] & 0x0F
            if category:
                result["eu_category"] = category
            if 1 <= eu_class <= 7:
                result["eu_class"] = f"C{eu_class - 1}"
        if len(message) >= 20:
            op_alt_raw = int.from_bytes(message[18:20], "little", signed=False)
            if op_alt_raw not in (0, 0xFFFF):
                result["operator_altitude_m"] = round(op_alt_raw * 0.5 - 1000, 1)

    elif msg_type == _DRONE_MSG_TYPE_OPERATOR_ID and len(message) >= 22:
        result["operator_id"] = message[2:22].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()

    else:
        # A recognized message-type nibble with too short a payload to
        # safely index, or a type this decoder doesn't have fields for
        # yet (Auth) -- still worth reporting that Remote ID was seen at
        # all, just with nothing further decoded this sighting.
        pass

    return result


# DULT (Detecting Unwanted Location Trackers) -- the IETF-standardized,
# cross-vendor BLE advertisement any conformant tracker (Chipolo, Pebblebee,
# and others building against the same spec, alongside Apple/Google/Samsung's
# own networks) broadcasts while in "separated" (away-from-owner) mode.
# Source: draft-ietf-dult-accessory-protocol-00 (IETF DULT working group,
# 2024-11-03), Table 1 ("Location-Enabled Payload Format") and Table 3
# ("Near-Owner Bit"), fetched and verified directly against the spec text
# before implementing -- flagged via Fieldwatch's own Catalog 84 (v1.1.15,
# 28 Sep 2026, MIT licensed: "DULT tracker on BLE service data FCB2 ...
# Decode Network ID and near-owner vs separated. No Extra attention.
# Chipolo / Pebblebee names may dual-label. A bare FCB2 UUID list does not
# match" -- i.e. the service UUID must carry actual service-data bytes, not
# just appear in the advertised service_uuids list with no payload).
DULT_SERVICE_DATA_UUID_PREFIX = "0000fcb2"


def _dult_payload(service_data: Optional[dict]) -> Optional[bytes]:
    if not service_data:
        return None
    for key, value in service_data.items():
        if key.lower().replace("-", "").startswith(DULT_SERVICE_DATA_UUID_PREFIX):
            return value
    return None


def is_dult_tracker(service_data) -> bool:
    """True if this advertisement carries a DULT location-enabled payload
    with real data -- per the spec, the Network ID (byte 0) and near-owner
    status (byte 1) are both REQUIRED fields, so anything shorter than 2
    bytes isn't a real DULT advertisement (matches Fieldwatch's own "a bare
    FCB2 UUID list does not match" note)."""
    payload = _dult_payload(service_data)
    return payload is not None and len(payload) >= 2


def decode_dult_state(service_data) -> Optional[dict]:
    """Decode a DULT advertisement's live state -- overwritten every
    sighting, same treatment as apple_activity/samsung_status/drone_state,
    since near-owner vs. separated is transient (the accessory's own
    assessment of whether it's with its owner right now), not a fixed
    device property.

    network_id identifies which finding network the accessory belongs to
    (Apple Find My, Google's network, Samsung SmartThings Find, Tile,
    Chipolo, etc.) via a 1-byte registered value -- the IETF draft itself
    doesn't publish the id->name table ("Section Finding Network Registry
    has been removed" per the spec text), so this is surfaced as a raw
    number rather than guessed at.
    """
    payload = _dult_payload(service_data)
    if not payload or len(payload) < 2:
        return None
    return {
        "network_id": payload[0],
        "near_owner": bool(payload[1] & 0x01),
    }


# A few more Apple Continuity message types (see nccgroup/Sniffle's
# advdata/msd_apple.py for the full reference table) that map cleanly
# to a device type without ambiguity. AirPlay Target/Source (0x09/0x0A)
# deliberately excluded -- those cover HomePod, Apple TV, and Macs
# alike, too broad to classify safely.
APPLE_AIRPRINT_TYPE_BYTE = 0x03
APPLE_HOMEKIT_TYPE_BYTE = 0x06
APPLE_IBEACON_TYPE_BYTE = 0x02
APPLE_HEY_SIRI_TYPE_BYTE = 0x08
APPLE_HEY_SIRI_HOMEPOD = b"\x00\x07"
APPLE_IBEACON_MIN_LEN = 23  # type + length byte + 21-byte UUID/major/minor/power payload

# Microsoft's Swift Pair / "Nearby Share" beacon (Connected Devices
# Platform) encodes an explicit device-type byte on purpose, for the
# pairing-popup UI -- far more reliable than guessing from vendor/name.
# See https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-cdp/
# and nccgroup/Sniffle's advdata/msd_microsoft.py.
MS_SWIFT_PAIR_SCENARIO_TYPE = 1
MS_SWIFT_PAIR_DEVICE_TYPES = {
    1: TYPE_GAMING,     # Xbox One
    6: TYPE_PHONE,      # Apple iPhone
    7: TYPE_TABLET,     # Apple iPad
    8: TYPE_PHONE,      # Android device
    9: TYPE_COMPUTER,   # Windows 10 Desktop
    11: TYPE_PHONE,     # Windows 10 Phone
    12: TYPE_COMPUTER,  # Linux device
    13: TYPE_SMART_HOME,  # Windows IoT
    14: TYPE_TV,        # Surface Hub
    15: TYPE_LAPTOP,    # Windows laptop
    16: TYPE_TABLET,    # Windows tablet
}


def classify_by_manufacturer_data(manufacturer_data: Optional[dict]) -> Optional[str]:
    """
    Classify a device from its raw BLE manufacturer-specific data
    (company ID -> payload bytes). This is the most specific signal
    available, since it comes straight from the chipset/firmware rather
    than a spoofable advertised name -- checked before UUIDs/name/vendor.
    Returns device type or None if no match.
    """
    if not manufacturer_data:
        return None

    # Flipper Devices' company ID: the BUSY Bar desk sign, not a Zero (see
    # FLIPPER_ZERO_SHORT_UUIDS). A Zero is caught by its UUIDs earlier.
    if COMPANY_ID_FLIPPER in manufacturer_data:
        return TYPE_SMART_HOME

    # Aftermarket valve-cap tyre sensors: company slot 0x0100 followed by the
    # sensor's own address 80-83:EA:CA (Fieldwatch "Aftermarket TPMS"; the
    # readings are decoded in sensordecode.decode_tpms).
    tpms = manufacturer_data.get(0x0100)
    if tpms and len(tpms) >= 3 and tpms[0] in (0x80, 0x81, 0x82, 0x83) and bytes(tpms[1:3]) == b"\xea\xca":
        return TYPE_VEHICLE

    if (COMPANY_ID_META_PLATFORMS in manufacturer_data
            or COMPANY_ID_EVEN_REALITIES in manufacturer_data or COMPANY_ID_VUZIX in manufacturer_data
            or COMPANY_ID_LUXOTTICA in manufacturer_data or COMPANY_ID_SNAP in manufacturer_data):
        return TYPE_GLASSES
    # Meta Platforms Technologies (0x058E) is what Quest headsets send
    # (SquachWatch-CYD v1.50), unless the payload carries Ray-Ban Meta's
    # "META_RB_GLASS" tag (Spectacle / ESP-GlassHole, from banrays captures).
    if COMPANY_ID_META_PLATFORMS_TECH in manufacturer_data:
        payload = manufacturer_data.get(COMPANY_ID_META_PLATFORMS_TECH) or b""
        if isinstance(payload, (bytes, bytearray)) and b"META_RB_GLASS" in payload:
            return TYPE_GLASSES
        return TYPE_GAMING

    # Smart-lock makers (source: OffGridPete/Fieldwatch -- see
    # SMART_LOCK_COMPANY_IDS' comment above).
    if SMART_LOCK_COMPANY_IDS.intersection(manufacturer_data.keys()):
        return TYPE_LOCK

    # DJI: model-aware routing (drone vs. Osmo camera) -- see
    # classify_dji_manufacturer_data()'s comment above for why a bare
    # company-ID match isn't used directly.
    dji_payload = manufacturer_data.get(COMPANY_ID_DJI)
    if dji_payload:
        dji_type = classify_dji_manufacturer_data(dji_payload)
        if dji_type:
            return dji_type

    ms_payload = manufacturer_data.get(COMPANY_ID_MICROSOFT)
    if ms_payload and len(ms_payload) >= 2 and ms_payload[0] == MS_SWIFT_PAIR_SCENARIO_TYPE:
        device_type_nibble = ms_payload[1] & 0x1F
        ms_type = MS_SWIFT_PAIR_DEVICE_TYPES.get(device_type_nibble)
        if ms_type:
            return ms_type

    # Apple's manufacturer-data payload is a TLV chain (see
    # _walk_apple_tlvs) -- walk every message rather than only the first,
    # so a device broadcasting e.g. a Proximity Pairing message followed
    # by an unrelated one still gets classified from whichever message in
    # the chain actually matches. First classifiable message wins.
    apple_payload = manufacturer_data.get(COMPANY_ID_APPLE)
    if apple_payload:
        for apple_type, body in _walk_apple_tlvs(apple_payload):
            if apple_type == APPLE_FINDMY_TYPE_BYTE:
                return TYPE_TRACKER
            if (apple_type == APPLE_PROXIMITY_PAIRING_TYPE_BYTE and len(body) >= 1
                    and body[0] == APPLE_NEW_AIRTAG_PRODUCT_BYTE):
                return TYPE_TRACKER
            if apple_type == APPLE_AIRPRINT_TYPE_BYTE:
                return TYPE_PRINTER
            if apple_type == APPLE_HOMEKIT_TYPE_BYTE:
                return TYPE_SMART_HOME
            # "Hey Siri" (0x08, 7 bytes): bytes 4-5 are the device class,
            # 0x0007 = HomePod. Only sent when someone nearby says "Hey Siri".
            # Source: furiousMAC/continuity hey_siri.md (via SquachWatch-CYD).
            if (apple_type == APPLE_HEY_SIRI_TYPE_BYTE and len(body) == 7
                    and body[4:6] == APPLE_HEY_SIRI_HOMEPOD):
                return TYPE_SPEAKER
            if apple_type == APPLE_IBEACON_TYPE_BYTE and len(body) >= APPLE_IBEACON_MIN_LEN - 2:
                # Tesla's phone-key/key-fob broadcasts in standard iBeacon
                # format but with a fixed proximity UUID -- check that
                # before falling back to a generic beacon classification.
                ibeacon_uuid_hex = body[0:16].hex()
                if ibeacon_uuid_hex == _TESLA_IBEACON_UUID_HEX:
                    return TYPE_VEHICLE
                if ibeacon_uuid_hex == _ARUBA_IBEACON_UUID_HEX:
                    return TYPE_NETWORK
                return TYPE_BEACON

    # HPE Aruba access points also identify via a distinct company ID
    # with an "08"-prefixed payload (source: blesploit device-library).
    aruba_payload = manufacturer_data.get(COMPANY_ID_ARUBA)
    if aruba_payload and aruba_payload[:1] == b"\x08":
        return TYPE_NETWORK

    # Vehicle OEM phone-as-key/infotainment (source: OffGridPete/Fieldwatch --
    # see VEHICLE_OEM_COMPANY_IDS' comment above).
    if VEHICLE_OEM_COMPANY_IDS.intersection(manufacturer_data.keys()):
        return TYPE_VEHICLE

    # BLE TPMS tire sensors (source: OffGridPete/Fieldwatch -- see
    # VEHICLE_TPMS_COMPANY_IDS' comment above).
    if VEHICLE_TPMS_COMPANY_IDS.intersection(manufacturer_data.keys()):
        return TYPE_VEHICLE

    # Commercial fleet telematics (source: OffGridPete/Fieldwatch -- see
    # COMPANY_ID_SAMSARA's comment above).
    if COMPANY_ID_SAMSARA in manufacturer_data:
        return TYPE_VEHICLE

    # Smart-home hubs/appliances (source: OffGridPete/Fieldwatch -- see
    # SMART_HOME_COMPANY_IDS' comment above).
    if SMART_HOME_COMPANY_IDS.intersection(manufacturer_data.keys()):
        return TYPE_SMART_HOME

    return None


# Message types this file already decodes into something useful (a device
# type, a model name, or a live activity snapshot), plus a few more that
# are recognized-but-intentionally-not-decoded-further -- AirPlay Target/
# Source (0x09/0x0A, see the comment above APPLE_AIRPRINT_TYPE_BYTE),
# Handoff (0x0C, confirmed via a real capture -- see _walk_apple_tlvs'
# comment -- but its payload isn't independently useful here), and
# Nearby Action (0x0F, and the same legacy 0x0A slot blesploit's own
# dispatcher notes it can alias to -- no documented byte layout found to
# decode further). All of these are deliberate non-decisions, not
# genuinely unknown, so surfacing them as "Apple device (type 0x0c)"
# would just be noise -- confirmed against blesploit's own device-library
# dispatcher (vendors/apple/apple_dispatcher/observer/adv_decode.lua's
# SUBSCRIPT_TYPES set), which draws this same recognized/unknown line at
# exactly {0x02, 0x07, 0x0A, 0x0C, 0x0F, 0x10, 0x12}.
_APPLE_KNOWN_MESSAGE_TYPES = {
    APPLE_FINDMY_TYPE_BYTE,
    APPLE_PROXIMITY_PAIRING_TYPE_BYTE,
    APPLE_AIRPRINT_TYPE_BYTE,
    APPLE_HOMEKIT_TYPE_BYTE,
    APPLE_IBEACON_TYPE_BYTE,
    APPLE_NEARBY_INFO_TYPE_BYTE,
    APPLE_HEY_SIRI_TYPE_BYTE,
    0x09,  # AirPlay Target
    0x0A,  # AirPlay Source / legacy Nearby Action alias
    0x0C,  # Handoff
    0x0F,  # Nearby Action
}


def identify_ibeacon_label(manufacturer_data: Optional[dict]) -> Optional[str]:
    """Name for an iBeacon whose fixed proximity UUID is known to belong
    to a specific product (currently only Atrius cart tags). Used as a
    friendly_name fallback; the device type stays TYPE_BEACON."""
    if not manufacturer_data:
        return None
    payload = manufacturer_data.get(COMPANY_ID_APPLE)
    if not payload:
        return None
    for apple_type, body in _walk_apple_tlvs(payload):
        if apple_type == APPLE_IBEACON_TYPE_BYTE and len(body) >= 16:
            if body[0:16].hex() == _ATRIUS_IBEACON_UUID_HEX:
                return "Atrius cart tag"
    return None


def identify_apple_unknown_label(manufacturer_data: Optional[dict]) -> Optional[str]:
    """Fallback identifier for an Apple Continuity advert where NO message
    in the TLV chain decodes into anything useful -- e.g. "Apple device
    (type 0x16)" -- so the operator sees that *something* Apple-specific
    was seen rather than nothing at all (mirrors how blesploit's app
    surfaces unrecognized TLV type bytes instead of silently dropping
    them). Returns None as soon as ANY message in the chain is one this
    file already decodes elsewhere (a model, an activity snapshot, a
    device-type match, etc.) -- e.g. a real Apple Watch capture carries a
    Handoff (0x0c, not specifically decoded) message ahead of its Nearby
    Info (0x10) one in the same advert; that device's Nearby Info activity
    is genuinely useful, so it must NOT also get relabeled "Apple device
    (type 0x0c)" just because Handoff happens to come first -- confirmed
    against a real capture where blesploit itself surfaces "Nearby Info" /
    the decoded activity for this exact advert, not an "unknown" label."""
    if not manufacturer_data:
        return None
    payload = manufacturer_data.get(COMPANY_ID_APPLE)
    if not payload:
        return None
    messages = _walk_apple_tlvs(payload)
    if not messages or any(msg_type in _APPLE_KNOWN_MESSAGE_TYPES for msg_type, _ in messages):
        return None
    # The raw TLV type byte used to be included here (e.g. "Apple device
    # (type 0x16)") -- dropped from the label itself at the operator's
    # request for a cleaner Identifier field, since it can't be resolved
    # to a specific product without an active/authenticated query anyway
    # (see fastpair.py-adjacent research notes) and the field is freely
    # editable by hand once a device is identified some other way.
    return "Apple device"


# Broad "this company made it, subtype unknown" company IDs -- much
# weaker than the specific fingerprints above (a single ID covers a
# vendor's whole product line, e.g. Samsung phones/TVs/SmartTags all
# share 0x0075), so this is checked as a fallback after UUID/name/
# appearance classification rather than up front with the others.
# Source: blesploit device-library vendor manifests (each just assigns
# an icon there, with no specific device-type claim of their own).
# Product names by pattern. Sources: OffGridPete/Fieldwatch catalog 112
# (MIT) and blesploit/device-library (MIT, ELM327 OBD-II, Mijia sensors,
# 70mai). Case-sensitive, as the products send them.
_CATALOG_NAME_RULES = [
    # BLE thermometers that name themselves this way (sensordecode.py)
    (re.compile(r'^(sps|tps|TP3[5-9]\d.*|GVH5\d{3}.*|Govee_H5\d{3}.*|Aranet4.*|ATC_[0-9A-F]{6}|Ruuvi [0-9A-F]{4})$'), TYPE_SMART_HOME),
    # Feniex C-4200 lightbar controller in emergency vehicles (Feniex manual
    # on manualslib, via the Scrying Glass SD card)
    (re.compile(r'^Feniex 4200$'), TYPE_VEHICLE),
    (re.compile(r'^(70mai|BlackVue)'), TYPE_VEHICLE),               # dashcams, 70mai tyre monitor
    (re.compile(r'^(OBDII|OBD BLE|OBD2)$'), TYPE_VEHICLE),           # ELM327 OBD-II dongles
    (re.compile(r'^(Galaxy Buds|Buds FE|soundcore)'), TYPE_HEADPHONES),
    (re.compile(r'^Galaxy Watch'), TYPE_WATCH),
    (re.compile(r'^(WHOOP|Hume)'), TYPE_WEARABLE),
    (re.compile(r'^\[AV\]'), TYPE_SPEAKER),                          # Samsung soundbar setup name
    (re.compile(r'^\[TV\]|QLED|The Frame|Crystal UHD|CU[78]000'), TYPE_TV),  # Samsung TV setup name
    (re.compile(r'^ET-.* Series$'), TYPE_PRINTER),                   # Epson EcoTank
    (re.compile(r'^(U6-|UXG)'), TYPE_NETWORK),                        # UniFi access points/gateways
    (re.compile(r'^(MJ_HT_V1|LYWSD03MMC|LYWSD02|MHO-C401)$'), TYPE_SMART_HOME),  # Xiaomi Mijia thermometers
    (re.compile(r'^(LAP-|Core300|MELK-|NEEWER|Platco|SleepTracker)'), TYPE_SMART_HOME),
    # Fieldwatch catalog 114 (Nov 2026)
    (re.compile(r'^(Cardo$|FREECOM|TOZO)'), TYPE_HEADPHONES),       # Cardo motorcycle intercoms, TOZO earbuds
    (re.compile(r'^(ELK-BLEDO|GLI1050|GR-AC_|LG S77S|\[LG_(MicrowaveOven|Oven|Refrigerator|Wall-Mount A/C|Washer|Window A/C)\])'),
     TYPE_SMART_HOME),                                                # LED strip, open sign, Gree A/C, LG appliances
    (re.compile(r'^LG_Speaker'), TYPE_SPEAKER),
    (re.compile(r'^(GM_PEPS|Mazda.*_SPL$|ClearSky Smart Fleet$|ROVE(?![A-Za-z]))'), TYPE_VEHICLE),  # phone-as-key, JLG fleet, Rove dashcam
    (re.compile(r'^(Mentra_Live|XyBLE_|Even G2_)'), TYPE_GLASSES),    # Mentra Live (camera), Even Realities G2
    # Smart glasses by name (Spectacle, ESP-GlassHole, Nov 2026)
    (re.compile(r'^(Solos|AirGo|XREAL|Nreal|INMO|Rokid|Echo Frames|Monocle)', re.IGNORECASE), TYPE_GLASSES),
    (re.compile(r'^RNode [0-9A-Fa-f]{4}$'), TYPE_MESH),               # Reticulum LoRa modem
    # Thermal / night-vision optics and laser rangefinder binoculars
    (re.compile(r'^(Burris_BTH|Nighthunter[ -]|STEINER Thermal Handheld|Steiner LRF|LRF X|LRF1535)'), TYPE_CAMERA),
    # Fieldwatch catalogs 115-118 (Nov 2026)
    (re.compile(r'^(WirelessONE-|DL-.{10}$|DEI-|LCIRemote|ArrowQ|Kia |AABL|SmartSolar |SmartShunt |Cerbo GX )'),
     TYPE_VEHICLE),       # Air Lift, Danlaw, Directed remote start, Lippert, Procon, Kia, Motive, Victron
    (re.compile(r'^(BlueParrott|No Connect TB )'), TYPE_HEADPHONES),  # BlueParrott, Turtle Beach
    (re.compile(r'^(OontZ|ST-NIMBUS)|AMBEO Soundbar'), TYPE_SPEAKER),
    (re.compile(r'^(DREO|ALPHA HWR|LEDnetWF|LHB-|PrepWizard|Pura-|PCar-|Rinnai |TM5040 )'),
     TYPE_SMART_HOME),    # Dreo, Grundfos pump, Magic Home LED, SteamVR base, label printer, Pura, Rinnai, Otodata
    (re.compile(r'^(Kuna|VIVINT-HUB-|DBC350_|HALIBUT2-)'), TYPE_CAMERA),  # Kuna light camera, Vivint
    (re.compile(r'^iTAG$'), TYPE_TRACKER),                           # generic key finder, exact name
    (re.compile(r'^ResMed '), TYPE_HEALTH),                          # sleep machine
    (re.compile(r'^(PORKCHOP$|M5PORKCHOP)'), TYPE_ATTACK),           # M5Porkchop Wi-Fi attack tool
    # Fieldwatch catalogs 119-170 (Dec 2026)
    (re.compile(r'^(OBD_ANCEL|Pedal Monster|iDash |BlueDriv|Botslab-|LMU_|CATBTNT-|CFMOTO-|Dual iPlug|SmartBT iPlug|'
                r'DV3300-|HomeLink Mirror$|GP-RVC-|HP Tuners MPVI|DRV-A|MQFOB$|MXT-144|Miofive_|PT30_|PowerStep-|'
                r'NBScooter|SmartBox-|SRAM |FIXD$|RT270$|CarBack$|TYPE_S_LED_|VEEPEAK$|IOS-Vlink$|WQ-8[78]X|YSCCU_)'),
     TYPE_VEHICLE),       # OBD readers, tuners, telematics, scooters, dashcams, garage-door mirror, car fob
    (re.compile(r'^(Fulife|SOLIX |Anker SOLIX|Bond Config |EasyStart_|EF-R3|Fellow Aiden |HLK-LD2410|InspectorBLE-|'
                r'JCI-SE-|M3iS|M3i#|Kodak Instant-|LF1.{15}$|Mini-Atmosphere$|MOCREO$|NARWAL-|PBL3-|PBM2?-|PBT-|PBG-|'
                r'POWERDRIVER-|PowerDrive Plus$|ATTICFAN_|Shelly|SBDW-|SBBT-|SBHT-|SBMO-|Smart bed |SP110E$|SP548E|'
                r'TP35|TRANE_BLE_DEVICE$|Triones[-:]|Hue (color lamp|white)|Oral-B Toothbrush$|MyCO2$|SHT4. Gadget$|'
                r'CC-RT-(M-)?BLE|Cync-...$|CQ60$|CoolLEDU?X$|SpeedCheck-|Chef iQ)'),
     TYPE_SMART_HOME),    # power stations, lights, fans, grills, fitness gear, sensors, eQ-3 radiator thermostats, signs
    (re.compile(r'^(al hydra|Aura S4T Pro|CMF Buds|EarFun |HAVIT |Heavys |ISOtunes |Jabra Evolve2|onn\. TWS|'
                r'Raycon |SOUNDPEATS )'), TYPE_HEADPHONES),
    (re.compile(r'^(Total PA |Power Glow 300|LG_Speaker_SC9S|STANMORE I|ACTON I|Dynamo 1100X|RR270 APP|SBA36G APP|'
                r'PMX-1$|LE_Tribit |TARAMPS PRO|VM-207-BLE|YamahaAV)'), TYPE_SPEAKER),
    (re.compile(r'^(EOSR50V_|EOSM50$|SX740$|G7Xm3_|FLY12_|Furbo3-)'), TYPE_CAMERA),   # Canon cameras, Cycliq, Furbo
    (re.compile(r'^(Ceretone |EKG-..-..-..$|[RL]-Phonak hearing aid$|SONNET 3$|COM-DEX |eufy T91)'), TYPE_HEALTH),
    (re.compile(r'^(COROS |Movesense |PKT01_)'), TYPE_WEARABLE),
    (re.compile(r'^(T8502_)'), TYPE_LOCK),                            # eufy smart lock
    (re.compile(r'^(Fi-FC)'), TYPE_TRACKER),                          # Fi dog collar
    (re.compile(r'^(Guardian ?#|Uber Beacon$)'), TYPE_BEACON),
    (re.compile(r'^(RJ-4230B_|TSP100)'), TYPE_PRINTER),               # Brother label, Star receipt printer
    (re.compile(r'^Apple Pencil$'), TYPE_TABLET),
]

VENDOR_COMPANY_ID_MAP = {
    0x05D6: TYPE_HEADPHONES,  # Zhuhai Jieli: the chip in most cheap earbuds (Fieldwatch: JLab)
    0x0058: TYPE_TV,          # Vizio
    0x0909: TYPE_VEHICLE,     # 70mai dashcams and tyre monitors (blesploit)
    # Fieldwatch catalog 114, checked against the SIG company list
    0x0346: TYPE_SMART_HOME,  # Acuity Brands Lighting
    0x0600: TYPE_SMART_HOME,  # iRobot
    0x0753: TYPE_VEHICLE,     # JLG Industries (ClearSky lift telematics)
    0x087F: TYPE_VEHICLE,     # Phillips Connect (trailer telematics)
    # Fieldwatch catalogs 115-118, checked against the SIG company list
    0x01A5: TYPE_SMART_HOME,  # Icon Health and Fitness (NordicTrack, ProForm, iFIT)
    0x03B1: TYPE_SMART_HOME,  # Otodata tank monitors
    0x0BD3: TYPE_VEHICLE,     # Procon Analytics (Arrow-Q vehicle tracker)
    0x0BD8: TYPE_SMART_HOME,  # Pura scent diffusers
    0x038D: TYPE_HEALTH,      # ResMed
    0x0494: TYPE_HEADPHONES,  # Sennheiser
    0x00D9: TYPE_HEADPHONES,  # Voyetra Turtle Beach
    0x086F: TYPE_VEHICLE,     # Trackunit equipment tracker
    0x02E1: TYPE_VEHICLE,     # Victron Energy (van and boat power)
    0x0DE8: TYPE_CAMERA,      # Vivint
    # Fieldwatch catalogs 119-170, checked against the SIG company list
    0x0A30: TYPE_VEHICLE,     # Air-Weigh (truck scales)
    0x0334: TYPE_SMART_HOME,  # Airthings (radon and air quality)
    0x05CD: TYPE_SMART_HOME,  # RJ Brands (Chef iQ thermometer)
    0x0BB0: TYPE_SMART_HOME,  # Ecolab (dispensers)
    0x0757: TYPE_BEACON,      # ELA Innovation (asset tags)
    0x0157: TYPE_WATCH,       # Anhui Huami (Amazfit, Zepp)
    0x0819: TYPE_SMART_HOME,  # Hunter Douglas blinds
    0x0AB1: TYPE_LOCK,        # InVue retail security locks
    0x0102: TYPE_WEARABLE,    # Keiser fitness bikes
    0x094F: TYPE_BEACON,      # MikroTik BLE tags
    0x080B: TYPE_SMART_HOME,  # Nanoleaf
    0x0360: TYPE_HEALTH,      # Insulet (Omnipod insulin pump)
    0x00C5: TYPE_SMART_HOME,  # Onset data loggers
    0x0154: TYPE_WATCH,       # Pebble
    0x0EEA: TYPE_WATCH,       # Core Devices (new Pebble)
    0x09B8: TYPE_WEARABLE,    # PlayerData sports trackers
    0x055A: TYPE_LOCK,        # CANDY HOUSE (Sesame)
    0x06B1: TYPE_CAMERA,      # SimpliSafe
    0x07CD: TYPE_SMART_HOME,  # Smart Wave
    0x0933: TYPE_VEHICLE,     # SRAM bike parts
    0x01B0: TYPE_PRINTER,     # Star Micronics
    0x00BA: TYPE_HEALTH,      # Starkey hearing aids
    0x089A: TYPE_BEACON,      # Teltonika EYE sensors and beacons
    0x01E0: TYPE_HEALTH,      # WS Audiology (Widex, Signia hearing aids)
    0x094A: TYPE_WEARABLE,    # Zwift controllers
    # BLE sensors with their own advertisement formats (sensordecode.py),
    # checked against the SIG company list
    0x0499: TYPE_SMART_HOME,  # Ruuvi Innovations (RuuviTag)
    0x0702: TYPE_SMART_HOME,  # SAF Tehnika (Aranet air quality)
    0x0969: TYPE_SMART_HOME,  # Woan Technology (SwitchBot)
    0xEC88: TYPE_SMART_HOME,  # Govee thermometers' own marker (not a SIG id)
    COMPANY_ID_GARMIN: TYPE_WATCH,
    COMPANY_ID_XIAOMI: TYPE_PHONE,
    COMPANY_ID_SONOS: TYPE_SPEAKER,
    COMPANY_ID_SAMSUNG: TYPE_PHONE,
    COMPANY_ID_SONY: TYPE_HEADPHONES,
    COMPANY_ID_ONEPLUS: TYPE_PHONE,
    COMPANY_ID_LG: TYPE_PHONE,
}


def classify_by_vendor_company_id(manufacturer_data: Optional[dict]) -> Optional[str]:
    """Weak fallback: a bare company-ID match with no specific subtype
    guarantee. Returns device type or None."""
    if not manufacturer_data:
        return None
    for company_id, device_type in VENDOR_COMPANY_ID_MAP.items():
        if company_id in manufacturer_data:
            return device_type
    return None

# Vendor patterns for classification
# Format: (pattern_to_match_in_vendor, device_type)
# Patterns are matched case-insensitively
# Bump this when the classification rules change: on the next start every
# stored automatic type is recomputed in the background (manual types are kept).
CLASSIFIER_VERSION = 17

VENDOR_PATTERNS = [
    # Surveillance and security cameras, matched by the registered vendor name.
    # Kept first and specific (full company names) so they win over the broad
    # patterns below and never match by accident ("ring" alone would hit
    # "Hearing"). Vendor list: SquachWatch-CYD's camera/ALPR groups, checked
    # against the IEEE registrant names; see CREDITS.md.
    ("verkada", TYPE_CAMERA),
    ("axis communications", TYPE_CAMERA),
    ("hikvision", TYPE_CAMERA),
    ("reolink", TYPE_CAMERA),
    ("arlo technologies", TYPE_CAMERA),
    ("ring llc", TYPE_CAMERA),
    ("blink by amazon", TYPE_CAMERA),
    ("immedia semiconductor", TYPE_CAMERA),
    ("genetec", TYPE_CAMERA),
    ("avigilon", TYPE_CAMERA),
    ("axon enterprise", TYPE_CAMERA),
    ("taser international", TYPE_CAMERA),
    ("dahua", TYPE_CAMERA),
    ("amcrest", TYPE_CAMERA),
    ("lorex", TYPE_CAMERA),

    # Registered vendor names from TheRealSirHaXalot/AntiHunter-Command-
    # Control-PRO's vendor_rules.tsv (MIT, see CREDITS.md). Only names that
    # point at one kind of product; radio-module and chip makers (Espressif,
    # Nordic, AzureWave, Foxconn ...) are left out because they end up in
    # every kind of device. "arris group"/"tile, inc" are spelled out so
    # they cannot match Harris or "versatile".
    ("hanwha", TYPE_CAMERA),
    ("uniview", TYPE_CAMERA),
    ("mobotix", TYPE_CAMERA),
    ("arlo technology", TYPE_CAMERA),
    ("swann", TYPE_CAMERA),
    ("ezviz", TYPE_CAMERA),
    ("flir", TYPE_CAMERA),
    ("rhombus", TYPE_CAMERA),
    ("dexcom", TYPE_HEALTH),
    ("medtronic", TYPE_HEALTH),
    ("abbott", TYPE_HEALTH),
    ("omron healthcare", TYPE_HEALTH),
    ("withings", TYPE_HEALTH),
    ("tile, inc", TYPE_TRACKER),
    ("chipolo", TYPE_TRACKER),
    ("geotab", TYPE_VEHICLE),
    ("samsara", TYPE_VEHICLE),
    ("general motors", TYPE_VEHICLE),
    ("alps alpine", TYPE_VEHICLE),
    ("visteon", TYPE_VEHICLE),
    ("kenwood", TYPE_RADIO),
    ("motorola solutions", TYPE_RADIO),   # before "motorola" (phones) below
    ("hytera", TYPE_RADIO),
    ("tait electronics", TYPE_RADIO),
    ("codan limited", TYPE_RADIO),
    ("luxottica", TYPE_GLASSES),
    ("icom inc", TYPE_RADIO),
    ("sepura", TYPE_RADIO),
    ("parrot sa", TYPE_DRONE),
    ("skydio", TYPE_DRONE),
    ("honor device", TYPE_PHONE),
    ("hmd global", TYPE_PHONE),
    ("itel mobile", TYPE_PHONE),
    ("raspberry pi", TYPE_COMPUTER),
    ("ricoh", TYPE_PRINTER),
    ("skyworth", TYPE_TV),
    ("sharp", TYPE_TV),
    ("assa abloy", TYPE_LOCK),
    ("allegion", TYPE_LOCK),
    ("allterco robotics", TYPE_SMART_HOME),
    ("signify", TYPE_SMART_HOME),
    ("irobot", TYPE_SMART_HOME),
    ("roborock", TYPE_SMART_HOME),
    ("dyson", TYPE_SMART_HOME),
    ("lutron", TYPE_SMART_HOME),
    ("chamberlain", TYPE_SMART_HOME),
    ("simplisafe", TYPE_SMART_HOME),
    ("resideo", TYPE_SMART_HOME),
    ("vivint", TYPE_SMART_HOME),
    ("whirlpool", TYPE_SMART_HOME),
    ("bsh hausger", TYPE_SMART_HOME),
    ("haier", TYPE_SMART_HOME),
    ("midea", TYPE_SMART_HOME),
    ("digi international", TYPE_NETWORK),
    ("mikrotikls", TYPE_NETWORK),
    ("routerboard", TYPE_NETWORK),
    ("cradlepoint", TYPE_NETWORK),
    ("sierra wireless", TYPE_NETWORK),
    ("inseego", TYPE_NETWORK),
    ("peplink", TYPE_NETWORK),
    ("meraki", TYPE_NETWORK),
    ("juniper networks", TYPE_NETWORK),
    ("ruckus", TYPE_NETWORK),
    ("extreme networks", TYPE_NETWORK),
    ("fortinet", TYPE_NETWORK),
    ("d-link", TYPE_NETWORK),
    ("belkin", TYPE_NETWORK),
    ("zyxel", TYPE_NETWORK),
    ("h3c", TYPE_NETWORK),
    ("arcadyan", TYPE_NETWORK),
    ("sagemcom", TYPE_NETWORK),
    ("commscope", TYPE_NETWORK),
    ("arris group", TYPE_NETWORK),
    ("arris enterprises", TYPE_NETWORK),
    ("technicolor", TYPE_NETWORK),
    ("vantiva", TYPE_NETWORK),
    ("askey", TYPE_NETWORK),
    ("fiberhome", TYPE_NETWORK),
    ("sercomm", TYPE_NETWORK),
    ("calix", TYPE_NETWORK),
    ("adtran", TYPE_NETWORK),

    # Phones / Mobile devices
    ("apple", TYPE_PHONE),  # Could be phone, tablet, laptop, watch - default to phone
    ("samsung electronics", TYPE_PHONE),
    ("xiaomi", TYPE_PHONE),
    ("huawei", TYPE_PHONE),
    ("oneplus", TYPE_PHONE),
    ("oppo", TYPE_PHONE),
    ("vivo", TYPE_PHONE),
    ("realme", TYPE_PHONE),
    ("motorola", TYPE_PHONE),
    ("nokia", TYPE_PHONE),
    ("lg electronics", TYPE_PHONE),
    ("zte", TYPE_PHONE),
    ("google", TYPE_PHONE),
    ("fairphone", TYPE_PHONE),
    ("nothing", TYPE_PHONE),

    # Computers / Laptops
    ("dell", TYPE_LAPTOP),
    ("lenovo", TYPE_LAPTOP),
    ("hewlett packard", TYPE_LAPTOP),
    ("hp inc", TYPE_LAPTOP),
    ("asus", TYPE_LAPTOP),
    ("acer", TYPE_LAPTOP),
    ("microsoft", TYPE_COMPUTER),
    ("intel corporate", TYPE_COMPUTER),
    ("gigabyte", TYPE_COMPUTER),
    ("msi", TYPE_COMPUTER),

    # Audio devices
    ("bose", TYPE_HEADPHONES),
    ("sony", TYPE_HEADPHONES),
    ("sennheiser", TYPE_HEADPHONES),
    ("jabra", TYPE_HEADPHONES),
    ("beats", TYPE_HEADPHONES),
    ("jbl", TYPE_SPEAKER),
    ("harman", TYPE_SPEAKER),
    ("bang & olufsen", TYPE_SPEAKER),
    ("sonos", TYPE_SPEAKER),
    ("skullcandy", TYPE_HEADPHONES),
    ("audio-technica", TYPE_HEADPHONES),
    ("plantronics", TYPE_HEADPHONES),
    ("anker", TYPE_HEADPHONES),

    # Watches / Wearables
    ("fitbit", TYPE_WATCH),
    ("garmin", TYPE_WATCH),
    ("polar", TYPE_WATCH),
    ("suunto", TYPE_WATCH),
    ("whoop", TYPE_WEARABLE),
    ("oura", TYPE_WEARABLE),

    # Smart Home / IoT
    ("amazon", TYPE_SMART_HOME),
    ("ring", TYPE_SMART_HOME),
    ("nest", TYPE_SMART_HOME),
    ("philips", TYPE_SMART_HOME),
    ("ikea", TYPE_SMART_HOME),
    ("tuya", TYPE_SMART_HOME),
    ("shelly", TYPE_SMART_HOME),
    ("switchbot", TYPE_SMART_HOME),
    ("aqara", TYPE_SMART_HOME),
    ("wyze", TYPE_SMART_HOME),
    ("eufy", TYPE_SMART_HOME),
    ("ecobee", TYPE_SMART_HOME),
    ("hue", TYPE_SMART_HOME),
    ("smartthings", TYPE_SMART_HOME),
    ("tp-link", TYPE_SMART_HOME),
    ("meross", TYPE_SMART_HOME),
    ("govee", TYPE_SMART_HOME),
    ("lifx", TYPE_SMART_HOME),
    ("nanoleaf", TYPE_SMART_HOME),
    ("yale", TYPE_SMART_HOME),
    ("august", TYPE_SMART_HOME),
    ("schlage", TYPE_SMART_HOME),

    # TVs / Displays
    ("roku", TYPE_TV),
    ("vizio", TYPE_TV),
    ("tcl", TYPE_TV),
    ("hisense", TYPE_TV),
    ("chromecast", TYPE_TV),
    ("fire tv", TYPE_TV),

    # Vehicles
    ("tesla", TYPE_VEHICLE),
    ("ford", TYPE_VEHICLE),
    ("gm", TYPE_VEHICLE),
    ("volkswagen", TYPE_VEHICLE),
    ("bmw", TYPE_VEHICLE),
    ("mercedes", TYPE_VEHICLE),
    ("audi", TYPE_VEHICLE),
    ("toyota", TYPE_VEHICLE),
    ("honda", TYPE_VEHICLE),
    ("nissan", TYPE_VEHICLE),
    ("hyundai", TYPE_VEHICLE),
    ("kia", TYPE_VEHICLE),
    ("volvo", TYPE_VEHICLE),
    ("rivian", TYPE_VEHICLE),
    ("lucid", TYPE_VEHICLE),
    ("harley", TYPE_VEHICLE),
    ("continental auto", TYPE_VEHICLE),
    ("bosch", TYPE_VEHICLE),
    ("denso", TYPE_VEHICLE),

    # Gaming
    ("nintendo", TYPE_GAMING),
    ("playstation", TYPE_GAMING),
    ("xbox", TYPE_GAMING),
    ("valve", TYPE_GAMING),
    ("razer", TYPE_GAMING),
    ("steelseries", TYPE_GAMING),
    ("logitech", TYPE_GAMING),

    # Cameras
    ("gopro", TYPE_CAMERA),
    ("canon", TYPE_CAMERA),
    ("nikon", TYPE_CAMERA),
    ("dji", TYPE_CAMERA),
    ("insta360", TYPE_CAMERA),

    # Printers
    ("epson", TYPE_PRINTER),
    ("brother", TYPE_PRINTER),
    ("xerox", TYPE_PRINTER),

    # Network equipment
    ("cisco", TYPE_NETWORK),
    ("netgear", TYPE_NETWORK),
    ("ubiquiti", TYPE_NETWORK),
    ("aruba", TYPE_NETWORK),
    ("linksys", TYPE_NETWORK),
    ("asus router", TYPE_NETWORK),
    ("eero", TYPE_NETWORK),
    ("orbi", TYPE_NETWORK),
]

# BLE Service UUID patterns for device fingerprinting
# Maps UUID patterns to device types (more specific = higher priority)
# UUIDs can be 16-bit (0x180D), 32-bit, or full 128-bit
SERVICE_UUID_PATTERNS = [
    # Wearables / Fitness
    ("0000180d", TYPE_WEARABLE),  # Heart Rate Service
    ("0000181c", TYPE_WEARABLE),  # User Data
    ("00001814", TYPE_WEARABLE),  # Running Speed and Cadence
    ("00001816", TYPE_WEARABLE),  # Cycling Speed and Cadence
    ("00001818", TYPE_WEARABLE),  # Cycling Power
    ("0000181b", TYPE_WEARABLE),  # Body Composition
    ("0000181d", TYPE_WEARABLE),  # Weight Scale

    # Cycling / fitness equipment (source: pycycling supported protocols,
    # Bluetooth SIG assigned numbers)
    ("00001826", TYPE_WEARABLE),  # Fitness Machine Service (smart trainers, treadmills)
    ("6e40fec1", TYPE_WEARABLE),  # Tacx FE-C over BLE (trainers)
    ("347b0001", TYPE_WEARABLE),  # Elite Sterzo steering plate
    ("347b0010", TYPE_WEARABLE),  # Elite Rizer grade simulator
    ("6a4e3200", TYPE_WEARABLE),  # Garmin Varia rear radar

    # Health devices
    ("00001810", TYPE_WEARABLE),  # Blood Pressure
    ("00001808", TYPE_WEARABLE),  # Glucose
    ("00001809", TYPE_WEARABLE),  # Health Thermometer

    # Audio devices (A2DP and related)
    ("0000110b", TYPE_HEADPHONES),  # A2DP Audio Sink
    ("0000110a", TYPE_HEADPHONES),  # A2DP Audio Source
    ("0000111e", TYPE_HEADPHONES),  # Handsfree
    ("0000111f", TYPE_HEADPHONES),  # Handsfree Audio Gateway
    ("00001108", TYPE_HEADPHONES),  # Headset
    ("0000110d", TYPE_HEADPHONES),  # A2DP (Advanced Audio)
    ("00001203", TYPE_HEADPHONES),  # Generic Audio
    ("0000184e", TYPE_HEADPHONES),  # Audio Stream Control
    ("0000184f", TYPE_HEADPHONES),  # Broadcast Audio Scan
    ("00001850", TYPE_HEADPHONES),  # Published Audio Capabilities
    ("00001853", TYPE_HEADPHONES),  # Common Audio

    # Gaming / HID
    ("00001812", TYPE_GAMING),  # Human Interface Device (keyboards, mice, controllers)
    ("00001124", TYPE_GAMING),  # HID (legacy)

    # Apple-specific (Continuity, AirDrop, etc.)
    ("d0611e78", TYPE_PHONE),  # Apple Continuity
    ("7905f431", TYPE_PHONE),  # Apple Notification Center
    ("89d3502b", TYPE_PHONE),  # Apple Media Service
    ("0000fd6f", TYPE_PHONE),  # Exposure Notification (Apple/Google contact tracing, phones)

    # Google/Android
    ("0000fe9f", TYPE_PHONE),  # Google Fast Pair
    ("0000fe2c", TYPE_PHONE),  # Google Nearby

    # Smart Home / IoT
    ("0000181a", TYPE_SMART_HOME),  # Environmental Sensing
    ("0000fef5", TYPE_SMART_HOME),  # Philips Hue / Dialog
    ("0000fee7", TYPE_SMART_HOME),  # Tencent IoT
    ("0000feaa", TYPE_SMART_HOME),  # Google Eddystone (beacons); Find Hub frames are caught earlier
    # Source for the next five: OffGridPete/Fieldwatch catalog 111 (v1.1.44).
    ("0000fcd2", TYPE_SMART_HOME),  # BTHome v2 sensors (Shelly, ESPHome)
    ("0000fff6", TYPE_SMART_HOME),  # Matter (usually in setup)
    ("0000fe03", TYPE_SMART_HOME),  # Amazon (Sidewalk / Echo)
    ("0000fe95", TYPE_SMART_HOME),  # Xiaomi Mi Home family (sensors, locks, lights, bands)
    ("0000fdcd", TYPE_SMART_HOME),  # Qingping sensors
    ("0000fd3d", TYPE_SMART_HOME),  # SwitchBot
    ("f47b5e2d4a9e4c5a9b3f8e1d2c3a4b5c", TYPE_PHONE),  # Bitchat BLE mesh chat
    ("0000feab", TYPE_SMART_HOME),  # Nokia beacons

    # Trackers / Finders (source: jbohack/nyanBOX detector fingerprints,
    # cross-checked against Bluetooth SIG assigned 16-bit UUID numbers)
    ("0000feed", TYPE_TRACKER),  # Tile
    ("0000fd84", TYPE_TRACKER),  # Tile, its third SIG UUID (SquachWatch-CYD)
    ("0000fe65", TYPE_TRACKER),  # Chipolo (SquachWatch-CYD)
    ("0000feb7", TYPE_GLASSES),  # Meta (SquachWatch-CYD; Quest is caught by name first)
    ("0000feb8", TYPE_GLASSES),  # Meta
    ("0000fe45", TYPE_GLASSES),  # Snap Spectacles
    ("0000308a", TYPE_SMART_HOME),  # Flipper's BUSY Bar desk sign
    # Fieldwatch catalog 112 and blesploit device-library (Nov 2026)
    ("0000fea0", TYPE_TV),  # Google Cast
    ("0000fe79", TYPE_PRINTER),  # Zebra (label printers, scanners)
    ("0000fdfb", TYPE_WEARABLE),  # Tandem insulin pump
    ("c5163c4b9b63570da3a8407716f04276", TYPE_WEARABLE),  # Owlet baby monitor sock
    ("b5e22de931ee42abbe6a9be0837aa344", TYPE_VEHICLE),  # Escort radar detector
    ("0000fd50", TYPE_SMART_HOME),  # Tuya BLE
    ("0000a201", TYPE_SMART_HOME),  # Tuya BLE (legacy)
    ("2141e110", TYPE_SMART_HOME),  # Daikin Madoka thermostat (UART service)
    ("0000fef3", TYPE_PHONE),  # Google Nearby / Quick Share (Android phones)
    # Fieldwatch catalog 114 and SquachWatch-CYD v1.50 (Nov 2026)
    ("7fc4c6d58fab452a98718d707c939a6f", TYPE_SMART_HOME),  # Acuity lighting
    ("2a668fa4290244688568", TYPE_VEHICLE),  # Cobra radar detector / dashcam
    ("0000fe48", TYPE_VEHICLE),  # GM phone-as-key
    ("7a2300015475a6a4654c", TYPE_GLASSES),  # Brilliant Labs Frame / Halo
    ("0000fe07", TYPE_SPEAKER),  # Sonos
    ("0000feec", TYPE_TRACKER),  # Tile
    ("0000fd5a", TYPE_TRACKER),  # Samsung SmartTag
    # Chipolo and Polar's own SIG member UUIDs, so a renamed tag or strap is
    # still recognised (source: OffGridPete/Fieldwatch Catalog 96).
    ("0000fe33", TYPE_TRACKER),  # Chipolo
    ("0000fa25", TYPE_TRACKER),  # Pebblebee / moto tag (Fieldwatch catalog 111)
    ("0000feee", TYPE_WEARABLE),  # Polar (heart-rate strap or watch)
    ("0000febe", TYPE_SMART_HOME),  # Bose

    # Smart glasses
    ("0000fd5f", TYPE_GLASSES),  # Meta/Ray-Ban Meta glasses

    # Off-grid mesh radio
    ("6ba1b21815a8461f9fa85dcae273eafd", TYPE_MESH),  # Meshtastic

    # Flipper Zero also advertises these 16-bit service UUIDs (in
    # addition to company ID 0x0E29, checked separately in
    # classify_by_manufacturer_data) -- source: blesploit device-library.
    ("00003080", TYPE_FLIPPER),  # source: OffGridPete/Fieldwatch Catalog 96
    ("00003081", TYPE_FLIPPER),
    ("00003082", TYPE_FLIPPER),
    ("00003083", TYPE_FLIPPER),

    # BLE tire pressure sensors (aftermarket, phone-app-paired -- not the
    # 315/433 MHz RF a car's own ECU listens for, which needs an SDR and is
    # out of scope here). 0xFBB0 is the vendor UUID a wide, cross-checked
    # set of these actually advertise (source: ra6070/BLE-TPMS, an ESP32
    # BLE-TPMS reverse-engineering project, MIT licensed, plus independent
    # confirmation from Arduino/Espruino forum teardown threads).
    ("0000fbb0", TYPE_VEHICLE),

    # Sony Sound Connect / SongPal proprietary service UUIDs -- a more
    # specific audio-device signal than the generic Sony company ID
    # fallback below (source: blesploit device-library).
    ("5b833e05-6bc7-4802-8e9a-723ceca4bd8f".replace("-", ""), TYPE_HEADPHONES),
    ("5b833e26-6bc7-4802-8e9a-723ceca4bd8f".replace("-", ""), TYPE_HEADPHONES),
    ("5b833e28-6bc7-4802-8e9a-723ceca4bd8f".replace("-", ""), TYPE_HEADPHONES),
    ("5b833e20-6bc7-4802-8e9a-723ceca4bd8f".replace("-", ""), TYPE_HEADPHONES),

    # Nuki smart lock/opener (Keyturner protocol) -- pairing-mode and
    # normal-operation service UUIDs for both product lines, source:
    # technyon/nuki_ble (MIT licensed, the official open-source Nuki BLE
    # client library) -- verified directly in its NukiLockConstants.h /
    # NukiOpenerConstants.h source, not just referenced secondhand.
    ("a92ee100-5501-11e4-916c-0800200c9a66".replace("-", ""), TYPE_LOCK),  # Nuki Lock pairing
    ("a92ee200-5501-11e4-916c-0800200c9a66".replace("-", ""), TYPE_LOCK),  # Nuki Lock (Keyturner)
    ("a92ae100-5501-11e4-916c-0800200c9a66".replace("-", ""), TYPE_LOCK),  # Nuki Opener pairing
    ("a92ae200-5501-11e4-916c-0800200c9a66".replace("-", ""), TYPE_LOCK),  # Nuki Opener (Keyturner)

    # Note: Tesla's iOS-fallback (service UUID 0x1122) and Swapfiets
    # (service UUID 0x1580) are deliberately NOT listed here -- those
    # 16-bit UUIDs aren't specific enough alone (0x1122/0x1580 are
    # generic legacy SIG-assigned UUIDs), so they're only classified
    # when combined with a name match in classify_device().

    # Location/Navigation
    ("00001819", TYPE_WEARABLE),  # Location and Navigation

    # Watches (specific manufacturer UUIDs)
    ("cba20d00", TYPE_WATCH),  # SwitchBot
    ("0000fee0", TYPE_WATCH),  # Xiaomi Mi Band / Amazfit
    ("0000feea", TYPE_WATCH),  # Swirl Networks (wearables)

    # Printers
    ("00001118", TYPE_PRINTER),  # Direct Printing
    ("00001119", TYPE_PRINTER),  # Reference Printing

    # Camera
    ("00001822", TYPE_CAMERA),  # Camera Profile

    # Fieldwatch catalogs 119-170
    ("00001854", TYPE_HEALTH),      # Hearing Access Service (hearing aids)
    ("7d74f4bd", TYPE_HEALTH),      # hearing aid vendor service
    ("0000fe0f", TYPE_SMART_HOME),  # Philips Hue (Signify)
    ("0000fca6", TYPE_BEACON),      # Hubble network tags
    ("0000fe04", TYPE_LOCK),        # Openpath access readers
    ("0000fed9", TYPE_WATCH),       # Pebble
    ("0000fe51", TYPE_VEHICLE),     # SRAM bike parts
    ("0000fd81", TYPE_LOCK),        # CANDY HOUSE (Sesame)
    ("669a9001", TYPE_SMART_HOME),  # Hörmann garage door
    ("00467768", TYPE_SMART_HOME),  # Improv Wi-Fi setup (ESPHome and friends)
    ("39b31fec", TYPE_SMART_HOME),  # Inspector BLE
    ("00001827", TYPE_SMART_HOME),  # Bluetooth mesh device waiting to be set up (Mesh Provisioning)
]

# Human-readable names for common service UUIDs
SERVICE_UUID_NAMES = {
    "0000180d": "Heart Rate",
    "0000180f": "Battery",
    "00001800": "Generic Access",
    "00001801": "Generic Attribute",
    "0000180a": "Device Info",
    "00001812": "HID",
    "0000181a": "Environmental",
    "0000110b": "A2DP Sink",
    "0000110a": "A2DP Source",
    "0000fd6f": "Exposure Notification",
    "0000fcd2": "BTHome",
    "0000fff6": "Matter",
    "0000fe03": "Amazon Sidewalk",
    "0000fe95": "Xiaomi Mi Home",
    "0000308a": "BUSY Bar",
    "0000fea0": "Google Cast",
    "0000fef3": "Google Nearby",
    "0000fd50": "Tuya",
    "00000001ba2a46c9ae4901b0961f68bb": "KISS TNC",
    "0000fe9f": "Google Fast Pair",
    "0000fee0": "Mi Band",
}


def classify_by_uuids(service_uuids: Optional[list[str]]) -> Optional[str]:
    """
    Classify a device based on its BLE service UUIDs.
    Returns device type or None if no match.
    """
    if not service_uuids:
        return None

    # Normalize UUIDs to lowercase for comparison
    normalized = [uuid.lower().replace("-", "") for uuid in service_uuids]

    # Check each UUID against patterns
    for uuid in normalized:
        for pattern, device_type in SERVICE_UUID_PATTERNS:
            if pattern in uuid:
                return device_type

    return None


def get_uuid_names(service_uuids: Optional[list[str]]) -> list[str]:
    """Get human-readable names for service UUIDs."""
    if not service_uuids:
        return []

    names = []
    for uuid in service_uuids:
        normalized = uuid.lower().replace("-", "")
        # Check for known UUIDs
        for pattern, name in SERVICE_UUID_NAMES.items():
            if pattern in normalized:
                names.append(name)
                break
    for name in _sigtypes.uuid_names(service_uuids):
        if name not in names:
            names.append(name)
    return names


# Bluetooth major device class to device type mapping
# See: https://www.bluetooth.com/specifications/assigned-numbers/baseband/
DEVICE_CLASS_MAJOR_MAP = {
    1: TYPE_COMPUTER,     # Computer
    2: TYPE_PHONE,        # Phone
    3: TYPE_NETWORK,      # LAN/Network Access Point
    4: TYPE_HEADPHONES,   # Audio/Video
    5: TYPE_GAMING,       # Peripheral (keyboard, mouse, etc.)
    6: TYPE_PRINTER,      # Imaging (printer, scanner, camera)
    7: TYPE_WEARABLE,     # Wearable
    8: TYPE_GAMING,       # Toy
    9: TYPE_WEARABLE,     # Health
}


def classify_by_device_class(device_class: Optional[int]) -> Optional[str]:
    """Classify a device based on its Classic Bluetooth device class.

    Returns device type or None if no match.
    """
    if device_class is None:
        return None

    # Major device class is bits 8-12
    major = (device_class >> 8) & 0x1F
    return DEVICE_CLASS_MAJOR_MAP.get(major)


# --- Devices discovered on the LAN via mDNS (see mdns.py) -------------------
# They carry no Bluetooth data, so their own announced services / model name
# decide the type. mdns.py stores service types like "_ipp._tcp" plus a
# "hap-category:<name>" entry for HomeKit accessories.

_MDNS_HAP_TYPES = {
    "bridge": TYPE_SMART_HOME, "fan": TYPE_SMART_HOME, "light": TYPE_SMART_HOME,
    "lock": TYPE_LOCK, "outlet": TYPE_SMART_HOME, "switch": TYPE_SMART_HOME,
    "thermostat": TYPE_SMART_HOME, "sensor": TYPE_SMART_HOME,
    "camera": TYPE_CAMERA, "speaker": TYPE_SPEAKER, "tv": TYPE_TV, "router": TYPE_NETWORK,
}

_MDNS_MAC_MODEL_RE = re.compile(r"\bmac\d+,\d+\b")


def is_mdns_key(address: Optional[str]) -> bool:
    """True for the hostname-style address (e.g. "Living-room-TV.local") that
    mDNS-discovered devices are stored under instead of a Bluetooth MAC."""
    return bool(address) and ":" not in address and address.lower().endswith(".local")


def _mdns_service_set(service_uuids: Optional[list[str]]) -> set[str]:
    return {
        s.lower() for s in (service_uuids or [])
        if isinstance(s, str) and (s.endswith("._tcp") or s.startswith("hap-category:"))
    }


def classify_mdns(name: Optional[str], service_uuids: Optional[list[str]], weak: bool = False) -> Optional[str]:
    """Type for an mDNS-discovered device, or None if it isn't one / unsure.

    weak=False: only strong signals (HomeKit category, printer, model name).
    weak=True: broad service-based guesses, meant as a last resort after the
    regular name/vendor rules had their say (a Samsung TV also announces
    AirPlay, so "speaker" must not beat a name that says TV)."""
    services = _mdns_service_set(service_uuids)
    if not services:
        return None
    lname = (name or "").lower()
    if not weak:
        for s in services:
            if s.startswith("hap-category:"):
                mapped = _MDNS_HAP_TYPES.get(s.split(":", 1)[1])
                if mapped:
                    return mapped
        if "_ipp._tcp" in services:
            return TYPE_PRINTER
        if "_esphome._tcp" in services:
            return TYPE_SMART_HOME
        if "_meshtastic._tcp" in services:
            return TYPE_MESH
        if "appletv" in lname or "apple tv" in lname:
            return TYPE_TV
        if "audioaccessory" in lname or "homepod" in lname:
            return TYPE_SPEAKER
        if "macbook" in lname:
            return TYPE_LAPTOP
        if "imac" in lname or "macmini" in lname or "mac mini" in lname or _MDNS_MAC_MODEL_RE.search(lname):
            return TYPE_COMPUTER
        return None
    if services & {"_airplay._tcp", "_raop._tcp", "_spotify-connect._tcp", "_googlecast._tcp", "_yandexio._tcp"}:
        return TYPE_SPEAKER
    if services & {"_smb._tcp", "_ssh._tcp"}:
        return TYPE_COMPUTER
    return None


# Wi-Fi devices (bluewatch/wifi.py) carry what matched as "wifi-sig:" tags in
# service_uuids, the way mDNS devices carry their services there.
_WIFI_TAG_TYPES = {
    "pwnagotchi": TYPE_ATTACK, "pineapple": TYPE_ATTACK, "deauther": TYPE_ATTACK,
    "axon-ssid": TYPE_CAMERA, "flock-ssid": TYPE_CAMERA,
    "flock-oui": TYPE_CAMERA, "axon-oui": TYPE_CAMERA,
    "ezviz-ssid": TYPE_CAMERA,
    "remote-id-fr": TYPE_DRONE, "dji-droneid": TYPE_DRONE, "elrs-ssid": TYPE_DRONE,
    "bodycam-oui": TYPE_CAMERA, "shotspotter-oui": TYPE_CAMERA, "camera-oui": TYPE_CAMERA,
    "osmo-ssid": TYPE_CAMERA, "glasses-oui": TYPE_GLASSES, "drone-oui": TYPE_DRONE,
    "radio-ssid": TYPE_RADIO,
    "hidden-cam-ssid": TYPE_CAMERA, "drone-ssid": TYPE_DRONE, "optic-ssid": TYPE_CAMERA, "rc-ssid": TYPE_DRONE,
    "dashcam-ssid": TYPE_VEHICLE, "dashcam-oui": TYPE_VEHICLE, "fleetcam-oui": TYPE_VEHICLE,
    "fleet-router-oui": TYPE_VEHICLE, "fleet-router-ssid": TYPE_VEHICLE, "radio-oui": TYPE_RADIO, "car-ssid": TYPE_VEHICLE, "eld-ssid": TYPE_VEHICLE,
    "speaker-ssid": TYPE_SPEAKER, "speaker-oui": TYPE_SPEAKER,
    "smart-setup-ssid": TYPE_SMART_HOME, "router-ssid": TYPE_NETWORK, "porkchop": TYPE_ATTACK,
    "camera-ssid": TYPE_CAMERA, "printer-ssid": TYPE_PRINTER, "pc-ssid": TYPE_COMPUTER, "smart-ssid": TYPE_SMART_HOME,
}


def classify_wifi(service_uuids: Optional[list[str]]) -> Optional[str]:
    """Type for a Wi-Fi match, or None if this is not one. Attack tools win
    over a camera address block (somebody could run a deauther on one)."""
    tags = [s[9:] for s in (service_uuids or []) if isinstance(s, str) and s.startswith("wifi-sig:")]
    types = [_WIFI_TAG_TYPES[t] for t in tags if t in _WIFI_TAG_TYPES]
    if TYPE_ATTACK in types:
        return TYPE_ATTACK
    return types[0] if types else None


# Signature confidence: how sure the type is.
# HIGH   = an ID registered to the maker, or an exact protocol match
# MEDIUM = a product name, a registrant with a wide product range, or a
#          shared/generic UUID
# LOW    = a word in the name, a generic module or company ID, a guess
HIGH, MEDIUM, LOW = "high", "medium", "low"
CONFIDENCE_RANK = {LOW: 1, MEDIUM: 2, HIGH: 3}

_WIFI_HIGH_TAGS = frozenset({"pwnagotchi", "remote-id-fr", "dji-droneid", "flock-oui", "axon-oui",
                             "bodycam-oui", "shotspotter-oui"})
_WIFI_LOW_TAGS = frozenset({"hidden-cam-ssid", "car-ssid"})


def _wifi_grade(service_uuids) -> str:
    tags = {s[9:] for s in (service_uuids or []) if isinstance(s, str) and s.startswith("wifi-sig:")}
    want = classify_wifi(service_uuids)
    tags = {t for t in tags if _WIFI_TAG_TYPES.get(t) == want}
    if tags & _WIFI_HIGH_TAGS:
        return HIGH
    if tags and tags <= _WIFI_LOW_TAGS:
        return LOW
    return MEDIUM


def _mdns_grade(device_type: str) -> str:
    return HIGH if device_type in (TYPE_PRINTER, TYPE_SMART_HOME, TYPE_MESH) else MEDIUM


def _surveillance_grade(ev: dict) -> str:
    return HIGH if ev.get("level") == SURVEILLANCE_HIGH else MEDIUM


def _mfg_grade(manufacturer_data: dict, device_type: str) -> str:
    """Decoded payloads (Apple Continuity, DJI, Swift Pair, Aruba, the
    Ray-Ban tag) are exact; a company ID alone is a maker's product range."""
    if COMPANY_ID_FLIPPER in manufacturer_data:
        return HIGH
    if COMPANY_ID_APPLE in manufacturer_data:
        return MEDIUM if device_type == TYPE_BEACON else HIGH
    if COMPANY_ID_META_PLATFORMS_TECH in manufacturer_data and device_type == TYPE_GLASSES:
        return HIGH
    if any(k in manufacturer_data for k in (COMPANY_ID_DJI, COMPANY_ID_MICROSOFT, COMPANY_ID_ARUBA)):
        return HIGH
    return MEDIUM


def _uuid_match(service_uuids) -> Optional[str]:
    """The SERVICE_UUID_PATTERNS entry that classify_by_uuids() matched."""
    for uuid in [str(u).lower().replace("-", "") for u in (service_uuids or [])]:
        for pattern, _ in SERVICE_UUID_PATTERNS:
            if pattern in uuid:
                return pattern
    return None


def _uuid_grade(service_uuids) -> str:
    """A generic Bluetooth SIG service (Heart Rate, 0x18xx) or Nordic UART
    is shared by many products; a member's own 16-bit or 128-bit UUID is not."""
    p = _uuid_match(service_uuids) or ""
    if p.startswith("6e40"):
        return LOW
    if p.startswith("000018") or p.startswith("00002a"):
        return MEDIUM
    return HIGH


def classify_device(
    vendor: Optional[str],
    name: Optional[str] = None,
    service_uuids: Optional[list[str]] = None,
    device_class: Optional[int] = None,
    manufacturer_data: Optional[dict] = None,
    appearance: Optional[int] = None,
    service_data: Optional[dict] = None,
    mac: Optional[str] = None,
) -> str:
    """The device type; see classify_device_detail()."""
    return classify_device_detail(vendor, name, service_uuids, device_class, manufacturer_data,
                                  appearance, service_data, mac)[0]


def classify_device_detail(
    vendor: Optional[str],
    name: Optional[str] = None,
    service_uuids: Optional[list[str]] = None,
    device_class: Optional[int] = None,
    manufacturer_data: Optional[dict] = None,
    appearance: Optional[int] = None,
    service_data: Optional[dict] = None,
    mac: Optional[str] = None,
) -> tuple[str, Optional[str], str]:
    """
    (type, confidence, reason): the confidence grade is HIGH, MEDIUM or LOW
    (None for unknown), the reason a few words on what decided it.

    Classify a device based on its vendor, name, service UUIDs, device
    class, GAP Appearance, Fast Pair service_data, and raw manufacturer
    data. Returns a device type constant.

    Priority: Fast Pair Model ID > Manufacturer data > Service UUIDs >
    GAP Appearance > Name patterns > Device class > Company-ID vendor
    guess > Vendor patterns

    `mac`, if given, gates the generic "apple" -> Phone vendor-pattern
    guess below (see its comment) -- pass it whenever available so a
    device whose vendor came from company_identifiers.py's broad,
    randomized-MAC-only fallback (see db.py's upsert_device()) doesn't
    get guessed as "Phone" on no stronger evidence than "some Apple
    product broadcast this". Omitting it preserves the old, less
    cautious behavior for call sites that don't have a MAC handy.
    """
    # LAN devices found via mDNS have no Bluetooth data; their own announced
    # services/model decide (strong signals only here, see classify_mdns).
    mdns_type = classify_mdns(name, service_uuids)
    if mdns_type:
        return mdns_type, _mdns_grade(mdns_type), "the device's own LAN announcement"
    # A LoRaWAN operator heard by a LoRa sniffer (lorawan.py).
    if service_uuids and "lorawan-operator" in service_uuids:
        return TYPE_NETWORK, HIGH, 'LoRaWAN operator by its registered network address'
    wifi_type = classify_wifi(service_uuids)
    if wifi_type:
        return wifi_type, _wifi_grade(service_uuids), 'Wi-Fi signature'
    # A BLE advert with a broken AD structure (see esp32_scanner.py): only
    # fuzzers and crash tools send these.
    if service_uuids and "ble-sig:malformed" in service_uuids:
        return TYPE_ATTACK, MEDIUM, 'keeps sending malformed Bluetooth adverts (fuzzer or crash tool)'

    # A resolved Fast Pair Model ID names the exact product (e.g. "Sonos
    # Ace"), so it's a stronger signal than any generic UUID/company-ID
    # check below -- checked first.
    if service_data:
        fastpair_type = identify_fastpair_type(service_data)
        if fastpair_type:
            return fastpair_type, HIGH, 'Google Fast Pair model ID'

    # Samsung's VD-family manufacturer data (TVs/AV/monitors/fridges)
    # names the exact device class -- specific enough to check this early,
    # same tier as the Fast Pair Model ID check above.
    if manufacturer_data or service_data:
        samsung_type = identify_samsung_type(manufacturer_data, service_data)
        if samsung_type:
            return samsung_type, HIGH, 'Samsung device-type field'

    # ASTM F3411/OpenDroneID Remote ID (service_data UUID 0xFFFA) is an
    # unambiguous, purpose-built broadcast -- same tier as the two checks
    # above, no risk of a false positive against anything else.
    if service_data and is_drone_remote_id(service_data):
        return TYPE_DRONE, HIGH, 'drone Remote ID broadcast'

    # DULT (service_data UUID 0xFCB2) -- see decode_dult_state()'s docstring.
    # Same tier as Remote ID above: a purpose-built broadcast, no realistic
    # false-positive risk once actual payload bytes are required.
    if service_data and is_dult_tracker(service_data):
        return TYPE_TRACKER, HIGH, 'DULT tracker broadcast'

    # Google Find Hub tags: Eddystone UUID FEAA with frame 0x40/0x41 and a
    # 20- or 32-byte rotating id (Fieldwatch catalog 111). Checked before
    # the generic FEAA -> beacon mapping below.
    if service_data and _advdecode.is_find_hub(_advdecode.service_bytes(service_data, 0xFEAA)):
        return TYPE_TRACKER, HIGH, 'Google Find Hub tag broadcast'

    # Tesla's key-fob/phone-key name pattern is checked first -- it would
    # otherwise get shadowed by the generic iBeacon manufacturer-data
    # classification below, since Tesla's BLE key broadcasts in iBeacon
    # format.
    if name and _TESLA_KEY_RE.match(name):
        return TYPE_VEHICLE, MEDIUM, 'Tesla key name format'

    # BLE TPMS tire sensors that self-identify by name alone (Tesla's
    # tsTPMS, FOBO's aftermarket line) -- see VEHICLE_TPMS_NAME_PREFIXES'
    # comment above for why these aren't matched by company ID instead.
    if name and name.startswith(VEHICLE_TPMS_NAME_PREFIXES):
        return TYPE_VEHICLE, MEDIUM, 'tyre-sensor name'

    # Insta360's GO 3S action camera supports Apple's third-party Find My
    # network program (it's small and easy to lose), so it genuinely
    # broadcasts a real Find My separated-from-owner signal -- which would
    # otherwise shadow it into TYPE_TRACKER below. It's fundamentally a
    # camera that happens to have Find My support, not a tracker, so this
    # is checked first (source: decoded from a live Scan Unit GATT read).
    if name and "insta360" in name.lower():
        return TYPE_CAMERA, MEDIUM, 'Insta360 name'

    # iOS strips manufacturer data from adverts it surfaces to apps, so a
    # Tesla key fob seen via an iOS-based scanner may only have this
    # service UUID plus a looser name shape left to go on (source:
    # blesploit device-library).
    if name and re.match(r'^S[0-9A-Fa-f]{17}$', name) and service_uuids:
        normalized_uuids = [u.lower().replace("-", "") for u in service_uuids]
        if any("00001122" in u for u in normalized_uuids):
            return TYPE_VEHICLE, MEDIUM, 'Tesla key name and service'

    # Swapfiets e-bike lock: company ID + service UUID + exact name,
    # combined since none of those three is specific enough alone
    # (source: blesploit device-library).
    if (name == "Swapfiets" and service_uuids
            and manufacturer_data and COMPANY_ID_SWAPFIETS in manufacturer_data):
        normalized_uuids = [u.lower().replace("-", "") for u in service_uuids]
        if any("00001580" in u for u in normalized_uuids):
            return TYPE_VEHICLE, HIGH, 'Swapfiets name, company ID and service'

    # Aruba access points, combined signals not specific enough alone
    # (source: blesploit device-library).
    if name and _ARUBA_NAME_RE.match(name):
        return TYPE_NETWORK, MEDIUM, 'Aruba access-point name format'

    # Polar watches: company ID alone (0x006B) is reused elsewhere, so
    # require the name too, matching blesploit's own combined condition.
    if name and "polar" in name.lower() and manufacturer_data and COMPANY_ID_POLAR in manufacturer_data:
        return TYPE_WATCH, HIGH, 'Polar name and company ID'

    # Polar's own product names ("Polar H10 1A2B3C4D", "Polar Vantage V2
    # ...") are specific enough on their own; the space keeps Polaroid out.
    # Straps and armbands are wearables, everything else a watch. Source:
    # OffGridPete/Fieldwatch Catalog 96.
    if name and name.startswith("Polar "):
        if re.match(r"Polar (H\d|OH1|Verity)", name):
            return TYPE_WEARABLE, MEDIUM, 'Polar product name'
        return TYPE_WATCH, MEDIUM, 'Polar product name'

    # Huawei: same reasoning -- company ID + name, not either alone.
    if name and "huawei" in name.lower() and manufacturer_data and COMPANY_ID_HUAWEI in manufacturer_data:
        return TYPE_PHONE, MEDIUM, 'Huawei name and company ID'

    # Smart glasses from multi-product companies -- company ID alone
    # would misclassify their other unrelated BLE products (Sony
    # earbuds/speakers, Epson printers/watches, TCL phones/TVs), so the
    # name is required too, same reasoning as Polar/Huawei above.
    # Source: BenGeorgie55/BLE-Scanner (AGPLv3, values only, independently
    # cross-verified against the Bluetooth SIG registry -- see
    # COMPANY_ID_LUXOTTICA's comment above for the verification note):
    #   0x012D -> "Sony Corporation" (exact match)
    #   0x0040 -> "Seiko Epson Corporation" (exact match)
    #   0x0BC6 -> "TCL COMMUNICATION EQUIPMENT CO.,LTD." (exact match)
    if manufacturer_data and name:
        name_l = name.lower()
        if "smarteyeglass" in name_l and COMPANY_ID_SONY in manufacturer_data:
            return TYPE_GLASSES, HIGH, "product name and maker's company ID"
        if "moverio" in name_l and 0x0040 in manufacturer_data:
            return TYPE_GLASSES, HIGH, "product name and maker's company ID"
        if "rayneo" in name_l and 0x0BC6 in manufacturer_data:
            return TYPE_GLASSES, HIGH, "product name and maker's company ID"

    # Ray-Ban Meta Display glasses can advertise without Meta's company ID
    # in the same packet, so the name alone is enough here (a specific
    # product string, not a generic word). Source: OffGridPete/Fieldwatch
    # Catalog 92 (v1.1.20, MIT licensed).
    if name and name.lower().startswith("meta rb display"):
        return TYPE_GLASSES, MEDIUM, 'Ray-Ban Meta Display name'

    # Meta Quest headsets send Meta's company IDs too, so the name is
    # checked before the glasses rule (Fieldwatch catalog 101).
    if name and _QUEST_NAME_RE.match(name):
        return TYPE_GAMING, MEDIUM, 'Meta Quest name'

    # Two-way radios and their Bluetooth accessories, by published name
    # (Fieldwatch catalog 101-113) or by the KISS TNC / PTT-button service.
    if name and _TWO_WAY_RADIO_RE.match(name.strip()):
        return TYPE_RADIO, MEDIUM, 'radio product name'
    all_uuids = list(service_uuids or []) + list((service_data or {}).keys())
    if any(str(u).lower().replace("-", "") in TWO_WAY_RADIO_SERVICE_UUIDS for u in all_uuids):
        return TYPE_RADIO, HIGH, 'radio accessory service'

    # Flipper Devices: a Zero by its own service UUIDs; Flipper's company
    # ID or UUID 0x308A without them is the BUSY Bar desk sign. The address
    # blocks only count when neither says otherwise. See
    # FLIPPER_ZERO_SHORT_UUIDS and FLIPPER_MAC_OUI above.
    short_uuids = {_short_uuid(str(u)) for u in all_uuids}
    if short_uuids & FLIPPER_ZERO_SHORT_UUIDS:
        return TYPE_FLIPPER, HIGH, 'Flipper Zero service'
    if BUSY_BAR_SHORT_UUID in short_uuids or (manufacturer_data and COMPANY_ID_FLIPPER in manufacturer_data):
        return TYPE_SMART_HOME, HIGH, 'Flipper Devices company ID or BUSY Bar service'
    if mac:
        mac_norm = mac.upper().replace("-", ":")
        # Axon body cameras' Bluetooth address prefix (Kismet's bodycam rule).
        if mac_norm.startswith("12:20:13"):
            return TYPE_CAMERA, MEDIUM, 'Axon body-camera address prefix'
        if mac_norm.startswith(FLIPPER_MAC_OUI) or mac_norm.startswith(FLIPPER_MAC_OUI_LEGACY):
            return TYPE_FLIPPER, MEDIUM, 'Flipper Devices address block'

    # Flock/Axon/Raven: camera when the clues reach medium, or when the
    # address sits in Flock's or Axon's own registered OUI block. A lone
    # weak clue (a bird codename, one Raven UUID, the XUNTONG ID) is shown
    # on Device Details but does not set the type. See surveillance_evidence().
    surveillance = surveillance_evidence(mac, name, manufacturer_data, service_uuids, service_data)
    if surveillance and (surveillance["level"] != SURVEILLANCE_LOW or surveillance["registered_oui"]):
        return TYPE_CAMERA, _surveillance_grade(surveillance), 'surveillance-camera clues'

    # Manufacturer-data fingerprints (AirTag/Find My, Flipper Zero, Meta
    # glasses) are the most specific signal available -- check first.
    if manufacturer_data:
        mfg_type = classify_by_manufacturer_data(manufacturer_data)
        if mfg_type:
            return mfg_type, _mfg_grade(manufacturer_data, mfg_type), 'manufacturer data'

    # Try UUID-based classification first (most accurate)
    if service_uuids:
        uuid_type = classify_by_uuids(service_uuids)
        if uuid_type:
            return uuid_type, _uuid_grade(service_uuids), 'service UUID'
    # Most trackers and many sensors send their UUID only as the key of
    # their service data (AD 0x16), not in the UUID list (SquachWatch-CYD).
    if service_data:
        uuid_type = classify_by_uuids([str(k) for k in service_data.keys()])
        if uuid_type:
            return uuid_type, _uuid_grade([str(k) for k in service_data.keys()]), 'service-data UUID'

    # GAP Appearance -- a standardized, vendor-independent category code.
    # Checked before name-pattern heuristics since it's a structured field
    # rather than a spoofable/inconsistent advertised string, but after
    # manufacturer-data/UUID fingerprints since those are more specific.
    appearance_type = classify_by_appearance(appearance)
    if appearance_type:
        return appearance_type, MEDIUM, "the device's declared appearance"

    # Bluetooth SIG service and member UUIDs (sigtypes.py): the company or
    # service the UUID is registered to, checked one by one in the registry.
    sig_type = _sigtypes.uuid_type(list(service_uuids or []) + [str(k) for k in (service_data or {})])
    if sig_type:
        return sig_type, MEDIUM, 'UUID registered to a Bluetooth SIG member'

    # Check name if provided (some devices advertise their type)
    if name:
        name_lower = name.lower()

        # HC-03/05/06 are cheap classic-Bluetooth serial modules -- also
        # the modules most commonly found wired into credit-card
        # skimmers. Exact match only (source: jbohack/nyanBOX's card
        # skimmer detector), flagged distinctly rather than folded into
        # a generic type since it's worth the operator's attention.
        if name in ("HC-03", "HC-05", "HC-06"):
            return TYPE_SKIMMER, LOW, 'generic serial-module name'

        # Cheap BLE (not Classic) serial-bridge modules -- the BLE-side
        # equivalent of HC-03/05/06 above, same "worth a second look"
        # reasoning: these are common in DIY skimmer builds, but are
        # also completely mundane in countless hobbyist/IoT projects, so
        # flagged the same way rather than assumed malicious. Excludes
        # Fieldwatch's own bare "ESP32"/"ESP32-*" rule deliberately --
        # far too generic (the default name on virtually every ESP32
        # hobby project) to be worth the false-positive rate. Source:
        # OffGridPete/Fieldwatch (MIT licensed).
        if name in ("HM-10", "HMSoft", "CC41-A", "AT-09", "BT05", "MLT-BT05") or re.match(r'^JDY-(08|10|16|31)$', name):
            return TYPE_SKIMMER, LOW, 'generic serial-module name'

        # Off-grid mesh radio firmware (source: jbohack/nyanBOX detectors)
        if name.startswith("MeshCore-") or "meshtastic" in name_lower:
            return TYPE_MESH, MEDIUM, 'mesh firmware name'

        # UniFi Protect cameras broadcast a real BLE setup-mode name
        # ("UVC G3/G4/G6 Instant") -- a genuinely BLE-observable signal,
        # unlike most wired/PoE surveillance cameras (source:
        # OffGridPete/Fieldwatch, MIT licensed).
        if name.startswith("UVC G") and "Instant" in name:
            return TYPE_CAMERA, MEDIUM, 'UniFi camera setup name'

        # Drone/controller BLE setup-mode names for makers with no
        # company-ID/UUID fingerprint (Skydio, Autel, HOVERAir) or where
        # only specific product-line names are safe to match (Parrot --
        # matching the bare word "Parrot" would misfire on Parrot's
        # unrelated car-audio Bluetooth kits, so only its actual drone
        # model-name prefixes are checked). Deliberately complementary
        # to, not redundant with, the ASTM Remote ID decoder above: these
        # makers' own notes are that live-flight Remote ID telemetry is
        # "often Wi-Fi and easy to miss" over BLE, so this catches the
        # drone/controller's separate pairing-mode BLE presence instead.
        # Source: OffGridPete/Fieldwatch (MIT licensed).
        if (name.startswith("Skydio") or name.startswith("Autel")
                or name.startswith("Hover") or name.startswith("HOVERAir")
                or name.startswith("ANAFI") or name.startswith("Bebop")):
            return TYPE_DRONE, MEDIUM, 'drone or controller name'

        # More hobby/consumer drone makers by name prefix, plus Parrot's
        # Skycontroller remote. Name-only, so a renamed drone is missed.
        # Source: OffGridPete/Fieldwatch Catalog 90 (v1.1.18, MIT licensed).
        if name_lower.startswith(DRONE_NAME_PREFIXES) or "skycontroller" in name_lower:
            return TYPE_DRONE, MEDIUM, 'drone or controller name'

        # DJI Power portable power station by name, for adverts without the
        # DJI model-ID field (see DJI_POWER_MODEL_IDS). Source: Fieldwatch
        # Catalog 91 (v1.1.19, MIT licensed).
        if name_lower.startswith("power2000"):
            return TYPE_SMART_HOME, MEDIUM, 'DJI Power name'

        # Plejd (Swedish smart-home switches/dimmers/relays) -- every
        # device in a Plejd BLE mesh advertises this exact generic name
        # regardless of specific hardware model (confirmed via a real
        # pyplejd connection log, thomasloven/hass-plejd issue #147:
        # "Saw device XX:XX:XX:XX:XX:XX: P mesh"). The specific model
        # (switch/dimmer/relay/etc.) is NOT recoverable from this --
        # pyplejd's own hardware-type table is dead code (commented out
        # in its current const.py); the live implementation resolves
        # model names from Plejd's cloud API tied to the owner's account,
        # and even the old local approach required first authenticating
        # into the encrypted mesh with a key from that same cloud login --
        # both out of scope here. This only ever gets as specific as
        # "a Plejd smart-home device."
        if name == "P mesh":
            return TYPE_SMART_HOME, MEDIUM, 'Plejd mesh name'

        # Lime e-scooter (source: blesploit device-library)
        if re.match(r'^lime-[0-9]+$', name):
            return TYPE_VEHICLE, MEDIUM, 'Lime scooter name'

        # Find My-style item finders with no dedicated company-ID/UUID
        # fingerprint (unlike Tile/SmartTag/Meta glasses, which have
        # their own service-UUID checks elsewhere) -- specific enough
        # product names to be a safe name-only match. Source:
        # OffGridPete/Fieldwatch (MIT licensed).
        if (name.startswith("Chipolo") or name.startswith("Pebblebee")
                or name_lower == "moto tag"):
            return TYPE_TRACKER, MEDIUM, 'tracker product name'

        # Smart locks with no captured company ID/UUID in Fieldwatch's
        # catalog -- name-only, but specific enough to be low-risk.
        # Source: OffGridPete/Fieldwatch (MIT licensed).
        if name.startswith("LOCKLY") or name.startswith("Lockly") or name.startswith("Kwikset"):
            return TYPE_LOCK, MEDIUM, 'lock product name'

        # Helium LoRaWAN hotspot (source: OffGridPete/Fieldwatch, MIT
        # licensed) -- off-grid mesh-adjacent infrastructure, same type
        # as Meshtastic/MeshCore above.
        if name.startswith("Helium"):
            return TYPE_MESH, MEDIUM, 'Helium hotspot name'

        # Wearable AI voice recorders/pendants -- privacy-relevant in
        # the same way BLE cameras/mics are (a device that may be
        # recording audio nearby), name-only but specific product
        # names. Source: OffGridPete/Fieldwatch (MIT licensed).
        if name.startswith("Fieldy") or name.startswith("Plaud Note") or name.startswith("Plaud NotePin"):
            return TYPE_WEARABLE, MEDIUM, 'recorder product name'

        # Product names from Fieldwatch catalog 112 and blesploit
        # device-library (Nov 2026). See _CATALOG_NAME_RULES.
        for pattern, rule_type in _CATALOG_NAME_RULES:
            if pattern.search(name):
                return rule_type, MEDIUM, 'product name'

        # Common name patterns
        if any(x in name_lower for x in ["iphone", "android", "pixel", "galaxy s", "galaxy z"]):
            return TYPE_PHONE, LOW, 'a word in the name'
        if any(x in name_lower for x in ["ipad", "tab", "tablet"]):
            return TYPE_TABLET, LOW, 'a word in the name'
        if any(x in name_lower for x in ["macbook", "thinkpad", "xps", "laptop"]):
            return TYPE_LAPTOP, LOW, 'a word in the name'
        if any(x in name_lower for x in ["imac", "mac mini", "mac pro", "desktop"]):
            return TYPE_COMPUTER, LOW, 'a word in the name'
        if any(x in name_lower for x in ["watch", "band", "mi band"]):
            return TYPE_WATCH, LOW, 'a word in the name'
        if any(x in name_lower for x in ["airpod", "buds", "earbuds", "headphone"]):
            return TYPE_HEADPHONES, LOW, 'a word in the name'
        if any(x in name_lower for x in ["homepod", "echo", "speaker"]):
            return TYPE_SPEAKER, LOW, 'a word in the name'
        if any(x in name_lower for x in ["tv", "roku", "firestick", "chromecast"]):
            return TYPE_TV, LOW, 'a word in the name'
        if any(x in name_lower for x in ("car", "vehicle", "model 3", "model y", "model s", "tpms") + VEHICLE_OEM_NAME_PATTERNS):
            return TYPE_VEHICLE, LOW, 'a word in the name'

        # rtl_433 (sub-GHz, 433/868 MHz) model names -- brands reliably
        # decoded in Europe per rtl_433's own protocol table, source:
        # merbanan/rtl_433 README. Weather stations and remotes/doorbells
        # both land in the existing smart-home bucket rather than new
        # types, since that's already the closest fit (Environmental
        # Sensing / smart-home sensors above use the same type).
        if any(x in name_lower for x in (
            "lacrosse", "la crosse", "bresser", "auriol", "fineoffset", "fine offset",
            "oregon-th", "oregon scientific", "nexus-th", "wh1080", "wh31", "wh51",
            "wh65", "wh80", "wh90", "wh45", "ws80", "ws90",
        )):
            return TYPE_SMART_HOME, HIGH, 'rtl_433 protocol decode'
        if any(x in name_lower for x in (
            "somfy", "nice-flor", "dickert", "proflame", "instat", "watts-vision",
            "honeywell-activlink", "elro-db", "chuango", "cavius",
            # rolling-code remotes (rtl_433 Somfy-RTS, Microchip-HCS200, Secplus-v1/v2)
            "hcs200", "hcs300", "keeloq", "secplus",
        )):
            return TYPE_SMART_HOME, HIGH, 'rtl_433 protocol decode'

        # Wireless M-Bus (868 MHz) -- utility meters (electricity, water,
        # heat, gas). rtl_433's own decoder reports these generically as
        # "Wireless-MBus" (see rtl_433 model.c) rather than by brand, since
        # the manufacturer/customer ID lives inside the encrypted payload,
        # not the frame header it decodes. Norwegian AMS meters (Kamstrup,
        # Aidon, Kaifa) use this same OMS/wM-Bus framing on 868 MHz.
        if "mbus" in name_lower or "m-bus" in name_lower:
            return TYPE_METER, HIGH, 'rtl_433 protocol decode'
        # The other meters and energy monitors rtl_433 decodes: ERT, Neptune
        # and Badger in North America, clamp-on monitors (Efergy, Sparsnäs,
        # CurrentCost...) anywhere. See rtl433.METER_MODEL_PREFIXES.
        if rtl433.is_meter_model(name):
            return TYPE_METER, HIGH, 'rtl_433 protocol decode'

    # Try Classic BT device class (more reliable than vendor guessing)
    if device_class is not None:
        class_type = classify_by_device_class(device_class)
        if class_type:
            return class_type, MEDIUM, 'Classic Bluetooth device class'

    # Apple Continuity Nearby Info (0x10) or Handoff (0x0C): sent by an
    # iPhone, or by an iPad, Mac or Watch in use -- most often a phone, so
    # it is the best guess left for an otherwise unidentified Apple advert.
    # Idea from SquachWatch-CYD v1.44 ("(iPhone?)" labels).
    apple_payload = (manufacturer_data or {}).get(COMPANY_ID_APPLE)
    if apple_payload:
        apple_types = {t for t, _ in _walk_apple_tlvs(apple_payload)}
        if apple_types & {APPLE_NEARBY_INFO_TYPE_BYTE, 0x0C}:
            return TYPE_PHONE, LOW, 'Apple Nearby/Handoff message (most often a phone)'

    # Weak company-ID-only vendor guess (see VENDOR_COMPANY_ID_MAP) --
    # more reliable than a fuzzy vendor-string match since it comes from
    # the chipset rather than an OUI/name lookup, but checked after
    # device_class since it can't distinguish a vendor's product line.
    if manufacturer_data:
        vendor_id_type = classify_by_vendor_company_id(manufacturer_data)
        if vendor_id_type:
            return vendor_id_type, LOW, 'company ID only'
        vendor_id_type = _sigtypes.company_type(manufacturer_data)
        if vendor_id_type:
            return vendor_id_type, LOW, 'company ID only'

    # Fall back to vendor-based classification
    if vendor:
        vendor_lower = vendor.lower()
        for pattern, device_type in VENDOR_PATTERNS:
            if pattern in vendor_lower:
                # "apple" -> Phone is a pure guess -- Apple makes phones,
                # tablets, laptops, watches, AirPods, and more, all under
                # this one vendor string, so it only means anything when
                # vendor came from a real MAC-OUI match (a fixed address
                # actually manufactured/registered by Apple). For a
                # randomized (privacy) MAC, vendor here almost certainly
                # came from company_identifiers.py's broad company-ID
                # fallback instead -- which only proves "some Apple
                # product's radio chip", not "this is a phone". Skip the
                # guess in that case and let the device stay Unknown
                # (with its real vendor name still shown) rather than
                # confidently mislabeling e.g. an AirTag or Apple Watch
                # that none of the more specific Apple Continuity
                # decoders above happened to positively identify.
                if pattern == "apple" and device_type == TYPE_PHONE and mac and is_randomized_mac(mac):
                    continue
                return device_type, LOW, 'vendor name only'

    # Last resort for mDNS-discovered devices: broad service-based guess.
    weak_mdns_type = classify_mdns(name, service_uuids, weak=True)
    if weak_mdns_type:
        return weak_mdns_type, LOW, 'LAN services only'

    return TYPE_UNKNOWN, None, ''



# User-defined types (e.g. a "Lawnmower" category for a robotic mower),
# managed via the Config > Classes UI and stored in the `custom_types` DB
# table. Kept as an in-process cache rather than a DB round-trip per
# lookup, since get_type_icon()/get_type_label() are plain sync functions
# called once per device in tight list-rendering loops (see server.py).
# The daemon and web server share one process/event loop, so a single
# in-memory dict here is visible to both -- db.py's custom-type CRUD
# functions call set_custom_types() after every mutation to resync it.
_CUSTOM_TYPE_ICONS: dict = {}
_CUSTOM_TYPE_LABELS: dict = {}


def set_custom_types(types: list) -> None:
    """Replace the in-process custom-type cache wholesale. `types` is an
    iterable of (key, icon, label) tuples -- called at startup (loaded
    from the DB) and after any Config > Classes add/edit/delete."""
    _CUSTOM_TYPE_ICONS.clear()
    _CUSTOM_TYPE_LABELS.clear()
    for key, icon, label in types:
        _CUSTOM_TYPE_ICONS[key] = icon
        _CUSTOM_TYPE_LABELS[key] = label


def is_builtin_type(device_type: str) -> bool:
    """True if `device_type` is one of the hardcoded TYPE_* constants
    above, as opposed to a user-defined custom type -- used to keep a
    new custom type's key from colliding with a built-in one."""
    return device_type in TYPE_LABELS


def get_type_icon(device_type: str) -> str:
    """Get the icon for a device type (built-in or user-defined)."""
    if device_type in TYPE_ICONS:
        return TYPE_ICONS[device_type]
    return _CUSTOM_TYPE_ICONS.get(device_type, TYPE_ICONS[TYPE_UNKNOWN])


def get_type_label(device_type: str) -> str:
    """Get the human-readable label for a device type (built-in or user-defined)."""
    if device_type in TYPE_LABELS:
        return TYPE_LABELS[device_type]
    return _CUSTOM_TYPE_LABELS.get(device_type, TYPE_LABELS[TYPE_UNKNOWN])


def get_all_types() -> list[tuple[str, str, str]]:
    """Get all device types (built-in and user-defined) with their icons and labels."""
    types = [
        (dtype, TYPE_ICONS[dtype], TYPE_LABELS[dtype])
        for dtype in TYPE_LABELS.keys()
    ]
    types.extend(
        (key, _CUSTOM_TYPE_ICONS[key], _CUSTOM_TYPE_LABELS[key])
        for key in _CUSTOM_TYPE_LABELS.keys()
    )
    return types
