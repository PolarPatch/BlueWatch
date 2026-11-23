"""Signature confidence grades (classifier.classify_device_detail) and the
minimum-confidence filter for type alerts."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bluewatch.classifier import (HIGH, LOW, MEDIUM, TYPE_DRONE, TYPE_PHONE, TYPE_SKIMMER,
                                  TYPE_TRACKER, TYPE_UNKNOWN, classify_device, classify_device_detail)

APPLE_FINDMY = {0x004C: bytes([0x12, 0x19]) + bytes(25)}
REMOTE_ID = {"0000fffa-0000-1000-8000-00805f9b34fb": b"\x0d" + bytes(25)}


class GradeTests(unittest.TestCase):
    def test_exact_protocols_are_high(self):
        self.assertEqual(classify_device_detail(None, service_data=REMOTE_ID)[:2], (TYPE_DRONE, HIGH))
        self.assertEqual(classify_device_detail(None, manufacturer_data=APPLE_FINDMY)[:2], (TYPE_TRACKER, HIGH))

    def test_name_words_and_guesses_are_low(self):
        self.assertEqual(classify_device_detail(None, "Steve's iPhone")[:2], (TYPE_PHONE, LOW))
        self.assertEqual(classify_device_detail(None, "HC-05")[:2], (TYPE_SKIMMER, LOW))

    def test_generic_sig_service_is_medium(self):
        self.assertEqual(classify_device_detail(None, None, ["0000180d-0000-1000-8000-00805f9b34fb"])[1], MEDIUM)

    def test_wifi_tags(self):
        self.assertEqual(classify_device_detail(None, None, ["wifi-sig:dji-droneid"])[1], HIGH)
        self.assertEqual(classify_device_detail(None, None, ["wifi-sig:hidden-cam-ssid"])[1], LOW)

    def test_unknown_has_no_grade(self):
        self.assertEqual(classify_device_detail(None), (TYPE_UNKNOWN, None, ""))

    def test_classify_device_matches_detail(self):
        for args in [(None, "iPhone"), ("Apple, Inc.", None), (None, "Skydio 2")]:
            self.assertEqual(classify_device(*args), classify_device_detail(*args)[0])


class AlertFloorTests(unittest.IsolatedAsyncioTestCase):
    async def test_min_confidence_filters_type_alerts(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "t.db"):
            await db.init_db()
            for _ in range(2):   # heard twice: a single advert never alerts
                await db.upsert_device("AA:00:00:00:00:01", friendly_name="HC-05")      # skimmer, low
                await db.upsert_device("AA:00:00:00:00:02", friendly_name="Skydio 2")   # drone, medium
            created = await db.record_type_alerts(["skimmer", "drone"], min_confidence="high")
            open_alerts = await db.get_open_type_alerts()
            self.assertEqual(created, 1)
            self.assertEqual([a["type"] for a in open_alerts], ["drone"])
            created = await db.record_type_alerts(["skimmer", "drone"], min_confidence="low")
            self.assertEqual(created, 1)

    async def test_confidence_set_by_hand_decides(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "t.db"):
            await db.init_db()
            await db.upsert_device("AA:00:00:00:00:01", friendly_name="HC-05")      # skimmer, low
            await db.upsert_device("AA:00:00:00:00:02", friendly_name="Skydio 2")   # drone, always alerts
            await db.set_device_confidence("AA:00:00:00:00:01", "high")
            await db.set_device_confidence("AA:00:00:00:00:02", "low")
            self.assertEqual((await db.get_device("AA:00:00:00:00:01")).manual_confidence, "high")
            created = await db.record_type_alerts(["skimmer", "drone"], min_confidence="high")
            self.assertEqual([a["type"] for a in await db.get_open_type_alerts()], ["skimmer"])
            self.assertEqual(created, 1)
            await db.set_device_confidence("AA:00:00:00:00:02", None)   # back to auto
            self.assertIsNone((await db.get_device("AA:00:00:00:00:02")).manual_confidence)
            with self.assertRaises(ValueError):
                await db.set_device_confidence("AA:00:00:00:00:02", "green")

    async def test_one_advert_is_not_enough(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "t.db"):
            await db.init_db()
            await db.upsert_device("AA:00:00:00:00:01", friendly_name="HC-05")      # skimmer, heard once
            await db.upsert_device("AA:00:00:00:00:02", friendly_name="Skydio 2")   # drone: at once
            self.assertEqual(await db.record_type_alerts(["skimmer", "drone"]), 1)
            await db.upsert_device("AA:00:00:00:00:01", friendly_name="HC-05")      # second hit
            self.assertEqual(await db.record_type_alerts(["skimmer", "drone"]), 1)


if __name__ == "__main__":
    unittest.main()
