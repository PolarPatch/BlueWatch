"""Node radar on the Mesh page: position text, distance, bearing."""

import unittest
from datetime import datetime

from bluewatch import meshradar


class RadarTests(unittest.TestCase):
    def test_parse_position(self):
        self.assertEqual(meshradar.parse_position("69.6492, 18.9553"), (69.6492, 18.9553))
        self.assertEqual(meshradar.parse_position("69.6492;18.9553"), (69.6492, 18.9553))
        self.assertIsNone(meshradar.parse_position("0, 0"))
        self.assertIsNone(meshradar.parse_position("95, 10"))
        self.assertIsNone(meshradar.parse_position("north"))
        self.assertIsNone(meshradar.parse_position(""))

    def test_distance_and_bearing(self):
        # One degree of latitude is about 111.2 km, straight north.
        self.assertAlmostEqual(meshradar.distance_m(60, 10, 61, 10) / 1000, 111.2, delta=0.3)
        self.assertAlmostEqual(meshradar.bearing_deg(60, 10, 61, 10), 0, delta=0.01)
        self.assertAlmostEqual(meshradar.bearing_deg(60, 10, 60, 11), 89.6, delta=0.3)
        self.assertEqual(meshradar.cardinal(350), "N")
        self.assertEqual(meshradar.cardinal(225), "SW")

    def test_radar(self):
        rows = [{"network": "meshcore", "node": "a", "name": "East", "role": "repeater", "lat": 60.0, "lon": 10.1,
                 "last_seen": "2026-11-25T00:00:00"},
                {"network": "meshcore", "node": "me", "name": "Us", "role": "companion", "lat": 60.0, "lon": 10.0},
                {"network": "meshtastic", "node": "!1", "name": "Nowhere", "role": "client"}]
        out = meshradar.radar((60.0, 10.0, "MeshCore node"), rows, datetime(2026, 11, 25, 1, 0))
        self.assertEqual([n["node"] for n in out["nodes"]], ["a", "!1"])  # own node left out; no position: listed last
        a = out["nodes"][0]
        self.assertNotIn("distance_m", out["nodes"][1])
        self.assertEqual((a["kind"], a["cardinal"], a["age_s"]), ("repeater", "E", 3600))
        self.assertAlmostEqual(a["distance_m"], 5560, delta=20)
        self.assertEqual(out["unplaced"], 1)
        self.assertIsNone(meshradar.radar(None, rows)["here"])


if __name__ == "__main__":
    unittest.main()
