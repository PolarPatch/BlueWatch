import unittest

from bluewatch.livesignal import LiveSignal


class LiveSignalTest(unittest.TestCase):
    def test_only_watched_devices_are_recorded(self):
        live = LiveSignal()
        live.note("AA:BB:CC:DD:EE:FF", -60, "ble", 1.0)
        live.watch("aa:bb:cc:dd:ee:ff", 2.0)
        live.note("AA:BB:CC:DD:EE:00", -60, "ble", 2.5)
        for i in range(20):
            live.note("AA:BB:CC:DD:EE:FF", -60 - (i % 3), "ble", 3.0 + i * 0.5)
        snap = live.snapshot("AA:BB:CC:DD:EE:FF", 13.0)
        self.assertEqual(len(snap["samples"]), 20)
        self.assertEqual(snap["stats"]["peak"], -60)
        self.assertEqual(snap["stats"]["floor"], -62)
        self.assertEqual(snap["stats"]["state"], "steady")
        self.assertEqual(snap["paths"][0]["path"], "ble")
        self.assertEqual(live.snapshot("AA:BB:CC:DD:EE:00", 13.0)["samples"], [])

    def test_closer_further_quiet(self):
        live = LiveSignal()
        live.watch("M", 0)
        for i in range(30):
            live.note("M", -80 if i < 20 else -60, "ble", i)
        self.assertEqual(live.snapshot("M", 30)["stats"]["state"], "closer")
        self.assertEqual(live.snapshot("M", 50)["stats"]["state"], "quiet")

    def test_paths_per_ear(self):
        live = LiveSignal()
        live.watch("M", 0)
        live.note("M", -70, "ble", 1)
        live.note("M", -50, "ear:3:Garage", 1)
        paths = live.snapshot("M", 2)["paths"]
        self.assertEqual([p["path"] for p in paths], ["ear:3:Garage", "ble"])

    def test_watch_lapses(self):
        live = LiveSignal()
        live.watch("M", 0)
        live.watch("N", 200)
        live.note("M", -70, "ble", 201)
        self.assertEqual(live.snapshot("M", 202)["samples"], [])
        self.assertFalse(live.snapshot("M", 202)["watching"])


if __name__ == "__main__":
    unittest.main()
