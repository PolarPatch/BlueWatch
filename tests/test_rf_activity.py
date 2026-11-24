"""The RF day ring: categories, car passes and cars that come back, one
press per remote even when it decodes as several models."""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from bluewatch import rfactivity


class CategoryTests(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(rfactivity.category("Renault", {"model": "Renault", "type": "TPMS", "pressure_kPa": 265}), "car")
        self.assertEqual(rfactivity.category("Nexus-TH", {"temperature_C": 3.0, "humidity": 80}), "weather")
        self.assertEqual(rfactivity.category("Nexa-Security", {"id": 1, "state": "ON"}), "remote")
        self.assertEqual(rfactivity.category("Generic-Doorbell", {"id": 5}), "remote")
        self.assertEqual(rfactivity.category("Efergy-e2CT", {"id": 0, "battery_ok": 1}), "other")
        self.assertEqual(rfactivity.info("remote", {"state": "ON"}), "ON")
        self.assertEqual(rfactivity.info("remote", {"button": 2}), "button=2")


class DayTests(unittest.TestCase):
    def test_passes_regulars_and_presses(self):
        now = datetime(2026, 11, 24, 18, 0)
        rows = []
        # The same Toyota (sensor a1 then a1+a2) two days ago and this morning; a Ford once.
        for base, ids in ((now - timedelta(days=2, hours=3), ("a1",)), (now - timedelta(hours=10), ("a1", "a2"))):
            for i, s in enumerate(ids):
                rows.append({"key": f"RF:Toyota:{s}", "ts": base + timedelta(minutes=i), "cat": "car", "info": None})
        rows.append({"key": "RF:Ford:f9", "ts": now - timedelta(hours=2), "cat": "car", "info": None})
        # One button press decoded as three models.
        t = now - timedelta(hours=1)
        for m in ("Nexa-Security", "Proove-Security", "KlikAanKlikUit-Switch"):
            rows.append({"key": f"RF:{m}:1224", "ts": t, "cat": "remote", "info": "ON"})
        rows.append({"key": "RF:Nexus-TH:84", "ts": now - timedelta(minutes=30), "cat": "weather", "info": None})
        rows.sort(key=lambda r: r["ts"])
        d = rfactivity.day(rows, now)
        self.assertEqual(d["totals"], {"car": 2, "remote": 1, "weather": 1, "other": 0})
        by_model = {p["model"]: p for p in d["passes"]}
        self.assertTrue(by_model["Toyota"]["regular"])
        self.assertEqual(by_model["Toyota"]["sensors"], 2)
        self.assertFalse(by_model["Ford"]["regular"])
        self.assertEqual([c["model"] for c in d["regulars"]], ["Toyota"])
        self.assertEqual(d["regulars"][0]["days"], 2)
        self.assertEqual(d["hours"][17]["remote"], 1)
        self.assertEqual(d["remotes"][0]["presses_24h"], 1)
        self.assertEqual(sum(o["car"] for o in d["week"][1]), 1)   # two days ago


class HitsTableTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_row_per_minute_and_backfill(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "h.db"):
            await db.init_db()
            await db.log_rf_event("Renault", "RF:Renault:9a", -10.0, {"model": "Renault", "type": "TPMS", "id": "9a", "pressure_kPa": 260})
            self.assertEqual(await db.backfill_rf_hits(), 1)
            self.assertEqual(await db.backfill_rf_hits(), 0)
            t = datetime.now().replace(second=5, microsecond=0)
            await db.save_rf_hit("RF:Nexa-Security:1", "remote", "ON", t)
            await db.save_rf_hit("RF:Nexa-Security:1", "remote", "ON", t + timedelta(seconds=20))
            hits = await db.get_rf_hits(datetime.now() - timedelta(days=1))
            self.assertEqual(sorted(h["cat"] for h in hits), ["car", "remote"])


if __name__ == "__main__":
    unittest.main()
