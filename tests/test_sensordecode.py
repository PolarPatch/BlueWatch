"""BLE sensor decoders (sensordecode.py), with adverts built from each format."""

import struct
import unittest

from bluewatch import advdecode
from bluewatch import classifier as c
from bluewatch import sensordecode as sd


def rows(block):
    return dict(block["rows"])


def sensor(mfg=None, service=None, name=None, uuids=None):
    blocks = advdecode.decode_adv_state(mfg or {}, service or {}, uuids or [], name) or []
    found = [b for b in blocks if b["kind"] == "sensor"]
    return found[0] if found else None


def svc(uuid16):
    return f"0000{uuid16:04x}-0000-1000-8000-00805f9b34fb"


class SensorDecodeTest(unittest.TestCase):
    def test_ruuvi_v5(self):
        # the example vector from Ruuvi's data format 5 docs
        p = bytes.fromhex("0512FC5394C37C0004FFFC040CAC364200CDCBB8334C884F")
        b = sensor({0x0499: p})
        r = rows(b)
        self.assertEqual(r["Temperature"], "24.3 °C")
        self.assertEqual(r["Humidity"], "53 %")
        self.assertEqual(r["Pressure"], "1000.4 hPa")
        self.assertEqual(r["Battery voltage"], "2.98 V")

    def test_ruuvi_v3(self):
        b = sensor({0x0499: bytes.fromhex("03291A1ECE1EFC18F94202CA0B53")})
        self.assertEqual(rows(b)["Temperature"], "26.3 °C")
        self.assertEqual(rows(b)["Humidity"], "20 %")

    def test_atc_and_pvvx(self):
        atc = bytes.fromhex("A4C138123456") + struct.pack(">hBBHB", 215, 48, 87, 2950, 7)
        r = rows(sensor(service={svc(0x181A): atc}))
        self.assertEqual((r["Temperature"], r["Humidity"], r["Battery"]), ("21.5 °C", "48 %", "87 %"))
        pvvx = bytes.fromhex("563412 38C1A4".replace(" ", "")) + struct.pack("<hHHBBB", -512, 6020, 3010, 91, 3, 0)
        r = rows(sensor(service={svc(0x181A): pvvx}))
        self.assertEqual((r["Temperature"], r["Humidity"], r["Battery voltage"]), ("-5.1 °C", "60 %", "3.01 V"))

    def test_mibeacon(self):
        # frame control 0x5050 (object + MAC), LYWSD02, temp+humidity object
        p = struct.pack("<HHB", 0x5050, 0x045B, 9) + bytes(6) + struct.pack("<HB", 0x100D, 4) + struct.pack("<hH", 231, 405)
        b = sensor(service={svc(0xFE95): p})
        self.assertEqual(b["title"], "Mijia clock (LYWSD02)")
        self.assertEqual(rows(b)["Temperature"], "23.1 °C")
        flora = struct.pack("<HHB", 0x0040, 0x0098, 1) + struct.pack("<HB", 0x1008, 1) + bytes([37])
        self.assertEqual(rows(sensor(service={svc(0xFE95): flora}))["Soil moisture"], "37 %")
        encrypted = struct.pack("<HHB", 0x5858, 0x055B, 1) + bytes(12)
        self.assertIsNone(sensor(service={svc(0xFE95): encrypted}))

    def test_govee(self):
        packed = (215 * 1000 + 456).to_bytes(3, "big")       # 21.5 °C, 45.6 %
        r = rows(sensor({0xEC88: b"\x00" + packed + bytes([88, 0])}, name="GVH5075_1A2B"))
        self.assertEqual((r["Temperature"], r["Humidity"], r["Battery"]), ("21.5 °C", "46 %", "88 %"))
        neg = (0x800000 | (31 * 1000 + 702)).to_bytes(3, "big")  # -3.1 °C
        self.assertEqual(rows(sensor({0xEC88: b"\x00" + neg + bytes([60, 0])}))["Temperature"], "-3.1 °C")
        h5074 = b"\x00" + struct.pack("<hHB", 1932, 5512, 77) + b"\x02\x00\x00"
        self.assertEqual(rows(sensor({0xEC88: h5074}))["Temperature"], "19.3 °C")

    def test_qingping(self):
        p = bytes([0x88, 0x10]) + bytes(6) + bytes([0x01, 4]) + struct.pack("<hH", 224, 512) + bytes([0x02, 1, 76]) + \
            bytes([0x13, 2]) + struct.pack("<H", 812)
        b = sensor(service={svc(0xFDCD): p})
        self.assertEqual(rows(b)["CO2"], "812 ppm")
        self.assertIn("812 ppm", b["chip"])

    def test_switchbot(self):
        meter = bytes([0x54, 0x00, 0x64, 0x05, 0x96, 0x2D])  # 22.5 °C, 45 %
        r = rows(sensor(service={svc(0xFD3D): meter}))
        self.assertEqual((r["Temperature"], r["Humidity"], r["Battery"]), ("22.5 °C", "45 %", "100 %"))
        cold = bytes([0x54, 0x00, 0x50, 0x03, 0x04, 0x50])   # sign bit clear: -4.3 °C
        self.assertEqual(rows(sensor(service={svc(0x0D00): cold}))["Temperature"], "-4.3 °C")
        outdoor_mfg = bytes(8) + bytes([0x02, 0x8C, 0x37])   # 12.2 °C, 55 %
        r = rows(sensor({0x0969: outdoor_mfg}, {svc(0xFD3D): bytes([0x77, 0x00, 0x5A])}))
        self.assertEqual((r["Temperature"], r["Humidity"]), ("12.2 °C", "55 %"))

    def test_inkbird_and_thermopro(self):
        temp_key = struct.unpack("<H", struct.pack("<h", 2134))[0]
        r = rows(sensor({temp_key: struct.pack("<H", 4567) + bytes([0, 0x12, 0x34, 80, 0x08])}, name="sps"))
        self.assertEqual((r["Temperature"], r["Humidity"], r["Battery"]), ("21.3 °C", "46 %", "80 %"))
        self.assertIsNone(sensor({temp_key: bytes(7)}, name="other"))
        raw = bytes([0xC2]) + struct.pack("<h", -57) + bytes([66, 0x02])
        key = int.from_bytes(raw[0:2], "little")
        r = rows(sensor({key: raw[2:]}, name="TP357 (2B1C)"))
        self.assertEqual((r["Temperature"], r["Humidity"]), ("-5.7 °C", "66 %"))

    def test_aranet4(self):
        p = bytes(8) + struct.pack("<HHHBBBHH", 734, 21 * 20 + 9, 10125, 38, 92, 1, 300, 42)
        b = sensor({0x0702: p}, name="Aranet4 1A2B3")
        self.assertEqual(rows(b)["CO2"], "734 ppm (green)")
        self.assertEqual(rows(b)["Temperature"], "21.4 °C")
        self.assertIsNone(sensor({0x0702: bytes(9)}, name="Aranet4 1A2B3"))   # integrations off

    def test_oralb_and_tilt(self):
        b = sensor({0x00DC: bytes([0x06, 0x32, 0x2D, 0x03, 0x00, 1, 25, 0x01, 0x02])})
        self.assertEqual(b["chip"], "brushing")
        self.assertEqual(rows(b)["Brushing time"], "1:25")
        ibeacon = bytes([0x02, 0x15]) + bytes.fromhex("A495BB20C5B14B44B5121370F02D74DE") + struct.pack(">HHb", 68, 1052, -59)
        b = sensor({0x004C: ibeacon})
        self.assertEqual(b["title"], "Tilt hydrometer (Green)")
        self.assertEqual(rows(b)["Gravity"], "1.052")
        self.assertEqual(rows(b)["Temperature"], "20.0 °C")

    def test_garbage_is_ignored(self):
        for mfg, service in (({0x0499: b"\x05\x01"}, {}), ({}, {svc(0xFE95): b"\x50"}), ({0xEC88: b"\xff"}, {}),
                             ({}, {svc(0xFDCD): bytes(12)}), ({0x00DC: bytes(9)}, {})):
            with self.subTest(mfg=mfg, service=service):
                self.assertIsNone(sensor(mfg, service))

    def test_classified_as_smart_home(self):
        self.assertEqual(c.classify_device(None, manufacturer_data={0x0499: bytes(24)}), c.TYPE_SMART_HOME)
        self.assertEqual(c.classify_device(None, name="sps"), c.TYPE_SMART_HOME)
        self.assertEqual(c.classify_device(None, name="TP357 (2B1C)"), c.TYPE_SMART_HOME)


if __name__ == "__main__":
    unittest.main()
