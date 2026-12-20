"""Fieldwatch 1.2.3-1.2.7, catalogs 119-170 (review 2026-12-20)."""

import struct
import unittest

from bluewatch import classifier as c
from bluewatch import sensordecode, wifi


def classify(**kw):
    return c.classify_device(kw.pop("vendor", None), **kw)


def beacon(ssid: str, ies=None) -> wifi.Frame:
    return wifi.Frame(subtype=wifi.SUBTYPE_BEACON, addr1="FF:FF:FF:FF:FF:FF", addr2="12:34:56:00:00:01",
                      addr3="12:34:56:00:00:01", channel=6, ssid=ssid, security="protected",
                      ies=[(0, ssid.encode())] + (ies or []))


def hit(ssid: str, ies=None):
    return wifi.WifiWatch().feed(beacon(ssid, ies), 0)[0]


def wifi_type(ssid: str):
    h = hit(ssid)
    return c.classify_wifi(h.tags) if h else None


def tpms(first=0x80, kpa=230, temp=21.5, battery=88, alarm=0) -> bytes:
    return bytes([first, 0xEA, 0xCA, 0x11, 0x22, 0x33]) + struct.pack("<Ii", kpa * 1000, int(temp * 100)) + bytes([battery, alarm])


class CatalogBleTest(unittest.TestCase):
    def test_names(self):
        cases = {
            "OBD_ANCEL_1": c.TYPE_VEHICLE, "NBScooter1234": c.TYPE_VEHICLE, "MQFOB": c.TYPE_VEHICLE,
            "HomeLink Mirror": c.TYPE_VEHICLE, "SRAM AXS1234": c.TYPE_VEHICLE,
            "Anker SOLIX C1000": c.TYPE_SMART_HOME, "CC-RT-BLE": c.TYPE_SMART_HOME, "Hue color lamp 1": c.TYPE_SMART_HOME,
            "SBHT-003C": c.TYPE_SMART_HOME, "Oral-B Toothbrush": c.TYPE_SMART_HOME, "Triones-A1": c.TYPE_SMART_HOME,
            "Jabra Evolve2 65": c.TYPE_HEADPHONES, "SOUNDPEATS Air5 Pro+": c.TYPE_HEADPHONES,
            "STANMORE III [LE]": c.TYPE_SPEAKER, "ACTON II": c.TYPE_SPEAKER, "YamahaAV RX": c.TYPE_SPEAKER,
            "EOSR50V_123456": c.TYPE_CAMERA, "L-Phonak hearing aid": c.TYPE_HEALTH, "COROS PACE 3": c.TYPE_WEARABLE,
            "Movesense 1234": c.TYPE_WEARABLE, "T8502_12": c.TYPE_LOCK, "Fi-FC12": c.TYPE_TRACKER,
            "Uber Beacon": c.TYPE_BEACON, "TSP100IV": c.TYPE_PRINTER,
        }
        for name, want in cases.items():
            with self.subTest(name=name):
                self.assertEqual(classify(name=name), want)
        for name in ("FIXD 2", "Shell", "ACTON", "Uber Beacon 2"):
            with self.subTest(name=name):
                self.assertNotIn(classify(name=name), (c.TYPE_VEHICLE, c.TYPE_SMART_HOME, c.TYPE_SPEAKER, c.TYPE_BEACON))

    def test_company_ids_and_uuids(self):
        for cid, want in {0x0334: c.TYPE_SMART_HOME, 0x0157: c.TYPE_WATCH, 0x080B: c.TYPE_SMART_HOME,
                          0x089A: c.TYPE_BEACON, 0x01E0: c.TYPE_HEALTH, 0x055A: c.TYPE_LOCK}.items():
            with self.subTest(cid=hex(cid)):
                self.assertEqual(classify(manufacturer_data={cid: b"\x01\x02"}), want)
        for uuid, want in {"00001854-0000-1000-8000-00805f9b34fb": c.TYPE_HEALTH,
                           "0000fe0f-0000-1000-8000-00805f9b34fb": c.TYPE_SMART_HOME,
                           "00001827-0000-1000-8000-00805f9b34fb": c.TYPE_SMART_HOME}.items():
            with self.subTest(uuid=uuid):
                self.assertEqual(classify(service_uuids=[uuid]), want)

    def test_tpms(self):
        self.assertEqual(classify(manufacturer_data={0x0100: tpms()}), c.TYPE_VEHICLE)
        self.assertNotEqual(classify(manufacturer_data={0x0100: b"\x80\x00\x00" + tpms()[3:]}), c.TYPE_VEHICLE)
        block = sensordecode.decode_tpms(tpms(0x81, 240, 18.25, 77, 1))
        rows = dict(block["rows"])
        self.assertEqual(rows["Wheel"], "2")
        self.assertEqual(rows["Pressure"], "240 kPa (2.40 bar)")
        self.assertEqual(rows["Temperature"], "18.2 °C")
        self.assertEqual(rows["Battery"], "77 %")
        self.assertIn("leak", rows["Alarm"])
        self.assertIsNone(sensordecode.decode_tpms(tpms(kpa=5000)))

    def test_battery_service(self):
        sd = {0x180F: b"\x40"}
        out = sensordecode.decode_sensors({}, lambda u: sd.get(u), None)
        self.assertEqual(dict(out[0]["rows"])["Battery"], "64 %")
        self.assertEqual(sensordecode.decode_sensors({}, lambda u: {0x180F: b"\xff"}.get(u), None), [])


class CatalogWifiTest(unittest.TestCase):
    def test_ssids(self):
        cases = {
            "Kasa_Cam_12": c.TYPE_CAMERA, "BLINK-1A2B": c.TYPE_CAMERA, "VIGI_IPC_1": c.TYPE_CAMERA,
            "VANTRUE_N4": c.TYPE_VEHICLE, "DIRECT-Nexar(5G)-1": c.TYPE_VEHICLE,
            "Canon_ij_1A2B": c.TYPE_PRINTER, "DIRECT-ABMFC-L2710DW": c.TYPE_PRINTER,
            "DIRECT-12DESKTOP-ABC1234": c.TYPE_COMPUTER, "Twinkly_ABC123": c.TYPE_SMART_HOME,
            "WiZConfig_1A2B": c.TYPE_SMART_HOME, "RUT955_1A2B": c.TYPE_NETWORK, "GlocalMe_1": c.TYPE_NETWORK,
        }
        for ssid, want in cases.items():
            with self.subTest(ssid=ssid):
                self.assertEqual(wifi_type(ssid), want)
        for ssid in ("Ruter", "Ruter WiFi", "Dash-home1", "BLINK", "Rutger_1234"):
            with self.subTest(ssid=ssid):
                self.assertIsNone(wifi_type(ssid))

    def test_beacon_details(self):
        wps = b"\x00\x50\xf2\x04" + b"\x10\x21\x00\x04ASUS" + b"\x10\x23\x00\x06RT-AX8" + b"\x10\x11\x00\x04Home"
        load = (11, struct.pack("<HBH", 7, 51, 0))
        mapie = (wifi.IE_VENDOR, b"\x50\x6f\x9a\x1b" + b"\x06\x01\x60")
        rnr = (wifi.IE_RNR, struct.pack("<HBB", (12 << 8) | 0, 128, 36) + b"\x00" * 12)
        h = hit("Kasa_Cam_12", [(wifi.IE_VENDOR, wps), load, mapie, rnr])
        self.assertEqual(h.state["maker"], "ASUS")
        self.assertEqual(h.state["model"], "RT-AX8")
        self.assertEqual(h.state["device_name"], "Home")
        self.assertEqual(h.state["clients"], 7)
        self.assertEqual(h.state["channel_load"], "20 %")
        self.assertEqual(h.state["mesh"], "backhaul and fronthaul")
        self.assertEqual(h.state["other_radios"], "channel 36")


if __name__ == "__main__":
    unittest.main()
