"""Weather stations on the RF log page: which rtl_433 decodes count, unit
conversion, the 5-minute readings table and the per-station summary."""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from bluewatch import rfstations


class SensorValueTests(unittest.TestCase):
    def test_thermometer_is_a_station(self):
        raw = {"model": "Nexus-TH", "id": 21, "channel": 1, "battery_ok": 1, "temperature_C": 4.3, "humidity": 81}
        v = rfstations.stored_values(raw)
        self.assertEqual(v, {"temperature": 4.3, "humidity": 81.0, "battery_ok": 1.0, "channel": 1})
        self.assertTrue(rfstations.is_station("Nexus-TH", v))

    def test_units_are_converted(self):
        v = rfstations.sensor_values({"model": "Acurite-5n1", "temperature_F": 50.0, "wind_avg_m_s": 2.0, "rain_in": 1.0})
        self.assertEqual(v["temperature"], 10.0)
        self.assertEqual(v["wind"], 7.2)
        self.assertAlmostEqual(v["rain"], 25.4)

    def test_tyres_remotes_and_nonsense_are_not_stations(self):
        tpms = rfstations.stored_values({"model": "Toyota-TPMS", "id": "abc", "pressure_kPa": 230, "temperature_C": 14})
        self.assertFalse(rfstations.is_station("Toyota-TPMS", tpms))
        car = rfstations.stored_values({"model": "Renault", "type": "TPMS", "id": "9ac5b9", "pressure_kPa": 265.5, "temperature_C": -1.0})
        self.assertFalse(rfstations.is_station("Renault", car))
        garbled = rfstations.sensor_values({"model": "WEC-2103", "temperature_F": -90.0, "humidity": 0})
        self.assertEqual(garbled, {})
        remote = rfstations.stored_values({"model": "Nexa-Security", "id": 1, "channel": 3, "state": "ON"})
        self.assertFalse(rfstations.is_station("Nexa-Security", remote))
        broken = rfstations.sensor_values({"model": "X", "temperature_C": 412.0, "humidity": 140})
        self.assertEqual(broken, {})

    def test_summary(self):
        now = datetime(2026, 11, 24, 18, 0)
        rows = [
            {"device_key": "RF:Nexus-TH:21", "ts": now - timedelta(hours=30), "values": {"temperature": -9.0}, "rssi": -12},
            {"device_key": "RF:Nexus-TH:21", "ts": now - timedelta(hours=5), "values": {"temperature": 2.0, "humidity": 80, "channel": 1}, "rssi": -11},
            {"device_key": "RF:Nexus-TH:21", "ts": now - timedelta(minutes=5), "values": {"temperature": 5.0, "humidity": 70, "channel": 1}, "rssi": -10},
            {"device_key": "RF:Springfield-Soil:7", "ts": now - timedelta(hours=2), "values": {"moisture": 40, "temperature": 9.0}, "rssi": -20},
        ]
        out = rfstations.summarize(rows, now)
        self.assertEqual([s["key"] for s in out], ["RF:Nexus-TH:21", "RF:Springfield-Soil:7"])
        s = out[0]
        self.assertEqual((s["model"], s["id"], s["channel"]), ("Nexus-TH", "21", 1))
        self.assertEqual(s["values"]["temperature"], 5.0)
        self.assertEqual((s["t_min"], s["t_max"], s["h_min"], s["h_max"]), (2.0, 5.0, 70, 80))
        self.assertEqual(s["readings_24h"], 2)
        self.assertEqual(s["spark"][23], 5.0)
        self.assertEqual(len(s["spark"]), 24)


class ReadingsTableTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_row_per_bucket_and_backfill(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "rf.db"):
            await db.init_db()
            # Raw log from before the upgrade -> taken over once.
            await db.log_rf_event("Nexus-TH", "RF:Nexus-TH:21", -10.0, {"model": "Nexus-TH", "id": 21, "temperature_C": 3.1, "humidity": 77})
            await db.log_rf_event("Nexa-Security", "RF:Nexa-Security:1", -9.0, {"model": "Nexa-Security", "id": 1, "state": "ON"})
            self.assertEqual(await db.backfill_rf_readings(), 1)
            self.assertEqual(await db.backfill_rf_readings(), 0)    # only once
            t = datetime.now().replace(second=0, microsecond=0)
            t = t.replace(minute=t.minute - t.minute % 5) + timedelta(minutes=10)
            await db.save_rf_reading("RF:Nexus-TH:21", {"temperature": 4.0}, -11.0, t + timedelta(seconds=10))
            await db.save_rf_reading("RF:Nexus-TH:21", {"temperature": 4.2}, -11.0, t + timedelta(minutes=3))
            rows = await db.get_rf_readings(datetime.now() - timedelta(days=1), "RF:Nexus-TH:21")
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[-1]["values"], {"temperature": 4.2})
            self.assertEqual(rows[-1]["ts"], t)

    async def test_note_title_names_a_station(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "n.db"):
            await db.init_db()
            await db.upsert_device("RF:Nexus-TH:21", friendly_name="Nexus-TH 21", bt_type="rf")
            await db.set_device_notes("RF:Nexus-TH:21", "  Veranda\nby the door")
            self.assertEqual(await db.get_device_note_titles(["RF:Nexus-TH:21", "RF:x:1"]), {"RF:Nexus-TH:21": "Veranda"})


if __name__ == "__main__":
    unittest.main()
