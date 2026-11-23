import unittest

from bluewatch.livesignal import LiveSignal, smooth


class SmoothTests(unittest.TestCase):
    def test_single_spike_is_taken_out(self):
        raw = [(i * 0.2, -70.0) for i in range(20)]
        raw[10] = (2.0, -40.0)                      # one corrupted, too-strong packet
        out = smooth(raw)
        self.assertLess(max(v for _, v in out), -68)

    def test_follows_a_real_change(self):
        raw = [(i * 0.2, -80.0) for i in range(20)] + [(4 + i * 0.2, -60.0) for i in range(30)]
        self.assertAlmostEqual(smooth(raw)[-1][1], -60, delta=1.5)

    def test_after_a_gap_the_first_sample_moves_at_most_8_db(self):
        raw = [(i * 0.2, -80.0) for i in range(10)] + [(5.0, -50.0)]
        out = smooth(raw)
        self.assertLessEqual(out[-1][1] - out[-2][1], 8.0 + 1e-9)

    def test_long_silence_starts_over(self):
        raw = [(0.0, -80.0), (30.0, -50.0)]
        self.assertEqual(smooth(raw)[-1][1], -50.0)

    def test_snapshot_has_smoothed_now_and_raw(self):
        live = LiveSignal()
        for i in range(20):
            live.note("AA:BB:CC:DD:EE:FF", -40 if i == 15 else -70, "ble", i * 0.2)
        snap = live.snapshot("AA:BB:CC:DD:EE:FF", now=4.0)
        self.assertEqual(snap["stats"]["now"], -70)
        self.assertTrue(snap["smooth"])
        self.assertEqual(snap["paths"][0]["rssi"], -70)


if __name__ == "__main__":
    unittest.main()
