"""Fieldwatch catalogs 115-118 (review 2026-11-25)."""

import unittest

from bluewatch import classifier as c
from bluewatch import wifi


def classify(**kw):
    return c.classify_device(kw.pop("vendor", None), **kw)


def beacon(bssid: str, ssid: str, ies=None) -> wifi.Frame:
    return wifi.Frame(subtype=wifi.SUBTYPE_BEACON, addr1="FF:FF:FF:FF:FF:FF", addr2=bssid, addr3=bssid,
                      channel=6, ssid=ssid, security="protected", ies=[(0, ssid.encode())] + (ies or []))


def wifi_type(ssid: str, ies=None):
    hit, _ = wifi.WifiWatch().feed(beacon("12:34:56:00:00:01", ssid, ies), 0)
    return c.classify_wifi(hit.tags) if hit else None


class CatalogBleTest(unittest.TestCase):
    def test_names(self):
        cases = {
            "WirelessONE-12": c.TYPE_VEHICLE, "DL-ABCDE12345": c.TYPE_VEHICLE, "DEI-1234": c.TYPE_VEHICLE,
            "LCIRemote01": c.TYPE_VEHICLE, "ArrowQ 7": c.TYPE_VEHICLE, "Kia K5": c.TYPE_VEHICLE,
            "AABL12345": c.TYPE_VEHICLE, "SmartSolar HQ2240": c.TYPE_VEHICLE,
            "BlueParrott B450": c.TYPE_HEADPHONES, "No Connect TB Stealth": c.TYPE_HEADPHONES,
            "OontZ Angle 3": c.TYPE_SPEAKER, "Sennheiser AMBEO Soundbar": c.TYPE_SPEAKER,
            "DREO Fan": c.TYPE_SMART_HOME, "ALPHA HWR 1": c.TYPE_SMART_HOME, "LEDnetWF02": c.TYPE_SMART_HOME,
            "LHB-1A2B3C4D": c.TYPE_SMART_HOME, "Rinnai RX199": c.TYPE_SMART_HOME, "TM5040 12": c.TYPE_SMART_HOME,
            "Kuna 1": c.TYPE_CAMERA, "VIVINT-HUB-12": c.TYPE_CAMERA, "iTAG": c.TYPE_TRACKER,
            "ResMed 12345": c.TYPE_HEALTH, "PORKCHOP": c.TYPE_ATTACK, "M5PORKCHOP-1": c.TYPE_ATTACK,
        }
        for name, want in cases.items():
            with self.subTest(name=name):
                self.assertEqual(classify(name=name), want)
        for name in ("iTAG Pro", "DL-123", "Nokia 3310", "PORKCHOPS"):
            with self.subTest(name=name):
                self.assertNotIn(classify(name=name), (c.TYPE_TRACKER, c.TYPE_VEHICLE, c.TYPE_ATTACK))

    def test_company_ids(self):
        for cid, want in {0x01A5: c.TYPE_SMART_HOME, 0x038D: c.TYPE_HEALTH, 0x0494: c.TYPE_HEADPHONES,
                          0x086F: c.TYPE_VEHICLE, 0x02E1: c.TYPE_VEHICLE, 0x0DE8: c.TYPE_CAMERA}.items():
            with self.subTest(cid=hex(cid)):
                self.assertEqual(classify(manufacturer_data={cid: b"\x01\x02"}), want)


class CatalogWifiTest(unittest.TestCase):
    def test_ssids(self):
        cases = {
            "WIFI_UFO_12ab": c.TYPE_DRONE, "FLY-UFO-1234": c.TYPE_DRONE, "EZLYNK_12": c.TYPE_VEHICLE,
            "Kia_1234": c.TYPE_VEHICLE, "REDTIGER-F7N": c.TYPE_VEHICLE, "VIOFOA139": c.TYPE_VEHICLE,
            "SmartLife-1A2B": c.TYPE_SMART_HOME, "net_ac_12AB": c.TYPE_SMART_HOME,
            "UDM Setup 1": c.TYPE_NETWORK, "HughesNet12": c.TYPE_NETWORK, "Cafe_TOAST": c.TYPE_NETWORK,
            "porkchop": c.TYPE_ATTACK,
        }
        for ssid, want in cases.items():
            with self.subTest(ssid=ssid):
                self.assertEqual(wifi_type(ssid), want)
        for ssid in ("SmartLife-12345", "net", "Nokia_1", "TOAST"):
            with self.subTest(ssid=ssid):
                self.assertIsNone(wifi_type(ssid))

    def test_porkchop_vendor_element(self):
        self.assertEqual(wifi_type("x", [(wifi.IE_VENDOR, b"PRK\x01")]), c.TYPE_ATTACK)


if __name__ == "__main__":
    unittest.main()
