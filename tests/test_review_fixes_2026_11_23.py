"""Fixes from the 2026-11-23 review: shared RTL-SDR serials, the lighter
sweep, learned quiet hours, the mesh message board, never-store leaks and
repeated malformed adverts."""

import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from bluewatch import perimeter, sdr
from bluewatch.meshlog import MeshLogManager, MeshMessage


def _usb(root: Path, name: str, vid: str, pid: str, serial: str, bus: int, dev: int) -> None:
    d = root / name
    d.mkdir()
    for k, v in (("idVendor", vid), ("idProduct", pid), ("serial", serial), ("product", "RTL2838UHIDIR"),
                 ("busnum", str(bus)), ("devnum", str(dev))):
        (d / k).write_text(v + "\n")


class SharedSerialTests(unittest.TestCase):
    def test_two_dongles_with_the_factory_serial_are_kept_apart(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            _usb(root, "1-1.3", "0bda", "2838", "00000001", 1, 9)
            _usb(root, "1-1.2", "0bda", "2838", "00000001", 1, 5)
            devs = sdr.discover(str(root))
        self.assertEqual(len({d.key for d in devs}), 2)
        by_port = {d.port: d for d in devs}
        self.assertEqual(by_port["1-1.2"].key, "rtl:usb-1-1.2")
        self.assertEqual(by_port["1-1.2"].rtl433_device_arg(), "0")    # lower address = first for librtlsdr
        self.assertEqual(by_port["1-1.3"].rtl433_device_arg(), "1")
        roles = [r for _, r in sdr.plan(devs, {})]
        self.assertEqual(sorted(roles), ["rtl433", "rtl433-868"])
        self.assertEqual(sdr.free_serial(devs), "00000002")

    def test_unique_serials_keep_the_old_key(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            _usb(root, "1-1.2", "0bda", "2838", "00000001", 1, 5)
            _usb(root, "1-1.3", "0bda", "2838", "00000002", 1, 9)
            devs = sdr.discover(str(root))
        self.assertEqual(sorted(d.key for d in devs), ["rtl:00000001", "rtl:00000002"])
        self.assertTrue(all(d.rtl433_device_arg().startswith(":") for d in devs))

    def test_eeprom_command_is_checked(self):
        self.assertEqual(sdr.eeprom_command(1, "00000002"), ["rtl_eeprom", "-d", "1", "-s", "00000002"])
        with self.assertRaises(ValueError):
            sdr.eeprom_command(0, "00; rm -rf /")


class SweepTests(unittest.TestCase):
    def _row(self, lo_hz, dbs, width=250000):
        return f"2026-11-23, 10:00:00, {lo_hz}, {lo_hz + len(dbs) * width}, {width}, 20, " + ", ".join(str(x) for x in dbs)

    def test_floor_and_fpv_from_folded_bins(self):
        m = sdr.SweepMonitor()
        t0 = 1000.0
        m._last_close = t0
        for sweep in range(3):
            for lo in range(5640, 5960, 5):
                dbs = [-90.0] * 20
                if 5730 <= lo < 5745:
                    dbs = [-60.0] * 20          # a 15 MHz carrier
                m.feed(self._row(lo * 1_000_000, dbs), now=t0 + sweep)
        m.feed(self._row(5640 * 1_000_000, [-90.0] * 20), now=t0 + 6)
        band = m.bands["5800"]
        self.assertEqual(band.floor, -90.0)
        self.assertEqual(band.peak, -60.0)
        self.assertTrue(m.fpv and 5735 <= m.fpv[-1]["center_mhz"] <= 5740)

    def test_row_outside_every_band_is_ignored(self):
        m = sdr.SweepMonitor()
        m.feed(self._row(3_000_000_000, [-50.0] * 20), now=1.0)
        self.assertTrue(all(not acc for acc in m._acc.values()))


class QuietHoursTests(unittest.TestCase):
    def test_parse_rejects_nonsense(self):
        self.assertIsNone(perimeter.parse_quiet("x-y"))
        self.assertIsNone(perimeter.parse_quiet("25-06"))
        self.assertIsNone(perimeter.parse_quiet("06-06"))
        self.assertEqual(perimeter.parse_quiet("23-6"), (23, 6))

    def test_bad_text_falls_back_to_default(self):
        self.assertTrue(perimeter.in_quiet_hours(2, "x-y"))
        self.assertFalse(perimeter.in_quiet_hours(14, "x-y"))

    def test_learned_from_traffic(self):
        per_hour = [40.0] * 24
        for h in (0, 1, 2, 3, 4, 5):
            per_hour[h] = 5.0
        per_hour[23] = 8.0
        self.assertEqual(perimeter.learn_quiet(per_hour), "23-06")
        per_hour = [40.0] * 24
        for h in (1, 2, 3, 4, 5, 6):
            per_hour[h] = 3.0
        self.assertEqual(perimeter.learn_quiet(per_hour), "01-07")

    def test_no_data_gives_default(self):
        self.assertEqual(perimeter.learn_quiet([0.0] * 24), "23-06")
        self.assertEqual(perimeter.learn_quiet([10.0] * 24), "23-06")


class MessageBoardTests(unittest.IsolatedAsyncioTestCase):
    async def test_repeat_of_own_reply_is_counted_not_stored(self):
        stored, repeats = [], []

        async def store(msg):
            stored.append(msg)
            return len(stored)

        async def on_repeat(row_id):
            repeats.append(row_id)

        async def targets():
            return {}

        mgr = MeshLogManager(targets, store, on_repeat=on_repeat)
        sent = MeshMessage(network="meshtastic", channel="LongFast", channel_idx=-1, text="hello",
                           sender_id="!0000beef", sender_name="BlueWatch (sent)")
        mgr.note_sent(sent, 42, "BlueWatch")
        echo = MeshMessage(network="meshtastic", channel="LongFast", channel_idx=0, text="hello",
                           sender_id="!0000beef", sender_name="BlueWatch")
        self.assertIsNotNone(mgr._seen(echo))
        self.assertEqual(mgr._seen(echo)[1], 42)


class MalformedTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_broken_advert_is_not_an_attack_tool(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "m.db"):
            await db.init_db()
            mac = "C0:00:00:00:00:01"
            for _ in range(9):
                await db.upsert_device(mac, service_uuids=["0000180f-0000-1000-8000-00805f9b34fb"])
            await db.upsert_device(mac, service_uuids=[db.MALFORMED_TAG])
            d = await db.get_device(mac)
            self.assertNotIn(db.MALFORMED_TAG, d.service_uuids)
            self.assertNotEqual(d.auto_type, "attack")
            fuzz = "C0:00:00:00:00:02"
            for _ in range(4):
                await db.upsert_device(fuzz, service_uuids=[db.MALFORMED_TAG])
            d = await db.get_device(fuzz)
            self.assertEqual(d.auto_type, "attack")

    async def test_never_store_covers_ears_and_purge(self):
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "x.db"):
            await db.init_db()
            mac = "D0:00:00:00:00:09"
            await db.upsert_device(mac, friendly_name="Neighbour")
            await db.record_type_alerts([], 5)
            db.EXCLUDE.load(mac)
            try:
                await db.record_ear_heard([(mac, 1, "hci0", 0, -60, -60, 1)])
                self.assertGreaterEqual(await db.delete_excluded_devices(), 1)
                import aiosqlite
                async with aiosqlite.connect(db.DB_PATH) as c:
                    for table in ("devices", "sightings", "hourly_seen", "ear_heard", "type_alerts"):
                        async with c.execute(f"SELECT COUNT(*) FROM {table} WHERE mac = ?", (mac,)) as cur:
                            self.assertEqual((await cur.fetchone())[0], 0, table)
            finally:
                db.EXCLUDE.load("")


if __name__ == "__main__":
    unittest.main()
