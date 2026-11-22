"""2.0 look: every page gets the shared top bar and stylesheet; day ring data."""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from bluewatch import db
from bluewatch.webapp import server, ui2


class Pages(unittest.TestCase):
    PAGES = ["LIVE_PAGE", "ALL_PAGE", "SETTINGS_PAGE", "ABOUT_PAGE", "RADAR_PAGE", "CROWD_PAGE", "MESH_PAGE", "RF_PAGE"]

    def test_every_page(self):
        for name in self.PAGES:
            page = getattr(server, name)
            with self.subTest(page=name):
                self.assertIn('data-ui="2"', page)
                self.assertIn('href="/ui2.css"', page)
                self.assertIn('class="topbar ui2-bar"', page)
                self.assertNotIn('>All devices</a>', page.split("</header>")[0])
                self.assertIn('id="theme-toggle"', page)  # kept hidden for old page scripts
                self.assertEqual(page.count("<header"), 1)

    def test_heroes(self):
        self.assertNotIn("ui2-hero", server.LIVE_PAGE)  # the dashboard has no glitch title
        self.assertIn('data-t="CROWD"', server.CROWD_PAGE)
        self.assertIn("counted from the phones", server.CROWD_PAGE.split("ui2-hero-right")[1][:400])
        self.assertIn('data-t="CONFIG"', server.SETTINGS_PAGE)  # Config keeps its own hero

    def test_dashboard_layout(self):
        live = server.LIVE_PAGE
        self.assertIn('id="dayring"', live)
        self.assertIn('href="/devices"', live.split('id="dayring"')[1])
        self.assertNotIn("dr-all", live)
        for kept in ("stat-active-now", "most-seen-list", "priority-list", "search-start"):
            self.assertIn(f'id="{kept}"', live)  # still there for the page JS

    def test_apply_needs_a_top_bar(self):
        with self.assertRaises(ValueError):
            ui2.apply("<html><head></head><body></body></html>", "x")


class DayRing(unittest.IsolatedAsyncioTestCase):
    async def test_day_ring(self):
        with tempfile.TemporaryDirectory() as d, patch.object(db, "DB_PATH", Path(d) / "r.db"):
            await db.init_db()
            now = datetime(2026, 11, 22, 14, 30)
            async with db._connect() as c:
                for back, n in ((1, 10), (2, 20), (3, 30)):
                    day = (now - timedelta(days=back)).date().isoformat()
                    for i in range(n):
                        await c.execute("INSERT INTO hourly_seen VALUES (?, ?)", (f"{day}T09", f"M{i}"))
                for i in range(12):
                    await c.execute("INSERT INTO hourly_seen VALUES (?, ?)", ("2026-11-22T09", f"M{i}"))
                await c.execute("INSERT INTO hourly_seen VALUES (?, ?)", ("2026-11-22T13", "M0"))
                await c.execute("INSERT INTO devices (mac, first_seen, last_seen) VALUES ('N1', '2026-11-22T13:05:00', '2026-11-22T13:05:00')")
                await c.execute("INSERT INTO crowd_buckets VALUES (10, '2026-11-22T09:10', 4, 6, 7)")
                await c.execute("INSERT INTO type_alerts (mac, device_type, first_seen, last_seen) VALUES ('N1', 'drone', '2026-11-22T13:06:00', '2026-11-22T13:06:00')")
                await c.commit()
            r = await db.get_day_ring(["M0", "M5"], now=now)
            h9, h13, h20 = r["hours"][9], r["hours"][13], r["hours"][20]
            self.assertEqual((h9["today"], h9["usual"], h9["people"]), (12, 20, 4))
            self.assertEqual(h13["new"], 1)
            self.assertIsNone(h20["today"])  # the future
            self.assertTrue(r["presence"]["M0"][13])
            self.assertFalse(r["presence"]["M5"][13])
            self.assertEqual([a["hour"] for a in r["alerts"]], [13])


class Categories(unittest.TestCase):
    def test_descendants(self):
        from types import SimpleNamespace as G
        groups = [G(id=1, parent_id=None), G(id=2, parent_id=1), G(id=3, parent_id=2), G(id=4, parent_id=None), G(id=5, parent_id=1)]
        self.assertEqual(sorted(server.category_and_descendants(1, groups)), [1, 2, 3, 5])
        self.assertEqual(server.category_and_descendants(2, groups), [2, 3])
        self.assertEqual(server.category_and_descendants(4, groups), [4])


if __name__ == "__main__":
    unittest.main()
