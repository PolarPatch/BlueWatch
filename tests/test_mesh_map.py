"""Mesh 2: links, flood paths, telemetry, routes, solar nodes, alerts."""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from bluewatch import lorasniff, meshlog, meshmap, meshnodes


class FloodPathTests(unittest.TestCase):
    def test_paths(self):
        # flood (route 1), payload type 5, 2 hops of 1 byte
        self.assertEqual(lorasniff.meshcore_flood_path(bytes([0x15, 0x02, 0xAB, 0xCD, 1, 2, 3])), ["ab", "cd"])
        # 2-byte hashes (bits 6-7 = 1)
        self.assertEqual(lorasniff.meshcore_flood_path(bytes([0x15, 0x41, 0xAB, 0xCD, 1])), ["abcd"])
        # transport flood (route 0) skips 4 transport bytes
        self.assertEqual(lorasniff.meshcore_flood_path(bytes([0x14, 9, 9, 9, 9, 0x01, 0xEE, 7])), ["ee"])
        self.assertEqual(lorasniff.meshcore_flood_path(bytes([0x15, 0x00, 1, 2])), [])
        self.assertIsNone(lorasniff.meshcore_flood_path(bytes([0x16, 0x01, 0xAB, 1])))   # direct
        self.assertIsNone(lorasniff.meshcore_flood_path(bytes([0x15, 0x05, 0xAB])))       # too short


class BookTests(unittest.TestCase):
    def test_links_events_telemetry(self):
        book = meshnodes.NodeBook()
        t = datetime(2026, 11, 25, 12, 0)
        book.note({"network": "meshtastic", "node": "!0000beef", "packet": 1}, -90, 5, t)
        self.assertEqual([k for k, _ in book.take_events()], ["new"])
        book.note({"network": "meshtastic", "node": "!0000beef", "packet": 2}, -90, 5, t + timedelta(days=4))
        ev = book.take_events()
        self.assertEqual((ev[0][0], ev[0][1]["away_days"]), ("back", 4))
        book.path_links("meshcore", ["#ab", "#cd"], "n1", t)
        self.assertEqual(sorted((k[1], k[2]) for k in book.links if k[0] == "meshcore"),
                         [("#ab", "#cd"), ("#ab", "n1"), ("#cd", "me")])
        book.set_telemetry("meshtastic", "!0000beef", {"battery": 87, "voltage": 3.9, "temp": None}, t)
        self.assertEqual(book.nodes[("meshtastic", "!0000beef")]["battery"], 87.0)
        self.assertEqual(book.take_telemetry()[0][:5], ("meshtastic", "!0000beef", t.isoformat(timespec="seconds"), 87.0, 3.9))
        self.assertEqual(len(book.take_links()), 3)

    def test_telemetry_values_and_hw(self):
        v = meshlog._telemetry_values({"deviceMetrics": {"batteryLevel": 101, "voltage": 4.2, "channelUtilization": 12.5,
                                                         "airUtilTx": 999}, "environmentMetrics": {"temperature": 3.5}})
        self.assertEqual(v, {"battery": 101, "voltage": 4.2, "ch_util": 12.5, "temp": 3.5})
        self.assertEqual(meshlog._hw_name("HELTEC_V3"), "Heltec V3")
        self.assertEqual(meshlog._hw_name("RAK4631"), "RAK4631")
        self.assertIsNone(meshlog._hw_name("UNSET"))


class BuildTests(unittest.TestCase):
    def test_build(self):
        now = datetime(2026, 11, 25, 12, 0)
        rows = [
            {"network": "meshcore", "node": "aa11", "public_key": "ab12" + "0" * 60, "name": "Ridge", "role": "repeater",
             "lat": 69.7, "lon": 19.0, "last_seen": now.isoformat(), "min_hops": 0},
            {"network": "meshcore", "node": "bb22", "public_key": "cd34" + "0" * 60, "name": "Hiker", "role": "companion",
             "last_seen": (now - timedelta(days=2)).isoformat(), "min_hops": 2},
            {"network": "meshcore", "node": "cc33", "public_key": "ab99" + "0" * 60, "name": "Phone", "role": "companion",
             "last_seen": now.isoformat()},
        ]
        links = [{"network": "meshcore", "a": "#ab", "b": "me", "packets": 5, "last_seen": now.isoformat()},
                 {"network": "meshcore", "a": "#ef", "b": "me", "packets": 1, "last_seen": now.isoformat()}]
        msgs = [{"id": 1, "network": "meshcore", "sender_name": "Hiker", "text": "hi", "path": "ab,ef", "received_at": now.isoformat()}]
        out = meshmap.build((69.65, 18.95, "set"), rows, links, msgs, [], {"meshcore|aa11"}, now)
        self.assertEqual([(l["a"], l["b"]) for l in out["links"]], [("meshcore|aa11", "me")])   # repeater wins over companion
        self.assertEqual(out["unresolved_links"], 1)
        self.assertEqual([s["key"] for s in out["routes"][0]["steps"]], ["meshcore|bb22", "meshcore|aa11", None, "me"])
        ridge = [n for n in out["nodes"] if n["node"] == "aa11"][0]
        self.assertTrue(ridge["favorite"])
        self.assertGreater(ridge["distance_m"], 5000)
        self.assertTrue([n for n in out["nodes"] if n["node"] == "bb22"][0]["cold"])
        self.assertEqual(out["hops"]["meshcore"][0], 1)
        self.assertEqual(out["hops"]["meshcore"][2], 1)
        self.assertEqual(out["hops"]["meshcore"][8], 1)

    def test_solar(self):
        tele = []
        for day in range(3):
            base = datetime(2026, 11, 20 + day)
            for h, b in ((6, 50), (9, 52), (14, 70), (22, 58)):
                tele.append({"network": "meshtastic", "node": "!s", "ts": (base + timedelta(hours=h)).isoformat(), "battery": b})
                tele.append({"network": "meshtastic", "node": "!p", "ts": (base + timedelta(hours=h)).isoformat(), "battery": 101})
                tele.append({"network": "meshtastic", "node": "!f", "ts": (base + timedelta(hours=h)).isoformat(), "battery": 80 - day})
        s = meshmap.solar_nodes(tele)
        self.assertEqual(list(s), ["meshtastic|!s"])
        self.assertEqual(s["meshtastic|!s"]["days"], 3)

    def test_feed(self):
        now = datetime(2026, 11, 25, 12, 0)
        items = meshmap.feed([{"network": "meshcore", "node": "aa", "name": "Ridge", "role": "repeater", "first_seen": now.isoformat()}],
                             [{"id": 3, "network": "meshcore", "channel": "Public", "sender_name": "X", "text": "t",
                               "received_at": (now - timedelta(minutes=1)).isoformat()}], now)
        self.assertEqual([i["guid"] for i in items], ["node-meshcore-aa", "msg-3"])


class RoundTwoTests(unittest.TestCase):
    def test_trail_positions(self):
        book = meshnodes.NodeBook()
        t = datetime(2026, 11, 25, 12)
        book.note({"network": "meshtastic", "node": "!a", "lat": 69.65, "lon": 18.95, "packet": 1}, now=t)
        book.note({"network": "meshtastic", "node": "!a", "lat": 69.65001, "lon": 18.95, "packet": 2}, now=t)  # 1 m: jitter
        book.note({"network": "meshtastic", "node": "!a", "lat": 69.66, "lon": 18.95, "packet": 3}, now=t)     # 1.1 km
        self.assertEqual(len(book.take_positions()), 2)
        self.assertEqual(book.take_positions(), [])

    def test_records_relays_week_new(self):
        now = datetime(2026, 11, 25, 12)
        here = (69.65, 18.95, "set")
        rows = [
            {"network": "meshcore", "node": "aa", "public_key": "aa11", "role": "repeater", "lat": 69.70, "lon": 18.95,
             "min_hops": 0, "last_seen": now.isoformat(), "first_seen": (now - timedelta(days=1)).isoformat()},
            {"network": "meshcore", "node": "bb", "public_key": "bb22", "role": "companion", "lat": 69.80, "lon": 18.95,
             "min_hops": 1, "last_seen": now.isoformat(), "first_seen": (now - timedelta(days=40)).isoformat()},
            {"network": "meshtastic", "node": "!c", "lat": 69.66, "lon": 18.95, "min_hops": 0,
             "last_seen": now.isoformat(), "first_seen": now.isoformat()},
        ]
        links = [{"network": "meshcore", "a": "#aa", "b": "me", "packets": 9, "last_seen": now.isoformat()},
                 {"network": "meshcore", "a": "#aa", "b": "bb", "packets": 3, "last_seen": now.isoformat()}]
        positions = [{"network": "meshcore", "node": "bb", "ts": "2026-11-24T10:00:00", "lat": 69.70, "lon": 18.95},
                     {"network": "meshcore", "node": "bb", "ts": "2026-11-25T10:00:00", "lat": 69.80, "lon": 18.95}]
        hours = [("meshcore", "2026-11-24", 10, 4), ("meshtastic", "2026-11-24", 10, 2), ("meshcore", "2026-11-17", 10, 2)]
        out = meshmap.build(here, rows, links, [], [], set(), now, positions=positions, hours=hours)
        rec = out["records"]
        self.assertEqual(rec["all"]["farthest_direct"]["key"], "meshcore|aa")
        self.assertEqual(rec["all"]["farthest"]["key"], "meshcore|bb")
        self.assertEqual(rec["meshtastic"]["farthest_direct"]["key"], "meshtastic|!c")
        self.assertEqual(rec["meshcore"]["most_links"], {"key": "meshcore|aa", "links": 2})
        self.assertGreater(rec["meshcore"]["longest_link"]["distance_m"], 10000)
        self.assertEqual(out["relays"][0]["key"], "meshcore|aa")
        self.assertEqual(out["relays"][0]["packets"], 12)
        self.assertEqual(out["relays"][0]["partners"], 2)
        self.assertTrue([n for n in out["nodes"] if n["key"] == "meshcore|bb"][0]["moving"])
        self.assertIn("meshcore|bb", out["trails"])
        monday = datetime(2026, 11, 24).weekday()
        self.assertEqual(out["week"]["meshcore"][monday][10], 3.0)   # (4 + 2) / 2 days
        self.assertEqual(out["week"]["all"][monday][10], 4.0)        # (4 + 2 + 2) / 2
        self.assertEqual(out["new_per_day"]["meshtastic"][-1], 1)
        self.assertEqual(sum(out["new_per_day"]["meshcore"]), 1)
        self.assertEqual(meshmap.node_hours([("meshcore", "2026-11-24", 3, 10), ("meshcore", "2026-11-25", 3, 20)])[3], 15.0)


class TableTests(unittest.IsolatedAsyncioTestCase):
    async def test_links_and_telemetry_tables(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as d, patch.object(db, "DB_PATH", Path(d) / "m.db"):
            await db.init_db()
            ts = datetime.now().isoformat(timespec="seconds")
            await db.save_mesh_links([("meshcore", "#ab", "me", 4, ts, 5.0)])
            await db.save_mesh_telemetry([("meshtastic", "!a", ts, 80, 3.9, 10, 1, None, None, 3600)])
            await db.save_mesh_nodes([{"network": "meshtastic", "node": "!a", "hw": "Heltec V3", "battery": 80,
                                       "first_seen": ts, "last_seen": ts, "packets": 1}])
            self.assertEqual((await db.get_mesh_links())[0]["packets"], 4)
            self.assertEqual((await db.get_mesh_telemetry(datetime.now() - timedelta(hours=1)))[0]["battery"], 80)
            self.assertEqual((await db.get_mesh_nodes())[0]["hw"], "Heltec V3")
            msg = meshlog.MeshMessage(network="meshcore", channel="Public", channel_idx=0, text="hi", path="ab,cd")
            await db.add_mesh_message(msg)
            self.assertEqual((await db.get_mesh_messages())[0]["path"], "ab,cd")
            await db.save_mesh_positions([("meshtastic", "!a", ts, 69.6, 18.9)])
            self.assertEqual(len(await db.get_mesh_positions(datetime.now() - timedelta(hours=1))), 1)
            await db.save_mesh_activity([("meshtastic", "!a", ts), ("meshtastic", "!b", ts)], [])
            hours = await db.get_mesh_hours(datetime.now() - timedelta(hours=1))
            self.assertEqual(hours[0][3], 2)
            self.assertEqual((await db.get_mesh_hours(datetime.now() - timedelta(hours=1), "meshtastic", "!a"))[0][3], 1)


if __name__ == "__main__":
    unittest.main()
