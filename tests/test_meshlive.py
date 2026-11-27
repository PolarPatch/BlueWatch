import struct
import unittest

from bluewatch import meshlive


def mc_packet(ptype, path, payload, route=1):
    header = bytes([(ptype << 2) | route])
    pre = b"\x00\x00\x00\x00" if route in (0, 3) else b""
    return header + pre + bytes([len(path)]) + bytes(path) + payload


def row(node, lat, lon, role="repeater", network="meshcore"):
    r = {"network": network, "node": node, "role": role, "lat": lat, "lon": lon}
    if network == "meshcore":
        r["public_key"] = node + "00" * 24
    return r


class ParseTest(unittest.TestCase):
    def test_flood_text(self):
        raw = mc_packet(5, [0xab, 0x4f], b"\x11\x22\x33" + b"x" * 16)
        p = meshlive.parse_meshcore(raw)
        self.assertEqual(p["type"], "GRP_TXT")
        self.assertEqual(p["group"], "channel")
        self.assertEqual(p["path"], ["ab", "4f"])
        self.assertEqual(p["hops"], 2)

    def test_copies_share_hash(self):
        body = b"\x11\x22\x33" + b"y" * 16
        a = meshlive.parse_meshcore(mc_packet(5, [0xab], body))
        b = meshlive.parse_meshcore(mc_packet(5, [0xcd, 0xab], body))
        self.assertEqual(a["hash"], b["hash"])

    def test_direct_has_no_trail(self):
        p = meshlive.parse_meshcore(mc_packet(2, [0xab], b"\x01\x02hello", route=2))
        self.assertEqual(p["path"], [])
        self.assertIsNone(p["hops"])
        self.assertEqual((p["dst"], p["src"]), ("01", "02"))

    def test_meshtastic(self):
        raw = struct.pack("<IIIBBBB", 0xFFFFFFFF, 0x12345678, 7, (3 << 5) | 2, 8, 0, 0x9a) + b"z" * 10
        p = meshlive.parse_meshtastic(raw, "TEXT")
        self.assertEqual(p["src"], "!12345678")
        self.assertEqual(p["hops"], 1)
        self.assertEqual(p["path"], ["~9a"])
        self.assertEqual(p["group"], "channel")


class FeedTest(unittest.TestCase):
    def test_text_kept_for_copies(self):
        f = meshlive.LiveFeed()
        item = {"network": "meshcore", "group": "channel", "hash": "h1"}
        f.add(dict(item), text="hello", sender_name="Bob", now=1000)
        second = f.add(dict(item), now=1001)
        self.assertEqual(second["copy"], 2)
        self.assertEqual(second["text"], "hello")
        self.assertEqual(f.rate(now=1010)["last_min"], 2)


class ResolveTest(unittest.TestCase):
    def test_nearest_walking_back_from_here(self):
        here = (69.0, 18.0)
        rows = [row("ab11111111111111", 69.01, 18.0), row("ab22222222222222", 69.3, 18.0),
                row("4f33333333333333", 69.32, 18.0)]
        stops = meshlive.resolver(rows, here)("meshcore", ["4f", "ab"], None)
        # the last byte heard here is the nearer "ab"; "4f" is the only fit
        self.assertEqual(stops[-2]["key"], "meshcore|ab11111111111111")
        self.assertTrue(stops[-2]["guess"])
        self.assertEqual(stops[1]["key"], "meshcore|4f33333333333333")
        self.assertEqual(stops[-1]["key"], "me")

    def test_far_one_byte_guess_dropped(self):
        here = (69.0, 18.0)
        rows = [row("ab11111111111111", 70.0, 18.0), row("ab22222222222222", 71.0, 18.0)]
        stops = meshlive.resolver(rows, here)("meshcore", ["ab"], None)
        self.assertIsNone(stops[1]["key"])


if __name__ == "__main__":
    unittest.main()
