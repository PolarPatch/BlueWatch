"""Live readings from BLE sensors that put them in their advertisements:
thermometers, air quality meters, plant sensors, a toothbrush and a beer
hydrometer. Heard, never asked for: nothing connects to the sensor.

The device list comes from the Theengs decoder's model list (as packed on
the Scrying Glass CYD SD card). Theengs' own decoders are GPL-3.0 and are not
used; every layout here is written from the maker's own published format or
the open-source firmware that defines it:

    Ruuvi RAWv1/RAWv2        docs.ruuvi.com (data formats 3 and 5)
    ATC1441 / pvvx firmware  github.com/atc1441 and github.com/pvvx (custom format)
    Xiaomi MiBeacon          the open MiBeacon object list (unencrypted objects only)
    Govee H5074/H5075/H5179  the Govee advertisement layout used by Home Assistant's govee-ble
    Qingping                 the FDCD service-data TLVs (Qingping's own docs)
    SwitchBot                github.com/OpenWonderLabs/SwitchBotAPI-BLE
    Inkbird IBS-TH, ThermoPro TP35x, Aranet4, Oral-B, Tilt: their public layouts
    Aftermarket BLE tyre sensors  the "TPMS" valve caps (manufacturer 0x0100,
                             address 80/81/82/83:EA:CA), layout as in the
                             MIT tpms_ble decoder; seen in Fieldwatch's catalog
    Battery Service          SIG service data 0x180F: one byte, percent

Encrypted payloads (Victron, encrypted BTHome/MiBeacon, BM2/BM6) are left
alone. Each decoder returns an advdecode block (kind "sensor").
"""

from __future__ import annotations

import re
import struct
from typing import Optional

SENSOR_KIND = "sensor"

COMPANY_ID_RUUVI = 0x0499
COMPANY_ID_ARANET = 0x0702      # SAF Tehnika
COMPANY_ID_SWITCHBOT = 0x0969   # Woan Technology
COMPANY_ID_PG = 0x00DC          # Procter & Gamble (Oral-B)
GOVEE_KEY = 0xEC88              # not a SIG id: Govee's own marker
GOVEE_H5179_KEY = 0x8801


def _block(title: str, rows: list, chip: Optional[str] = None, model: Optional[str] = None) -> dict:
    block = {"kind": SENSOR_KIND, "title": title, "rows": [[str(k), str(v)] for k, v in rows if v is not None]}
    if chip:
        block["chip"] = chip
        block["alert"] = False
    if model:
        block["model"] = model
    return block


def _c(v: Optional[float]) -> Optional[str]:
    return None if v is None else f"{v:.1f} °C"


def _pct(v: Optional[float]) -> Optional[str]:
    return None if v is None else f"{v:.0f} %"


def _chip(temp=None, hum=None, extra: Optional[str] = None) -> Optional[str]:
    parts = []
    if temp is not None:
        parts.append(f"{temp:.1f} °C")
    if hum is not None:
        parts.append(f"{hum:.0f} %")
    if extra:
        parts.append(extra)
    return " · ".join(parts) or None


def _sane(temp=None, hum=None) -> bool:
    return (temp is None or -60 <= temp <= 100) and (hum is None or 0 <= hum <= 100)


def _climate(title, temp, hum, battery=None, volt=None, model=None, more=None) -> Optional[dict]:
    if not _sane(temp, hum):
        return None
    rows = [["Temperature", _c(temp)], ["Humidity", _pct(hum)]] + (more or [])
    if battery is not None:
        rows.append(["Battery", _pct(battery)])
    if volt is not None:
        rows.append(["Battery voltage", f"{volt:.2f} V"])
    return _block(title, rows, _chip(temp, hum), model)


# --- Ruuvi (manufacturer 0x0499) ---------------------------------------------

def decode_ruuvi(p: Optional[bytes]) -> Optional[dict]:
    if not p:
        return None
    if p[0] == 5 and len(p) >= 18:
        t, h, pr, ax, ay, az, power, moves, seq = struct.unpack(">hHHhhhHBH", p[1:18])
        temp = None if t == -32768 else t * 0.005
        hum = None if h == 0xFFFF else h * 0.0025
        press = None if pr == 0xFFFF else (pr + 50000) / 100
        volt = None if (power >> 5) == 0x7FF else ((power >> 5) + 1600) / 1000
        if not _sane(temp, hum):
            return None
        rows = [["Temperature", _c(temp)], ["Humidity", _pct(hum)],
                ["Pressure", f"{press:.1f} hPa" if press else None],
                ["Battery voltage", f"{volt:.2f} V" if volt else None],
                ["Movements", None if moves == 0xFF else moves]]
        return _block("Ruuvi tag", rows, _chip(temp, hum), "RuuviTag")
    if p[0] == 3 and len(p) >= 14:
        hum = p[1] * 0.5
        temp = (p[2] & 0x7F) + p[3] / 100
        if p[2] & 0x80:
            temp = -temp
        press = (struct.unpack(">H", p[4:6])[0] + 50000) / 100
        volt = struct.unpack(">H", p[12:14])[0] / 1000
        if not _sane(temp, hum):
            return None
        return _block("Ruuvi tag", [["Temperature", _c(temp)], ["Humidity", _pct(hum)],
                                    ["Pressure", f"{press:.1f} hPa"], ["Battery voltage", f"{volt:.2f} V"]],
                      _chip(temp, hum), "RuuviTag")
    return None


# --- Xiaomi thermometers on ATC1441 / pvvx firmware (service data 0x181A) ---

def decode_atc(p: Optional[bytes]) -> Optional[dict]:
    if not p:
        return None
    if len(p) in (15, 16):          # pvvx custom format, little-endian
        t, h, mv, batt = struct.unpack("<hHHB", p[6:13])
        return _climate("Thermometer (pvvx firmware)", t / 100, h / 100, batt, mv / 1000, "Xiaomi LYWSD03MMC (custom firmware)")
    if len(p) == 13:                # ATC1441 format, big-endian
        t, = struct.unpack(">h", p[6:8])
        mv, = struct.unpack(">H", p[10:12])
        return _climate("Thermometer (ATC firmware)", t / 10, p[8], p[9], mv / 1000, "Xiaomi LYWSD03MMC (custom firmware)")
    return None


# --- Xiaomi MiBeacon (service data 0xFE95), unencrypted objects -----------------

_MIBEACON_PRODUCTS = {
    0x0098: "MiFlora plant sensor", 0x01AA: "Mijia thermometer (MJ_HT_V1)", 0x045B: "Mijia clock (LYWSD02)",
    0x055B: "Mijia thermometer (LYWSD03MMC)", 0x0347: "Qingping thermometer (CGG1)", 0x0576: "Qingping thermometer (CGD1)",
    0x03BC: "Grow care garden (MiFlora pot)", 0x015D: "Smart kettle", 0x0153: "Yeelight remote",
}


def decode_mibeacon(p: Optional[bytes]) -> Optional[dict]:
    if not p or len(p) < 5:
        return None
    ctrl, product = struct.unpack("<HH", p[0:4])
    if ctrl & 0x0008 or not ctrl & 0x0040:     # encrypted, or no object in this packet
        return None
    i = 5
    if ctrl & 0x0010:
        i += 6
    if ctrl & 0x0020:
        if i >= len(p):
            return None
        cap = p[i]
        i += 1
        if cap & 0x20:
            i += 2
    temp = hum = None
    rows: list = []
    while i + 3 <= len(p):
        oid, n = struct.unpack("<H", p[i:i + 2])[0], p[i + 2]
        v = p[i + 3:i + 3 + n]
        i += 3 + n
        if len(v) < n:
            break
        if oid == 0x1004 and n == 2:
            temp = struct.unpack("<h", v)[0] / 10
        elif oid == 0x1006 and n == 2:
            hum = struct.unpack("<H", v)[0] / 10
        elif oid == 0x100D and n == 4:
            t, h = struct.unpack("<hH", v)
            temp, hum = t / 10, h / 10
        elif oid == 0x100A and n >= 1:
            rows.append(["Battery", _pct(v[0])])
        elif oid == 0x1007 and n == 3:
            rows.append(["Light", f"{int.from_bytes(v, 'little')} lx"])
        elif oid == 0x1008 and n == 1:
            rows.append(["Soil moisture", _pct(v[0])])
        elif oid == 0x1009 and n == 2:
            rows.append(["Soil fertility", f"{struct.unpack('<H', v)[0]} µS/cm"])
        elif oid == 0x1010 and n == 2:
            rows.append(["Formaldehyde", f"{struct.unpack('<H', v)[0] / 100:.2f} mg/m³"])
    if temp is None and hum is None and not rows:
        return None
    if not _sane(temp, hum):
        return None
    name = _MIBEACON_PRODUCTS.get(product)
    out = [["Temperature", _c(temp)], ["Humidity", _pct(hum)]] + rows + [["Product id", f"0x{product:04X}"]]
    extra = next((r[1] for r in rows if r[0] == "Soil moisture"), None)
    return _block(name or "Xiaomi sensor", out, _chip(temp, hum, f"soil {extra}" if extra else None), name)


# --- Govee -----------------------------------------------------------------------

def _govee_packed(b: bytes):
    v = int.from_bytes(b[0:3], "big")
    neg = bool(v & 0x800000)
    v &= 0x7FFFFF
    temp = (v // 1000) / 10
    return (-temp if neg else temp), (v % 1000) / 10


def decode_govee(mfg: dict, name: Optional[str]) -> Optional[dict]:
    p = mfg.get(GOVEE_KEY)
    if p is not None:
        p = bytes(p)
        if len(p) == 9 and p[0] == 0x00:            # H5074
            t, h = struct.unpack("<hH", p[1:5])
            return _climate("Govee thermometer", t / 100, h / 100, p[5], model="Govee H5074")
        if len(p) in (6, 7) and p[0] == 0x00:       # H5072/H5075/H5101/H5102/H5174/H5177
            temp, hum = _govee_packed(p[1:4])
            return _climate("Govee thermometer", temp, hum, p[4] & 0x7F, model="Govee H507x/H51xx")
    p = mfg.get(GOVEE_H5179_KEY)
    if p is not None and len(p) >= 9:
        p = bytes(p)
        t, h = struct.unpack("<hH", p[4:8])
        return _climate("Govee thermometer", t / 100, h / 100, p[8], model="Govee H5179")
    p = mfg.get(0x0001)
    if p is not None and name and re.match(r"^(GVH51|Govee_H51)", name) and len(p) >= 6:
        p = bytes(p)
        temp, hum = _govee_packed(p[2:5])
        return _climate("Govee thermometer", temp, hum, p[5] & 0x7F, model="Govee H51xx")
    return None


# --- Qingping (service data 0xFDCD) --------------------------------------------

def decode_qingping(p: Optional[bytes]) -> Optional[dict]:
    if not p or len(p) < 10:
        return None
    i, temp, hum, rows = 8, None, None, []
    while i + 2 <= len(p):
        t, n = p[i], p[i + 1]
        v = p[i + 2:i + 2 + n]
        i += 2 + n
        if len(v) < n:
            break
        if t == 0x01 and n == 4:
            a, b = struct.unpack("<hH", v)
            temp, hum = a / 10, b / 10
        elif t == 0x02 and n == 1:
            rows.append(["Battery", _pct(v[0])])
        elif t == 0x07 and n == 2:
            rows.append(["Pressure", f"{struct.unpack('<H', v)[0] / 10:.1f} hPa"])
        elif t == 0x12 and n == 4:
            pm25, pm10 = struct.unpack("<HH", v)
            rows += [["PM2.5", f"{pm25} µg/m³"], ["PM10", f"{pm10} µg/m³"]]
        elif t == 0x13 and n == 2:
            rows.append(["CO2", f"{struct.unpack('<H', v)[0]} ppm"])
    if temp is None and not rows:
        return None
    if not _sane(temp, hum):
        return None
    co2 = next((r[1] for r in rows if r[0] == "CO2"), None)
    return _block("Qingping sensor", [["Temperature", _c(temp)], ["Humidity", _pct(hum)]] + rows,
                  _chip(temp, hum, co2), "Qingping")


# --- SwitchBot (service data 0xFD3D / 0x0D00, manufacturer 0x0969) ------------

def _switchbot_temp(dec: int, whole: int) -> float:
    t = (whole & 0x7F) + (dec & 0x0F) / 10
    return t if whole & 0x80 else -t


def decode_switchbot(sd: Optional[bytes], mfg: Optional[bytes]) -> Optional[dict]:
    if not sd or len(sd) < 3:
        return None
    kind = sd[0] & 0x7F
    battery = sd[2] & 0x7F
    if kind in (0x54, 0x69) and len(sd) >= 6:                 # 'T' Meter, 'i' Meter Plus
        return _climate("SwitchBot meter", _switchbot_temp(sd[3], sd[4]), sd[5] & 0x7F, battery, model="SwitchBot Meter")
    if kind in (0x77, 0x34) and mfg and len(mfg) >= 11:       # 'w' Outdoor Meter, '4' Meter Pro
        return _climate("SwitchBot meter", _switchbot_temp(mfg[8], mfg[9]), mfg[10] & 0x7F, battery,
                        model="SwitchBot Outdoor Meter" if kind == 0x77 else "SwitchBot Meter Pro")
    if kind == 0x64:                                            # 'd' Contact Sensor
        return _block("SwitchBot contact sensor", [["Battery", _pct(battery)]], None, "SwitchBot Contact Sensor")
    if kind == 0x73:                                            # 's' Motion Sensor
        return _block("SwitchBot motion sensor", [["Battery", _pct(battery)]], None, "SwitchBot Motion Sensor")
    return None


# --- Inkbird IBS-TH and ThermoPro TP35x (the "company id" is the reading) ------

def decode_inkbird(mfg: dict, name: Optional[str]) -> Optional[dict]:
    if not name or name not in ("sps", "tps") or len(mfg) != 1:
        return None
    key, p = next(iter(mfg.items()))
    p = bytes(p)
    if len(p) < 7:
        return None
    temp = struct.unpack("<h", key.to_bytes(2, "little"))[0] / 100
    hum = struct.unpack("<H", p[0:2])[0] / 100
    return _climate("Inkbird thermometer", temp, hum if name == "sps" else None, p[5],
                    model="Inkbird IBS-TH1" if name == "sps" else "Inkbird IBS-TH2")


def decode_thermopro(mfg: dict, name: Optional[str]) -> Optional[dict]:
    if not name or not re.match(r"^TP3[5-9]\d", name):
        return None
    for key, p in mfg.items():
        if key & 0xFF != 0xC2:
            continue
        data = key.to_bytes(2, "little") + bytes(p)
        if len(data) < 4:
            continue
        temp = struct.unpack("<h", data[1:3])[0] / 10
        return _climate("ThermoPro thermometer", temp, data[3], model=f"ThermoPro {name.split()[0][:6]}")
    return None


# --- Aranet4 (manufacturer 0x0702, with "Smart home integrations" on) -------------

_ARANET_STATUS = {1: "green", 2: "yellow", 3: "red"}


def decode_aranet4(p: Optional[bytes], name: Optional[str]) -> Optional[dict]:
    if not p or not name or not name.startswith("Aranet4") or len(p) < 21:
        return None
    co2, t, pr, hum, batt, status, interval, ago = struct.unpack("<HHHBBBHH", p[8:21])
    temp = t / 20
    if not 0 < co2 < 10000 or not _sane(temp, hum):
        return None
    return _block("Aranet4 air quality", [
        ["CO2", f"{co2} ppm ({_ARANET_STATUS.get(status, '?')})"], ["Temperature", _c(temp)], ["Humidity", _pct(hum)],
        ["Pressure", f"{pr / 10:.1f} hPa"], ["Battery", _pct(batt)], ["Measured", f"every {interval} s, {ago} s ago"]],
        _chip(temp, hum, f"{co2} ppm"), "Aranet4")


# --- Oral-B (manufacturer 0x00DC) ---------------------------------------------------

_ORALB_STATE = {1: "starting", 2: "idle", 3: "brushing", 4: "charging", 5: "setup", 6: "flight menu",
                8: "selection menu", 9: "off", 115: "sleeping", 116: "transport mode"}


def decode_oralb(p: Optional[bytes]) -> Optional[dict]:
    if not p or len(p) < 9:
        return None
    state = _ORALB_STATE.get(p[3])
    if state is None:
        return None
    rows = [["State", state], ["Brushing time", f"{p[5]}:{p[6]:02d}"]]
    return _block("Oral-B toothbrush", rows, state if state == "brushing" else None, "Oral-B")


# --- Aftermarket BLE tyre sensors (manufacturer 0x0100) ------------------------

COMPANY_ID_TPMS = 0x0100
_TPMS_WHEEL = {0x80: "1", 0x81: "2", 0x82: "3", 0x83: "4"}


def decode_tpms(p: Optional[bytes]) -> Optional[dict]:
    """Valve-cap tyre sensors: sensor address (6), pressure in Pa (uint32
    LE), temperature in 0.01 °C (int32 LE), battery %, alarm flags."""
    if not p or len(p) < 16 or p[1:3] != b"\xea\xca" or p[0] not in _TPMS_WHEEL:
        return None
    pa, centi = struct.unpack_from("<Ii", p, 6)
    battery, alarm = p[14], p[15]
    kpa, temp = pa / 1000, centi / 100
    if not (0 <= kpa <= 1000 and -40 <= temp <= 125 and battery <= 100):
        return None
    rows = [["Wheel", _TPMS_WHEEL[p[0]]], ["Pressure", f"{kpa:.0f} kPa ({kpa / 100:.2f} bar)"],
            ["Temperature", _c(temp)], ["Battery", _pct(battery)]]
    if alarm:
        rows.append(["Alarm", "pressure leak" if alarm & 0x01 else f"flags 0x{alarm:02x}"])
    return _block("Tyre pressure sensor", rows, f"{kpa / 100:.1f} bar", "BLE TPMS")


# --- Battery Service (SIG service data 0x180F) --------------------------------------

def decode_battery_service(p: Optional[bytes]) -> Optional[dict]:
    if not p or len(p) != 1 or p[0] > 100:
        return None
    return _block("Battery", [["Battery", _pct(p[0])]])


# --- Tilt hydrometer (Apple iBeacon) --------------------------------------------------

_TILT_COLOURS = {0x10: "Red", 0x20: "Green", 0x30: "Black", 0x40: "Purple", 0x50: "Orange",
                 0x60: "Blue", 0x70: "Yellow", 0x80: "Pink"}
_TILT_UUID_TAIL = bytes.fromhex("c5b14b44b5121370f02d74de")


def decode_tilt(value: bytes) -> Optional[dict]:
    """value: the iBeacon TLV body (UUID 16, major 2, minor 2, tx 1)."""
    if len(value) < 20 or value[0] != 0xA4 or value[1] != 0x95 or value[2] != 0xBB or value[4:16] != _TILT_UUID_TAIL:
        return None
    colour = _TILT_COLOURS.get(value[3])
    major, minor = struct.unpack(">HH", value[16:20])
    temp = (major - 32) * 5 / 9
    sg = minor / 1000 if minor < 5000 else minor / 10000     # Tilt Pro sends 4 decimals
    return _block(f"Tilt hydrometer ({colour or '?'})", [["Temperature", _c(temp)], ["Gravity", f"{sg:.3f}"]],
                  f"SG {sg:.3f} · {temp:.1f} °C", "Tilt")


def decode_sensors(mfg: dict, service_data_bytes, name: Optional[str]) -> list[dict]:
    """Every sensor block this advertisement carries. service_data_bytes is
    advdecode.service_bytes bound to the advert's service data."""
    out = []

    def add(b):
        if b:
            out.append(b)

    if COMPANY_ID_RUUVI in mfg:
        add(decode_ruuvi(bytes(mfg[COMPANY_ID_RUUVI])))
    add(decode_atc(service_data_bytes(0x181A)))
    add(decode_mibeacon(service_data_bytes(0xFE95)))
    add(decode_qingping(service_data_bytes(0xFDCD)))
    sb = service_data_bytes(0xFD3D) or service_data_bytes(0x0D00)
    if sb:
        add(decode_switchbot(sb, bytes(mfg[COMPANY_ID_SWITCHBOT]) if COMPANY_ID_SWITCHBOT in mfg else None))
    add(decode_govee(mfg, name))
    add(decode_inkbird(mfg, name))
    add(decode_thermopro(mfg, name))
    if COMPANY_ID_ARANET in mfg:
        add(decode_aranet4(bytes(mfg[COMPANY_ID_ARANET]), name))
    if COMPANY_ID_PG in mfg:
        add(decode_oralb(bytes(mfg[COMPANY_ID_PG])))
    if COMPANY_ID_TPMS in mfg:
        add(decode_tpms(bytes(mfg[COMPANY_ID_TPMS])))
    if not out:   # only when no maker format already gave the battery
        add(decode_battery_service(service_data_bytes(0x180F)))
    return out
