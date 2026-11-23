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
        self.assertEqual(roles, {"rtl:00000001": "rtl433", "hackrf:abcd": "rtl433-868", "rtl:00000002": "rtl433-868"})
        roles = dict((d.key, r) for d, r in sdr.plan(devs, {"rtl:00000001": "sweep", "hackrf:abcd": "rtl433"}))
        self.assertEqual(roles["rtl:00000001"], "rtl433")     # an old saved "sweep" falls back
        self.assertEqual(roles["hackrf:abcd"], "rtl433")
        self.assertEqual(devs[1].rtl433_device_arg(), "driver=hackrf,serial=abcd")
        self.assertEqual(devs[0].rtl433_device_arg(), ":00000001")


if __name__ == "__main__":
    unittest.main()
