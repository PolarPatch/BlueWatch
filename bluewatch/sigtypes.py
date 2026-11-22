"""Device type from a Bluetooth SIG assigned number (16-bit service UUID or
company identifier).

A weak, last-resort signal: one company makes many products, so these only
decide the type when nothing more specific (manufacturer-data decoders,
named fingerprints, Appearance, name patterns) already did. See
classify_device() in classifier.py for the order.

Which IDs to cover came from comparing BlueWatch with lukeswitz/AntiHunter's
ble_id_class.h (2026-11-22). No code or table was copied from there (AGPL):
every number below was checked one by one against the Bluetooth SIG's own
registries (bitbucket.org/bluetooth-SIG/public, assigned_numbers/uuids/
member_uuids.yaml, service_uuids.yaml and company_identifiers/
company_identifiers.yaml, fetched 2026-11-22), and the type mapping is
BlueWatch's own. Two of AntiHunter's labels were wrong by the registry and
are corrected here: 0x0043 is Parrot Automotive (car kits, not drones) and
0x0089 is GN Hearing (hearing aids, not Jabra). Apple's 0xFD44 and Samsung's
0xFD59 are left out on purpose: the registry only names the company, and
both are used across phones and accessories.

Values are BlueWatch type strings (the TYPE_* constants in classifier.py),
written out here to avoid a circular import.
"""

from typing import Optional

AUDIO = "audio"
SPEAKER = "speaker"
BEACON = "beacon"
CAMERA = "camera"
HEALTH = "health"
SMART = "smart"
LOCK = "lock"
GAMING = "gaming"
PHONE = "phone"
RADIO = "radio"
NETWORK = "network"
TRACKER = "tracker"
VEHICLE = "vehicle"
WEARABLE = "wearable"
WATCH = "watch"
GLASSES = "glasses"

# 16-bit UUID -> (type, short name as the SIG registry gives it).
# Checked against service_uuids.yaml (0x18xx) and member_uuids.yaml (0xFxxx).
SIG_UUID_TYPES: dict[int, tuple[str, str]] = {
    # SIG-defined GATT services that say what the device is
    0x1802: (TRACKER, "Immediate Alert"),       # key finders ("iTag") ring through this
    0x1815: (SMART, "Automation IO"),
    0x181F: (HEALTH, "Continuous Glucose Monitoring"),
    0x1821: (BEACON, "Indoor Positioning"),
    0x1827: (SMART, "Mesh Provisioning"),
    0x1828: (SMART, "Mesh Proxy"),
    0x183A: (HEALTH, "Insulin Delivery"),
    0x183B: (SMART, "Binary Sensor"),
    0x183E: (WEARABLE, "Physical Activity Monitor"),
    0x1840: (HEALTH, "Generic Health Sensor"),
    0x1844: (AUDIO, "Volume Control"),
    0x1846: (AUDIO, "Coordinated Set Identification"),
    0x184B: (PHONE, "Telephone Bearer"),
    0x1851: (AUDIO, "Basic Audio Announcement"),
    0x1852: (AUDIO, "Broadcast Audio Announcement"),
    0x1854: (HEALTH, "Hearing Access"),          # LE Audio hearing aids
    0x1856: (AUDIO, "Public Broadcast Announcement (Auracast)"),
    0x1857: (BEACON, "Electronic Shelf Label"),
    0x1858: (AUDIO, "Gaming Audio"),
    0x1860: (VEHICLE, "Tire Pressure Monitoring"),

    # Member UUIDs (registered to one company)
    0xFC25: (TRACKER, "Trackonomy"),
    0xFC2C: (CAMERA, "Verkada"),
    0xFC30: (CAMERA, "Insta360 (Arashi Vision)"),
    0xFC31: (VEHICLE, "Ford"),
    0xFC39: (AUDIO, "Harman"),
    0xFC3D: (TRACKER, "Reelables"),
    0xFC4A: (AUDIO, "Shokz"),
    0xFC55: (VEHICLE, "BYD"),
    0xFC58: (BEACON, "Minew"),
    0xFC69: (AUDIO, "Harman"),
    0xFC6A: (SPEAKER, "Sonos"),
    0xFC6B: (SPEAKER, "Sonos"),
    0xFC7E: (AUDIO, "Harman"),
    0xFC82: (WEARABLE, "Zwift"),
    0xFC83: (HEALTH, "iHealth"),
    0xFC86: (VEHICLE, "Samsara (fleet telematics)"),
    0xFC87: (VEHICLE, "Samsara (fleet telematics)"),
    0xFC8F: (AUDIO, "Bose"),
    0xFC90: (BEACON, "Wiliot"),
    0xFC98: (SMART, "Ruuvi"),
    0xFCA6: (TRACKER, "Hubble Network"),
    0xFCA7: (TRACKER, "Hubble Network"),
    0xFCA8: (HEALTH, "Medtronic"),
    0xFCA9: (HEALTH, "Medtronic"),
    0xFCB0: (VEHICLE, "Ford"),
    0xFCB4: (HEALTH, "Omron Healthcare"),
    0xFCB5: (HEALTH, "Omron Healthcare"),
    0xFCB6: (HEALTH, "Omron Healthcare"),
    0xFCB9: (SMART, "Lumi (Aqara)"),
    0xFCBF: (LOCK, "ASSA ABLOY"),
    0xFCC6: (BEACON, "Wiliot"),
    0xFCCD: (AUDIO, "Marshall"),
    0xFCD4: (HEALTH, "Omron Healthcare"),
    0xFCDF: (VEHICLE, "NIO"),
    0xFCE1: (AUDIO, "Sony"),
    0xFCE4: (VEHICLE, "Samsara (fleet telematics)"),
    0xFCE5: (VEHICLE, "Samsara (fleet telematics)"),
    0xFCF4: (LOCK, "Allegion (Schlage)"),
    0xFD03: (BEACON, "Quuppa"),
    0xFD20: (HEALTH, "GN Hearing"),
    0xFD23: (LOCK, "DOM Sicherheitstechnik"),
    0xFD25: (SMART, "Midea"),
    0xFD26: (HEALTH, "Novo Nordisk"),
    0xFD2A: (AUDIO, "Sony"),
    0xFD3A: (CAMERA, "Verkada"),
    0xFD3B: (CAMERA, "Verkada"),
    0xFD3D: (SMART, "SwitchBot (Woan)"),
    0xFD41: (SMART, "Amazon Lab126"),
    0xFD4D: (VEHICLE, "70mai"),
    0xFD4E: (VEHICLE, "70mai"),
    0xFD54: (SMART, "Haier"),
    0xFD56: (HEALTH, "ResMed"),
    0xFD57: (VEHICLE, "Volvo Cars"),
    0xFD58: (VEHICLE, "Volvo Cars"),
    0xFD5E: (LOCK, "Tapkey"),
    0xFD71: (HEALTH, "GN Hearing"),
    0xFD72: (GAMING, "Logitech"),
    0xFD75: (HEALTH, "Insulet (Omnipod)"),
    0xFD76: (HEALTH, "Insulet (Omnipod)"),
    0xFD77: (WEARABLE, "Withings"),
    0xFD78: (WEARABLE, "Withings"),
    0xFD79: (HEALTH, "Withings"),
    0xFD7A: (HEALTH, "Withings"),
    0xFD7B: (SMART, "Wyze"),
    0xFD81: (LOCK, "Sesame (CANDY HOUSE)"),
    0xFD82: (AUDIO, "Sony"),
    0xFD86: (HEALTH, "Abbott"),
    0xFD8A: (SMART, "Signify (Philips Hue)"),
    0xFD8E: (RADIO, "Motorola Solutions"),
    0xFD93: (VEHICLE, "BMW"),
    0xFDA3: (NETWORK, "Inseego (mobile hotspot)"),
    0xFDA4: (NETWORK, "Inseego (mobile hotspot)"),
    0xFDA8: (VEHICLE, "PSA (Peugeot Citroen)"),
    0xFDA9: (CAMERA, "Rhombus"),
    0xFDAF: (BEACON, "Wiliot"),
    0xFDB0: (WEARABLE, "Oura"),
    0xFDB1: (WEARABLE, "Oura"),
    0xFDC5: (VEHICLE, "Automatic Labs"),
    0xFDC6: (HEALTH, "Eli Lilly"),
    0xFDC7: (HEALTH, "Eli Lilly"),
    0xFDCA: (VEHICLE, "Fortin (remote start)"),
    0xFDCD: (SMART, "Qingping"),
    0xFDCE: (AUDIO, "Sennheiser"),
    0xFDD2: (AUDIO, "Bose"),
    0xFDDF: (AUDIO, "Harman"),
    0xFDE1: (VEHICLE, "Fortin (remote start)"),
    0xFDE3: (HEALTH, "Abbott Diabetes Care"),
    0xFDF6: (AUDIO, "AIAIAI"),
    0xFDFA: (HEALTH, "Tandem Diabetes Care"),
    0xFE00: (SMART, "Amazon"),
    0xFE04: (RADIO, "Motorola Solutions"),
    0xFE07: (SPEAKER, "Sonos"),
    0xFE0F: (SMART, "Signify (Philips Hue)"),
    0xFE15: (SMART, "Amazon"),
    0xFE1F: (WATCH, "Garmin"),
    0xFE21: (AUDIO, "Bose"),
    0xFE22: (HEALTH, "Zoll Medical"),
    0xFE23: (HEALTH, "Zoll Medical"),
    0xFE24: (LOCK, "August"),
    0xFE30: (VEHICLE, "Volkswagen"),
    0xFE31: (VEHICLE, "Volkswagen"),
    0xFE3D: (HEALTH, "BD Medical"),
    0xFE3E: (HEALTH, "BD Medical"),
    0xFE47: (VEHICLE, "General Motors"),
    0xFE48: (VEHICLE, "General Motors"),
    0xFE4A: (HEALTH, "Omron Healthcare"),
    0xFE4B: (SMART, "Signify (Philips Hue)"),
    0xFE4C: (VEHICLE, "Volkswagen"),
    0xFE54: (WEARABLE, "Motiv"),
    0xFE61: (GAMING, "Logitech"),
    0xFE6A: (BEACON, "Kontakt.io"),
    0xFE72: (HEALTH, "Abbott Medical"),
    0xFE73: (HEALTH, "Abbott Medical"),
    0xFE7A: (AUDIO, "Bragi"),
    0xFE81: (HEALTH, "Medtronic"),
    0xFE82: (HEALTH, "Medtronic"),
    0xFE83: (BEACON, "Blue Bite"),
    0xFE87: (SMART, "Yeelight (Yeelink)"),
    0xFE88: (LOCK, "SALTO"),
    0xFE96: (VEHICLE, "Tesla"),
    0xFE97: (VEHICLE, "Tesla"),
    0xFE9A: (BEACON, "Estimote"),
    0xFE9B: (VEHICLE, "Samsara (fleet telematics)"),
    0xFEA5: (CAMERA, "GoPro"),
    0xFEA6: (CAMERA, "GoPro"),
    0xFEAF: (SMART, "Nest"),
    0xFEB0: (SMART, "Nest"),
    0xFEBC: (HEALTH, "Dexcom"),
    0xFED5: (AUDIO, "Plantronics"),
    0xFED9: (WATCH, "Pebble"),
    0xFEDC: (WEARABLE, "Jawbone"),
    0xFEDD: (WEARABLE, "Jawbone"),
    0xFEE1: (WEARABLE, "Huami (Amazfit)"),
    0xFEEF: (WEARABLE, "Polar"),
    0xFEFC: (BEACON, "Gimbal"),
    0xFEFD: (BEACON, "Gimbal"),
    0xFEFE: (HEALTH, "GN Hearing"),
    0xFEFF: (AUDIO, "GN Netcom (Jabra)"),
}

# Company identifier (manufacturer data key) -> type. Checked against
# company_identifiers.yaml; the registry name is in the comment.
SIG_COMPANY_TYPES: dict[int, str] = {
    0x0043: VEHICLE,   # PARROT AUTOMOTIVE SAS (car kits)
    0x0055: AUDIO,     # Plantronics, Inc.
    0x0057: AUDIO,     # Harman International Industries, Inc.
    0x0068: VEHICLE,   # General Motors
    0x0089: HEALTH,    # GN Hearing A/S
    0x008A: WEARABLE,  # Jawbone
    0x008C: BEACON,    # Gimbal Inc.
    0x009E: AUDIO,     # Bose Corporation
    0x009F: WATCH,     # Suunto Oy
    0x00BA: HEALTH,    # Starkey Hearing Technologies
    0x00C7: BEACON,    # Quuppa Oy.
    0x00CC: AUDIO,     # Beats Electronics
    0x00D0: HEALTH,    # Dexcom, Inc.
    0x00D1: WEARABLE,  # Polar Electro Europe B.V.
    0x0118: BEACON,    # Radius Networks, Inc.
    0x0157: WEARABLE,  # Anhui Huami Information Technology Co., Ltd.
    0x015D: BEACON,    # Estimote, Inc.
    0x0164: SMART,     # Qingdao Yeelink Information Technology Co., Ltd.
    0x01B5: SMART,     # Nest Labs Inc.
    0x01DA: GAMING,    # Logitech International SA
    0x01F9: HEALTH,    # Medtronic Inc.
    0x01FC: WEARABLE,  # Wahoo Fitness, LLC
    0x01FD: BEACON,    # Kontakt Micro-Location Sp. z o.o.
    0x020E: HEALTH,    # Omron Healthcare Co., LTD
    0x022B: VEHICLE,   # Tesla, Inc.
    0x0241: AUDIO,     # Bragi GmbH
    0x0243: HEALTH,    # Masimo Corp
    0x0275: VEHICLE,   # Geotab (fleet telematics)
    0x0293: BEACON,    # Blue Bite
    0x02B2: WEARABLE,  # Oura Health Oy
    0x02D5: HEALTH,    # OMRON Corporation
    0x02E1: SMART,     # Victron Energy BV
    0x02F2: CAMERA,    # GoPro, Inc.
    0x0304: WEARABLE,  # Oura Health Ltd
    0x0309: AUDIO,     # Dolby Labs
    0x0360: HEALTH,    # Insulet Corporation
    0x036F: WEARABLE,  # Motiv, Inc.
    0x038D: HEALTH,    # Resmed Ltd
    0x03BB: HEALTH,    # Abbott
    0x03C5: HEALTH,    # Abbott Medical
    0x03FF: HEALTH,    # Withings
    0x048E: HEALTH,    # Companion Medical, Inc. (InPen)
    0x0494: AUDIO,     # SENNHEISER electronic GmbH & Co. KG
    0x0499: SMART,     # Ruuvi Innovations Ltd.
    0x04DE: SMART,     # Lutron Electronics Co., Inc.
    0x04EC: RADIO,     # Motorola Solutions
    0x059D: HEALTH,    # Tandem Diabetes Care
    0x0600: SMART,     # iRobot Corporation
    0x060F: SMART,     # Signify Netherlands B.V.
    0x0639: BEACON,    # Shenzhen Minew Technologies Co., Ltd.
    0x065A: AUDIO,     # Marshall Group AB
    0x067C: TRACKER,   # Tile, Inc.
    0x06B1: SMART,     # SimpliSafe, Inc.
    0x06C1: SMART,     # Alarm.com Holdings, Inc
    0x06D5: SMART,     # Sensirion AG
    0x075D: CAMERA,    # RHOMBUS SYSTEMS, INC.
    0x07C9: AUDIO,     # Skullcandy, Inc.
    0x07D0: SMART,     # Hangzhou Tuya Information Technology Co., Ltd
    0x07D6: SMART,     # ecobee Inc.
    0x0870: SMART,     # Wyze Labs, Inc (cameras, but also locks and scales)
    0x08C0: BEACON,    # Accent Advanced Systems SLU
    0x08C3: TRACKER,   # CHIPOLO d.o.o.
    0x0941: VEHICLE,   # Rivian Automotive, LLC
    0x094A: WEARABLE,  # Zwift, Inc.
    0x094F: NETWORK,   # Mikrotikls (MikroTik)
    0x0A12: SMART,     # Dyson Technology Limited
    0x0B01: SMART,     # RESIDEO TECHNOLOGIES, INC.
    0x0B27: SMART,     # Lumi United Technology Co., Ltd (Aqara)
    0x0B48: VEHICLE,   # NIO USA, Inc.
    0x0BA9: SMART,     # Allterco Robotics ltd (Shelly)
    0x0C19: CAMERA,    # Arlo Technologies, Inc.
    0x0CAC: AUDIO,     # Shenzhen Shokz Co.,Ltd.
    0x0CC2: AUDIO,     # Anker Innovations Limited
    0x0CC4: LOCK,      # ABUS August Bremicker Soehne KG
    0x0D10: RADIO,     # JVC KENWOOD Corporation
    0x0D5B: CAMERA,    # Axis Communications AB
    0x0DE8: SMART,     # Vivint, Inc.
    0x0E25: CAMERA,    # Hangzhou Hikvision Digital Technology Co., Ltd.
    0x0E7B: WEARABLE,  # Circular (smart ring)
    0x0E9F: HEALTH,    # Owlet Baby Care Inc.
    0x0EDE: VEHICLE,   # Sony Honda Mobility Inc.
    0x10D7: CAMERA,    # Arashi Vision Inc. (Insta360)
    0x112B: GLASSES,   # IXI Eyewear Oy
}


def _short(uuid) -> Optional[int]:
    """16-bit value of a SIG-base UUID string, else None."""
    s = str(uuid).lower().replace("-", "")
    if len(s) == 4:
        try:
            return int(s, 16)
        except ValueError:
            return None
    if len(s) == 32 and s.startswith("0000") and s.endswith("00001000800000805f9b34fb"):
        return int(s[4:8], 16)
    return None


def uuid_type(uuids) -> Optional[str]:
    """Type for the first listed SIG UUID we know, else None."""
    for u in uuids or ():
        hit = SIG_UUID_TYPES.get(_short(u))
        if hit:
            return hit[0]
    return None


def uuid_names(uuids) -> list[str]:
    names = []
    for u in uuids or ():
        hit = SIG_UUID_TYPES.get(_short(u))
        if hit and hit[1] not in names:
            names.append(hit[1])
    return names


def company_type(manufacturer_data) -> Optional[str]:
    for cid in manufacturer_data or ():
        t = SIG_COMPANY_TYPES.get(cid) if isinstance(cid, int) else None
        if t:
            return t
    return None
