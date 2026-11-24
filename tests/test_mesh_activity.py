"""Mesh page day ring: node kinds from roles, what a node's own contact
list or node database adds, and the hourly picture."""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from bluewatch import meshactivity, meshnodes


class KindTests(unittest.TestCase):
    def test_roles(self):
        self.assertEqual(meshnodes.kind("repeater"), "repeater")
        self.assertEqual(meshnodes.kind("router (late)"), "repeater")
        self.assertEqual(meshnodes.kind("companion"), "companion")
        self.assertEqual(meshnodes.kind("client"), "companion")
        self.assertEqual(meshnodes.kind("room server"), "other")
        self.assertEqual(meshnodes.kind(None), "other")
        self.assertEqual(meshnodes.MESHTASTIC_ROLE_NAMES["ROUTER_LATE"], "router (late)")


class BookTests(unittest.TestCase):
    def test_learn_fills_in_and_only_adds_with_a_time(self):
        book = meshnodes.NodeBook()
        info = {"network": "meshcore", "node": "aabbccddeeff0011", "name": "Ridge", "role": "repeater", "hops": 2}
        book.learn(info)                       # unknown node, no time: not added
        self.assertEqual(book.rows(), [])
        t = datetime(2026, 11, 24, 12, 0)
        book.learn(info, t)
        row = book.rows()[0]
        self.assertEqual((row["name"], row["role"], row["min_hops"], row["packets"]), ("Ridge", "repeater", 2, 0))
        book.note({"network": "meshcore", "node": "aabbccddeeff0011", "packet": b"x", "hops": 1}, -90, 5.0, t + timedelta(minutes=3))
        book.count_packet("meshcore", t + timedelta(minutes=3))
        book.count_packet("meshcore", t + timedelta(minutes=3, seconds=20))
        hits, traffic = book.take_activity()
        self.assertEqual(hits, [("meshcore", "aabbccddeeff0011", "2026-11-24T12:03:00")])
        self.assertEqual(traffic, [("meshcore", "2026-11-24T12:03:00", 2, 0.0, 0, None, None, 0.0, 0)])
        self.assertEqual(book.take_activity(), ([], []))


class DayTests(unittest.TestCase):
    def test_day(self):
        now = datetime(2026, 11, 24, 18, 0)
        nodes = [{"network": "meshcore", "node": "r1", "name": "Ridge", "role": "repeater", "first_seen": "2026-11-01T00:00:00"},
                 {"network": "meshtastic", "node": "!0000beef", "name": "Fjellrev", "role": "client", "first_seen": (now - timedelta(hours=2)).isoformat()}]
        activity = {
            "hits": [{"network": "meshcore", "node": "r1", "ts": now - timedelta(hours=1)},
                     {"network": "meshcore", "node": "r1", "ts": now - timedelta(hours=1, minutes=-1)},
                     {"network": "meshtastic", "node": "!0000beef", "ts": now - timedelta(hours=2)},
                     {"network": "meshcore", "node": "r1", "ts": now - timedelta(days=2)}],
            "traffic": [{"network": "meshcore", "ts": now - timedelta(hours=1), "packets": 9, "rssi_sum": -900.0, "rssi_n": 9,
                         "rssi_min": -110, "rssi_max": -90, "snr_sum": 45.0, "snr_n": 9}],
            "messages": [{"ts": now - timedelta(hours=2), "network": "meshtastic", "channel": "LongFast", "sender_name": "Fjellrev", "hops": 2},
                         {"ts": now - timedelta(hours=2, minutes=-5), "network": "meshtastic", "channel": "LongFast", "sender_name": "Fjellrev", "hops": 0},
                         {"ts": now - timedelta(days=3), "network": "meshcore", "channel": "Public", "sender_name": "Old"}],
        }
        d = meshactivity.day(activity, nodes, now)
        self.assertEqual(d["totals"], {"message": 2, "companion": 1, "repeater": 1, "other": 0})
        self.assertEqual(d["hours"][17]["repeater"], 1)
        self.assertEqual(d["hours"][17]["packets"], 9)
        self.assertEqual(d["hours"][16]["message"], 2)
        self.assertEqual(d["senders"][0], {"name": "Fjellrev", "network": "meshtastic", "messages": 2, "hops": 1.0, "last": now - timedelta(hours=2, minutes=-5)})
        self.assertEqual(d["stats"]["new_nodes"], 1)
        self.assertEqual(sum(c["message"] for c in d["week"][2]), 1)   # 3 days ago
        self.assertEqual(sum(c["nodes"] for c in d["week"][1]), 1)     # 2 days ago
        mc = d["signal"]["meshcore"]
        self.assertEqual((mc["now"], mc["median"], mc["floor"], mc["peak"], mc["snr"], mc["packets_24h"]), (-100.0, -100.0, -110, -90, 5.0, 9))
        self.assertEqual(d["signal"]["meshtastic"]["now"], None)
        self.assertEqual(sum(w["packets"] for w in mc["week"]), 9)
        ridge = [n for n in d["nodes"] if n["node"] == "r1"][0]
        self.assertEqual((ridge["minutes_24h"], ridge["hours"]), (2, [17]))


class TableTests(unittest.IsolatedAsyncioTestCase):
    async def test_save_and_read(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "m.db"):
            await db.init_db()
            t = datetime.now().replace(second=0, microsecond=0).isoformat()
            await db.save_mesh_activity([("meshcore", "r1", t)], [("meshcore", t, 3, -300.0, 3, -110, -95, 15.0, 3)])
            await db.save_mesh_activity([("meshcore", "r1", t)], [("meshcore", t, 2, -160.0, 2, -85, -75, 4.0, 2)])
            a = await db.get_mesh_activity(datetime.now() - timedelta(hours=1))
            self.assertEqual(len(a["hits"]), 1)
            tr = a["traffic"][0]
            self.assertEqual((tr["packets"], tr["rssi_n"], tr["rssi_min"], tr["rssi_max"]), (5, 5, -110, -75))


if __name__ == "__main__":
    unittest.main()
