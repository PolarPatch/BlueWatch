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
        self.assertEqual(got, [{"id": "a1", "name": "Cabin", "url": "http://cabin:8080", "token": "x"}])
        self.assertEqual(sites.load_sites("not json"), [])


if __name__ == "__main__":
    unittest.main()
