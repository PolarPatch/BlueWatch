"""Perimeter watch (perimeter.py)."""

import unittest

from bluewatch import perimeter


class PerimeterTest(unittest.TestCase):
    def setUp(self):
        self.w = perimeter.PerimeterWatch()
        self.w.set_zones([{"id": 1, "zone": "Barn", "ring": "outer"}, {"id": 2, "zone": "Porch", "ring": "inner"},
                          {"id": 3, "name": "Shed", "ring": None}], "House", "23-06")

    def test_crossing(self):
        self.assertEqual(self.w.heard("aa", 1, 0), [])
        ev = self.w.heard("aa", 2, 120)
        self.assertEqual(ev[0].kind, "crossing")
        self.assertIn("Barn", ev[0].title)
        self.assertEqual(self.w.heard("bb", 1, 0) + self.w.heard("bb", 0, 1000), [])   # too late
        self.w.heard("cc", 1, 0)
        self.assertEqual(self.w.heard("cc", 0, 60, known=True), [])                    # categorized

    def test_night_visitor(self):
        self.assertEqual(self.w.heard("dd", 1, 0, is_new=True, hour=14), [])
        ev = self.w.heard("ee", 1, 0, is_new=True, hour=2)
        self.assertEqual(ev[0].kind, "night_visitor")
        self.assertEqual(self.w.heard("ee", 1, 60, is_new=True, hour=2), [])           # once

    def test_quiet_hours(self):
        self.assertTrue(perimeter.in_quiet_hours(23, "23-06"))
        self.assertTrue(perimeter.in_quiet_hours(3, "23-06"))
        self.assertFalse(perimeter.in_quiet_hours(12, "23-06"))
        self.assertTrue(perimeter.in_quiet_hours(13, "12-14"))

    def test_unzoned_ear_ignored(self):
        self.assertEqual(self.w.heard("ff", 3, 0), [])
        self.assertTrue(self.w.active)


if __name__ == "__main__":
    unittest.main()
