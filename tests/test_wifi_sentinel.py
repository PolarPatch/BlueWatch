"""Wi-Fi detectors from AntiHunter review 3: attack-tool fingerprints, auth
and probe floods, forged beacons and Remote ID over Wi-Fi NAN."""

import struct
import unittest

from bluewatch import wifi
from bluewatch.classifier import TYPE_DRONE, classify_device


def mac(text):
    return bytes.fromhex(text.replace(":", ""))


def mgmt(subtype, dst, src, bssid, body=b"", duration=0, seq_ctrl=0):
    fc = bytes([subtype << 4, 0])
    return fc + struct.pack("<H", duration) + mac(dst) + mac(src) + mac(bssid) + struct.pack("<H", seq_ctrl) + body


def parse(raw):
    return wifi.parse_frame(raw, -50, 2437)


AP = "11:22:33:44:55:66"
BCAST = "FF:FF:FF:FF:FF:FF"


class ToolFingerprints(unittest.TestCase):
    def test_marauder_single_frame(self):
        w = wifi.WifiWatch()
        f = parse(mgmt(12, BCAST, AP, AP, struct.pack("<H", 2), seq_ctrl=0xFFF0))
        _, ev = w.feed(f, 100.0)
        self.assertEqual(ev.kind, "deauth_tool")
        self.assertIn("Marauder", ev.title)

    def test_aireplay(self):
        w = wifi.WifiWatch()
        ev = None
        for i in range(12):
            f = parse(mgmt(12, "AA:BB:CC:00:00:01", AP, AP, struct.pack("<H", 7), duration=0x013A, seq_ctrl=(i * 7 % 4000) << 4))
            _, ev = w.feed(f, 100.0 + i * 0.1)
        self.assertIn("aireplay", ev.title)

    def test_mdk4_alternating(self):
        w = wifi.WifiWatch()
        ev = None
        for i in range(7):
            sub, reason = (12, 7) if i % 2 == 0 else (10, 8)
            _, e = w.feed(parse(mgmt(sub, "AA:BB:CC:00:00:01", AP, AP, struct.pack("<H", reason), seq_ctrl=(500 + i * 9) << 4)), 100.0 + i)
            ev = e or ev
        self.assertIn("mdk4", ev.title)

    def test_bettercap_sawtooth(self):
        w = wifi.WifiWatch()
        ev = None
        for i in range(9):
            _, e = w.feed(parse(mgmt(12, "AA:BB:CC:00:00:01", AP, AP, struct.pack("<H", 1), seq_ctrl=i << 4)), 100.0 + i * 0.05)
            ev = e or ev
        self.assertIn("bettercap", ev.title)

    def test_normal_deauth_quiet(self):
        w = wifi.WifiWatch()
        _, ev = w.feed(parse(mgmt(12, "AA:BB:CC:00:00:01", AP, AP, struct.pack("<H", 3), seq_ctrl=1234 << 4)), 100.0)
        self.assertIsNone(ev)


class Floods(unittest.TestCase):
    def test_sae_flood(self):
        w = wifi.WifiWatch()
        ev = None
        for i in range(16):
            body = struct.pack("<HHH", 3, 1, 0)
            _, e = w.feed(parse(mgmt(11, AP, f"02:00:00:00:00:{i:02X}", AP, body)), 100.0 + i * 0.1)
            ev = e or ev
        self.assertEqual(ev.kind, "auth_flood")
        self.assertIn("SAE", ev.title)

    def test_one_client_joining_is_quiet(self):
        w = wifi.WifiWatch()
        _, ev = w.feed(parse(mgmt(11, AP, "AA:BB:CC:00:00:01", AP, struct.pack("<HHH", 0, 1, 0))), 100.0)
        self.assertIsNone(ev)

    def test_probe_flood(self):
        w = wifi.WifiWatch()
        ev = None
        for i in range(100):
            _, e = w.feed(parse(mgmt(4, BCAST, "02:13:37:00:00:01", BCAST, bytes([0, 0]))), 100.0 + i * 0.05)
            ev = e or ev
        self.assertEqual(ev.kind, "probe_flood")


class ForgedBeacons(unittest.TestCase):
    def beacon(self, tsf=b"\x01" * 8, extra=b"", bssid=AP):
        fixed = tsf + struct.pack("<HH", 100, 0x0011)
        ies = bytes([0, 4]) + b"test" + bytes([48, 2, 1, 0]) + extra
        return parse(mgmt(8, BCAST, bssid, bssid, fixed + ies))

    def test_static_tsf(self):
        _, ev = wifi.WifiWatch().feed(self.beacon(tsf=bytes.fromhex("8351f78f0f000000")), 100.0)
        self.assertEqual(ev.kind, "forged_beacon")

    def test_csa_countdown(self):
        _, ev = wifi.WifiWatch().feed(self.beacon(extra=bytes([37, 3, 1, 11, 200])), 100.0)
        self.assertIn("countdown 200", ev.message)

    def test_normal_csa(self):
        _, ev = wifi.WifiWatch().feed(self.beacon(extra=bytes([37, 3, 1, 11, 5])), 100.0)
        self.assertIsNone(ev)


class NanRemoteId(unittest.TestCase):
    def test_nan_action_frame(self):
        basic = bytes([0x02, 0x12]) + b"NANDRONE123".ljust(20, b"\x00") + b"\x00\x00\x00"
        location = bytes([0x12]) + b"\x00" * 24
        pack = bytes([0xF2, 25, 2]) + basic + location
        info = bytes([7]) + pack
        attr_body = wifi.NAN_RID_SERVICE_ID + bytes([1, 0, 0x10, len(info)]) + info
        body = bytes([4, 9]) + wifi.WFA_OUI + bytes([0x13]) + bytes([3]) + struct.pack("<H", len(attr_body)) + attr_body
        f = parse(mgmt(13, "51:6F:9A:01:00:00", "60:60:1F:AA:BB:CC", "60:60:1F:AA:BB:CC", body))
        self.assertIsNotNone(f)
        hit, _ = wifi.WifiWatch().feed(f, 100.0)
        self.assertEqual(hit.name, "NANDRONE123")
        self.assertIn("Remote ID (Wi-Fi NAN)", hit.state["evidence"])
        self.assertEqual(classify_device(None, service_uuids=hit.tags, service_data=hit.service_data), TYPE_DRONE)

    def test_other_action_frame_ignored(self):
        self.assertIsNone(parse(mgmt(13, AP, AP, AP, bytes([4, 9, 0, 0, 0, 0]))))


if __name__ == "__main__":
    unittest.main()
