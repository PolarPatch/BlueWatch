"""Several SDRs with a job each, receive only (sdr.py)."""

import tempfile
import unittest
from pathlib import Path

from bluewatch import sdr


def fake_usb(root: Path, name: str, vid: str, pid: str, serial: str = "") -> None:
    d = root / name
    d.mkdir()
    (d / "idVendor").write_text(vid)
    (d / "idProduct").write_text(pid)
    if serial:
        (d / "serial").write_text(serial)


class ReceiveOnlyTest(unittest.TestCase):
    def test_transmit_tools_refused(self):
        for tool in ("hackrf_transfer", "/usr/bin/hackrf_transfer", "rtl_tcp", "bash", "python3"):
            with self.subTest(tool=tool):
                with self.assertRaises(sdr.TransmitRefused):
                    sdr.rx_command([tool, "-t", "x.iq"])
        self.assertEqual(sdr.rx_command(["rtl_433", "-F", "json"])[0], "rtl_433")

    def test_sweep_command_is_receive_tool(self):
        argv = sdr.sweep_command("0000000000000000abcd")
        self.assertEqual(argv[0], "hackrf_sweep")
        self.assertIn("5640:5960", " ".join(argv).replace(" -f ", " "))


class DiscoverPlanTest(unittest.TestCase):
    def test_discover_and_default_roles(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            fake_usb(root, "1-1", "0bda", "2838", "00000001")
            fake_usb(root, "1-2", "1d50", "6089", "abcd")
            fake_usb(root, "1-3", "0bda", "2838", "00000002")
            fake_usb(root, "1-4", "303a", "4001", "x")
            devs = sdr.discover(str(root))
        self.assertEqual([d.key for d in devs], ["rtl:00000001", "hackrf:abcd", "rtl:00000002"])
        roles = dict((d.key, r) for d, r in sdr.plan(devs, {}))
        self.assertEqual(roles, {"rtl:00000001": "rtl433", "hackrf:abcd": "sweep", "rtl:00000002": "rtl433-868"})
        roles = dict((d.key, r) for d, r in sdr.plan(devs, {"rtl:00000001": "sweep", "hackrf:abcd": "rtl433-868"}))
        self.assertEqual(roles["rtl:00000001"], "rtl433")     # an RTL-SDR cannot sweep
        self.assertEqual(roles["hackrf:abcd"], "rtl433-868")
        self.assertEqual(devs[1].rtl433_device_arg(), "driver=hackrf,serial=abcd")
        self.assertEqual(devs[0].rtl433_device_arg(), ":00000001")


class SweepTest(unittest.TestCase):
    def row(self, lo_mhz, dbs, width_hz=250000):
        return f"2026-11-23, 01:00:00, {int(lo_mhz*1e6)}, {int(lo_mhz*1e6 + width_hz*len(dbs))}, {width_hz}, 20, " + ", ".join(str(x) for x in dbs)

    def test_fpv_carrier_found(self):
        m = sdr.SweepMonitor()
        dbs = [-80.0] * 200
        for i in range(80, 140):          # 15 MHz wide, 30 dB over the floor
            dbs[i] = -50.0
        m.feed(self.row(5700, dbs), now=0)
        m.feed(self.row(5700, [-80.0] * 4), now=6)
        hits = m.take_fpv()
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0]["center_mhz"], 5727.4, delta=1)

    def test_jamming_after_baseline(self):
        m = sdr.SweepMonitor(threshold_db=10, min_seconds=60)
        t = 0
        for _ in range(70):
            m.feed(self.row(433.0, [-90.0] * 8), now=t); t += 5
        for _ in range(20):
            m.feed(self.row(433.0, [-70.0] * 8), now=t); t += 5
        ev = m.take_events()
        self.assertTrue(ev and ev[0]["band"] == "433")


if __name__ == "__main__":
    unittest.main()
