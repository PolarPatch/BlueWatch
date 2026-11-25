"""Scrying Glass CYD and HaleHound SD cards (review 2026-11-25)."""

import unittest

from bluewatch import classifier as c
from bluewatch import gattnames, wifi


def wifi_type(bssid: str, ssid: str = "x"):
    f = wifi.Frame(subtype=wifi.SUBTYPE_BEACON, addr1="FF:FF:FF:FF:FF:FF", addr2=bssid, addr3=bssid,
                   channel=6, ssid=ssid, security="protected", ies=[(0, ssid.encode())])
    hit, _ = wifi.WifiWatch().feed(f, 0)
    return c.classify_wifi(hit.tags) if hit else None


def remote_id_serial(serial: str) -> dict:
    msg = bytes([0x02, 0x12]) + serial.encode().ljust(20, b"\0") + b"\0\0\0"
    return c.decode_drone_remote_id({"0000fffa-0000-1000-8000-00805f9b34fb": bytes([0x0D, 0x01]) + msg})


class SdCardTest(unittest.TestCase):
    def test_wifi_ouis(self):
        self.assertEqual(wifi_type("34:91:F0:00:00:01"), c.TYPE_DRONE)
        self.assertEqual(wifi_type("5C:D5:B5:00:00:01"), c.TYPE_DRONE)
        self.assertEqual(wifi_type("18:7F:88:00:00:01"), c.TYPE_CAMERA)
        self.assertEqual(wifi_type("00:11:6E:00:00:01"), c.TYPE_VEHICLE)
        self.assertEqual(wifi_type("00:04:7D:00:00:01"), c.TYPE_RADIO)
        self.assertEqual(wifi_type("80:AA:1C:00:00:01"), c.TYPE_GLASSES)
        self.assertEqual(wifi_type("12:34:56:00:00:01", "PEPWAVE_1A2B"), c.TYPE_VEHICLE)
        # shared IEEE RA blocks stay out
        self.assertIsNone(wifi_type("EC:5B:CD:00:00:01"))

    def test_ble_names_and_vendors(self):
        self.assertEqual(c.classify_device(None, name="WM500_1A2B"), c.TYPE_RADIO)
        self.assertEqual(c.classify_device(None, name="Feniex 4200"), c.TYPE_VEHICLE)
        self.assertNotEqual(c.classify_device(None, name="WM500_XYZ1"), c.TYPE_RADIO)
        self.assertEqual(c.classify_device("Motorola Solutions Inc."), c.TYPE_RADIO)
        self.assertEqual(c.classify_device("Motorola Mobility LLC"), c.TYPE_PHONE)
        self.assertEqual(c.classify_device("Hytera Communications Co.,ltd"), c.TYPE_RADIO)

    def test_remote_id_makers(self):
        self.assertEqual(remote_id_serial("1581F1ZN00000001")["maker"], "DJI Mavic / Air / Mini / M30 / Agras")
        self.assertEqual(remote_id_serial("1748C0000001")["maker"], "Autel EVO II / Lite, Dragonfish")
        self.assertNotIn("maker", remote_id_serial("99999ABC"))

    def test_gatt_names(self):
        self.assertEqual(gattnames.name("00002a19-0000-1000-8000-00805f9b34fb"), "Battery Level")
        self.assertEqual(gattnames.name("0x180A"), "Device Information")
        self.assertEqual(gattnames.name("00001523-1212-efde-1523-785feabcd123"), "Nordic LED and Button Service")
        self.assertIsNone(gattnames.name("12345678-0000-0000-0000-000000000000"))


class EarCalibrationTest(unittest.TestCase):
    def test_parse_and_offset(self):
        from bluewatch import ears
        offs = ears.parse_offsets('{"": -6, "Kitchen": 3, "Hall": 0, "Bad": "x", "Far": 99}')
        self.assertEqual(offs, {"": -6.0, "Kitchen": 3.0, "Far": 30.0})
        self.assertEqual(ears.offset_for(offs, "Kitchen"), -3.0)
        self.assertEqual(ears.offset_for(offs, "Garage"), -6.0)
        self.assertEqual(ears.parse_offsets("not json"), {})


if __name__ == "__main__":
    unittest.main()
