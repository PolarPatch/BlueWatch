import struct
import unittest
from datetime import datetime, timedelta

from bluewatch import meshpackets, meshtx


def with_path(pkt: bytes, path: bytes) -> bytes:
    """The same flood packet after repeaters added their bytes to the path."""
    return pkt[:1] + bytes([len(path)]) + path + pkt[2:]


class ParseTest(unittest.TestCase):
    def test_meshcore_copies_share_hash(self):
        pkt = meshtx.meshcore_group_text("Ann", "hello", timestamp=1700000000)
        a = meshpackets.parse_meshcore(pkt)
        b = meshpackets.parse_meshcore(with_path(pkt, b"\xa3\x5f"))
        self.assertEqual(a["type"], "CHANNEL MSG")
        self.assertEqual(a["hops"], 0)
        self.assertEqual(b["hops"], 2)
        self.assertEqual(b["path"], ["a3", "5f"])
        self.assertEqual(a["hash"], b["hash"])

    def test_meshcore_junk(self):
        self.assertIsNone(meshpackets.parse_meshcore(b""))
        self.assertIsNone(meshpackets.parse_meshcore(b"\xc0\x00"))
        self.assertIsNone(meshpackets.parse_meshcore(bytes([0x15, 0x05, 0x01])))  # path longer than packet

    def test_meshtastic_header(self):
        pkt = meshtx.meshtastic_text(0x12345678, "LongFast", "hi", packet_id=99)
        item = meshpackets.parse_meshtastic(pkt)
        self.assertEqual(item["src"], "!12345678")
        self.assertIsNone(item["dst"])
        self.assertEqual(item["hops"], 0)
        from bluewatch import lorasniff
        self.assertEqual(meshpackets.meshtastic_port(lorasniff.MeshtasticDecoder().channels, pkt), "TEXT")


class LogTest(unittest.TestCase):
    def test_echoes_and_health(self):
        log = meshpackets.PacketLog()
        log.radio = meshtx.radio_settings({"region": "EU"})
        pkt = meshtx.meshcore_group_text("Ann", "hello", timestamp=1700000000)
        t = 1_800_000_000.0
        log.add_raw("meshcore", pkt, -90, 8, "node", now=t)
        log.add_raw("meshcore", with_path(pkt, b"\xa3"), -101, -3, "node", now=t + 1)
        log.add_raw("meshcore", meshtx.meshcore_group_text("Bo", "x", timestamp=1700000001), -95, 2, "board", now=t + 2)
        self.assertEqual([p["copy"] for p in log.packets()], [1, 2, 1])
        echoes = log.echoes()
        self.assertEqual(len(echoes), 1)
        self.assertEqual(len(echoes[0]["copies"]), 2)
        self.assertEqual(log.packets(since=2)[0]["seq"], 3)
        h = {m["key"]: m for m in log.health([], now=t + 10)["metrics"]}
        self.assertEqual(set(h), {"traffic", "airtime", "repeats", "noise", "nodes"})
        self.assertEqual(h["repeats"]["value"], "33")
        self.assertNotEqual(h["airtime"]["value"], "0.0")
        self.assertNotEqual(h["noise"]["value"], "–")

    def test_old_hash_is_new_packet(self):
        log = meshpackets.PacketLog()
        pkt = meshtx.meshcore_group_text("Ann", "hello", timestamp=1700000000)
        log.add_raw("meshcore", pkt, now=1000.0)
        log.add_raw("meshcore", pkt, now=2000.0)
        self.assertEqual([p["copy"] for p in log.packets()], [1, 1])


class LightsTest(unittest.TestCase):
    def test_usual_gap(self):
        # visits every 60 min, each 3 minutes long
        mins = [v * 60 + k for v in range(6) for k in range(3)]
        usual, visits = meshpackets.usual_gap(mins)
        self.assertEqual(visits, 6)
        self.assertEqual(usual, 60)
        self.assertEqual(meshpackets.usual_gap([1, 2])[0], None)

    def test_light(self):
        self.assertEqual(meshpackets.light(50, 60), "green")
        self.assertEqual(meshpackets.light(150, 60), "yellow")
        self.assertEqual(meshpackets.light(300, 60), "orange")
        self.assertEqual(meshpackets.light(1000, 60), "red")
        self.assertEqual(meshpackets.light(20, 5), "green")    # at least 15 min of slack
        self.assertEqual(meshpackets.light(1000, None), "grey")

    def test_lights_rows(self):
        now = datetime(2026, 12, 2, 12, 0)
        hits = [("meshcore", "aa", (now - timedelta(hours=h)).isoformat()) for h in range(10, 20)]
        rows = [{"network": "meshcore", "node": "aa", "name": "A", "last_seen": (now - timedelta(hours=10)).isoformat()},
                {"network": "meshcore", "node": "bb", "name": "B", "last_seen": (now - timedelta(minutes=5)).isoformat()}]
        out = meshpackets.lights(hits, rows, now)
        self.assertEqual(out[0]["node"], "aa")
        self.assertEqual(out[0]["light"], "red")
        self.assertEqual(out[0]["usual_min"], 60)
        self.assertEqual(out[1]["light"], "grey")


class NewCardsTest(unittest.TestCase):
    def test_listeners(self):
        log = meshpackets.PacketLog()
        pkt = meshtx.meshtastic_text(0x12345678, "LongFast", "hi", packet_id=7)
        log.add_raw("meshtastic", pkt, -90, 8, "A", now=1000.0)
        log.add_raw("meshtastic", pkt, -80, 2, "B", now=1000.5)
        log.add_raw("meshtastic", meshtx.meshtastic_text(0x22, "LongFast", "x", packet_id=8), -99, 1, "A", now=1001.0)
        out = log.listeners()
        self.assertEqual(out["listeners"], ["A", "B"])
        self.assertEqual(out["only"], {"A": 1, "B": 0})
        self.assertEqual(out["better"], {"A": 1, "B": 0})

    def test_replay(self):
        now = datetime(2026, 12, 2, 12, 0)
        hits = [("meshcore", "aa", (now - timedelta(minutes=5)).isoformat()),
                ("meshcore", "aa", (now - timedelta(hours=30)).isoformat())]
        rows = [{"network": "meshcore", "node": "aa", "name": "A", "lat": 60.0, "lon": 10.0}]
        out = meshpackets.replay(hits, rows, (60.0, 10.1), now)
        self.assertEqual(out["slots"], 144)
        self.assertEqual(out["nodes"][0]["slots"], [143])
        self.assertAlmostEqual(out["nodes"][0]["bearing"], 270, delta=1)

    def test_movers(self):
        pos = [{"network": "meshtastic", "node": "!1", "ts": "2026-12-02T10:00:00", "lat": 60.0, "lon": 10.0},
               {"network": "meshtastic", "node": "!1", "ts": "2026-12-02T11:00:00", "lat": 60.1, "lon": 10.0},
               {"network": "meshtastic", "node": "!2", "ts": "2026-12-02T11:00:00", "lat": 60.1, "lon": 10.0}]
        out = meshpackets.movers(pos, [], (60.0, 10.0))
        self.assertEqual(len(out), 1)
        self.assertAlmostEqual(out[0]["path_m"], 11120, delta=100)
        self.assertEqual(out[0]["from_here_start_m"], 0)

    def test_runway(self):
        now = datetime(2026, 12, 2, 12, 0)
        tel = [{"network": "meshtastic", "node": "!1", "ts": (now - timedelta(hours=10 - h)).isoformat(), "battery": 80 - 2 * h}
               for h in range(0, 11)]
        tel.append({"network": "meshtastic", "node": "!2", "ts": now.isoformat(), "battery": 101})
        out = meshpackets.runway(tel, [], now)
        self.assertEqual(out[0]["state"], "draining")
        self.assertEqual(out[0]["hours_left"], 30)
        self.assertEqual(out[-1]["state"], "powered")


if __name__ == "__main__":
    unittest.main()
