"""Sites (sites.py)."""

import unittest

from bluewatch import sites


class SitesTest(unittest.TestCase):
    def test_token(self):
        t = sites.new_token()
        h = sites.token_hash(t)
        self.assertTrue(sites.token_ok(f"Bearer {t}", h))
        self.assertFalse(sites.token_ok("Bearer nope", h))
        self.assertFalse(sites.token_ok(None, h))
        self.assertFalse(sites.token_ok(f"Bearer {t}", None))

    def test_load_sites(self):
        got = sites.load_sites('[{"id": "a1", "name": "Cabin", "url": "http://cabin:8080/", "token": "x"}, {"url": ""}, 5]')
        self.assertEqual(got, [{"id": "a1", "name": "Cabin", "url": "http://cabin:8080", "token": "x", "fingerprint": ""}])
        self.assertEqual(sites.load_sites("not json"), [])


if __name__ == "__main__":
    unittest.main()


class CleanSummaryTest(unittest.TestCase):
    def test_types_forced(self):
        s = sites.clean_summary({"name": "<b>x</b>", "active_today": "<img src=x onerror=alert(1)>", "alerts": [{"name": 5, "x": 1}],
                                 "drones": [{"name": "d", "rssi": "loud", "state": {"latitude": 69.6, "evil": {"a": 1}}}, "bad"]})
        self.assertEqual(s["active_today"], 0)
        self.assertEqual(s["alerts"][0]["name"], "5")
        self.assertIsNone(s["drones"][0]["rssi"])
        self.assertEqual(s["drones"][0]["state"]["latitude"], 69.6)
        self.assertIsNone(s["drones"][0]["state"]["evil"])
