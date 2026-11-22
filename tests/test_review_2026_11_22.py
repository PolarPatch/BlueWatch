"""Fieldwatch catalog 114 and SquachWatch-CYD v1.46-1.50 (review 2026-11-22)."""

import unittest

from bluewatch import classifier as c
from bluewatch import wifi


def u16(x):
    return f"0000{x}-0000-1000-8000-00805f9b34fb"


def classify(**kw):
    return c.classify_device(kw.pop("vendor", None), **kw)


def beacon(bssid: str, ssid: str) -> wifi.Frame:
    return wifi.Frame(subtype=wifi.SUBTYPE_BEACON, addr1="FF:FF:FF:FF:FF:FF", addr2=bssid, addr3=bssid,
                      channel=6, ssid=ssid, security="protected", ies=[(0, ssid.encode())])


def wifi_type(bssid: str, ssid: str):
    hit, _ = wifi.WifiWatch().feed(beacon(bssid, ssid), 0)
    if hit is None:
        return None
    return c.classify_wifi(hit.tags)


class BleTest(unittest.TestCase):
    def test_meta_quest_company_id_is_not_glasses(self):
        self.assertEqual(classify(manufacturer_data={0x058E: b"\x01"}), c.TYPE_GAMING)
        self.assertEqual(classify(manufacturer_data={0x01AB: b"\x01"}), c.TYPE_GLASSES)

    def test_homepod_hey_siri(self):
        body = b"\x12\x34\x20\x55\x00\x07\x01"
        self.assertEqual(classify(manufacturer_data={0x004C: b"\x08\x07" + body}), c.TYPE_SPEAKER)
        iphone = b"\x12\x34\x20\x55\x00\x02\x01"
        self.assertNotEqual(classify(manufacturer_data={0x004C: b"\x08\x07" + iphone}), c.TYPE_SPEAKER)

    def test_catalog_114_names(self):
        cases = {
            "Cardo": c.TYPE_HEADPHONES, "FREECOM 4X": c.TYPE_HEADPHONES, "TOZO-T6": c.TYPE_HEADPHONES,
            "ELK-BLEDOM": c.TYPE_SMART_HOME, "GR-AC_1234": c.TYPE_SMART_HOME,
            "[LG_Washer]1234": c.TYPE_SMART_HOME, "LG_Speaker_SP8": c.TYPE_SPEAKER,
            "GM_PEPS_01": c.TYPE_VEHICLE, "Mazda_CX5_SPL": c.TYPE_VEHICLE, "ROVE_R2-4K": c.TYPE_VEHICLE,
            "Mentra_Live_01": c.TYPE_GLASSES, "Even G2_L_1234": c.TYPE_GLASSES,
            "RNode A1B2": c.TYPE_MESH, "Burris_BTH 35": c.TYPE_CAMERA, "Steiner LRF1535": c.TYPE_CAMERA,
        }
        for name, want in cases.items():
            with self.subTest(name=name):
                self.assertEqual(classify(name=name), want)
        self.assertNotEqual(classify(name="ROVER"), c.TYPE_VEHICLE)
        self.assertNotEqual(classify(name="RNode test"), c.TYPE_MESH)

    def test_catalog_114_company_ids_and_uuids(self):
        self.assertEqual(classify(manufacturer_data={0x0600: b"\x01"}), c.TYPE_SMART_HOME)
        self.assertEqual(classify(manufacturer_data={0x087F: b"\x01"}), c.TYPE_VEHICLE)
        self.assertEqual(classify(service_uuids=[u16("fe48")]), c.TYPE_VEHICLE)
        self.assertEqual(classify(service_uuids=["2A668FA4-2902-4468-8568-3EBE69A930A0"]), c.TYPE_VEHICLE)
        self.assertEqual(classify(service_uuids=["7A230001-5475-A6A4-654C-8431F6AD49C4"]), c.TYPE_GLASSES)
        self.assertEqual(classify(service_uuids=[u16("fe07")]), c.TYPE_SPEAKER)


class WifiTest(unittest.TestCase):
    def test_ssids(self):
        cases = {
            "ACCQ-123456-ABCDE": c.TYPE_CAMERA, "ABCD-123456-ABCDE": c.TYPE_CAMERA, "MV12345678": c.TYPE_CAMERA,
            "CLOUDCAM_1A2B": c.TYPE_CAMERA, "VIOFO_A139": c.TYPE_VEHICLE, "A229_VANTRUE_1234": c.TYPE_VEHICLE,
            "GoogleHome1234": c.TYPE_SPEAKER, "HIKMICRO_Lynx": c.TYPE_CAMERA, "Thermion2_A1B2": c.TYPE_CAMERA,
            "TBS_XF_AP_1234": c.TYPE_DRONE, "IOSiX ELD 1234": c.TYPE_VEHICLE, "MB Hotspot 12": c.TYPE_VEHICLE,
        }
        for ssid, want in cases.items():
            with self.subTest(ssid=ssid):
                self.assertEqual(wifi_type("12:34:56:00:00:01", ssid), want)
        for ssid in ("Home-123456-wifi", "MV1234", "GoogleHome", "Telenor1234"):
            with self.subTest(ssid=ssid):
                self.assertIsNone(wifi_type("12:34:56:00:00:01", ssid))

    def test_ouis(self):
        self.assertEqual(wifi_type("00:30:44:00:00:01", "Unit 12"), c.TYPE_VEHICLE)      # Cradlepoint
        self.assertEqual(wifi_type("00:16:B2:00:00:01", "x"), c.TYPE_VEHICLE)            # Lytx
        self.assertEqual(wifi_type("F0:C8:8B:00:00:01", "x"), c.TYPE_CAMERA)             # Wyze
        self.assertEqual(wifi_type("98:DA:92:00:00:01", "x"), c.TYPE_GLASSES)            # Vuzix
        self.assertEqual(wifi_type("5C:AA:FD:00:00:01", "x"), c.TYPE_SPEAKER)            # Sonos


class Review2Test(unittest.TestCase):
    """Spectacle, ESP-GlassHole, AirHound and Kismet (2026-11-23)."""

    def test_rayban_payload_on_meta_tech_id(self):
        self.assertEqual(classify(manufacturer_data={0x058E: b"\x02META_RB_GLASS\x00"}), c.TYPE_GLASSES)
        self.assertEqual(classify(manufacturer_data={0x058E: b"\x02\x03"}), c.TYPE_GAMING)

    def test_glasses_names_and_bodycam(self):
        for n in ("XREAL Air 2", "Rokid Max", "INMO Air3", "Solos AirGo3", "Echo Frames"):
            with self.subTest(n=n):
                self.assertEqual(classify(name=n), c.TYPE_GLASSES)
        self.assertEqual(classify(mac="12:20:13:AA:BB:CC"), c.TYPE_CAMERA)
        self.assertEqual(classify(name="Axon-X 1234"), c.TYPE_CAMERA)

    def test_drone_ssids_and_camera_ouis(self):
        for ssid in ("Mavic_1234", "DJI-MINI3-Pro-AB12", "TELLO-5A1B2C", "Bebop2-123", "FPV_WIFI__1A2B", "SoloLink_42"):
            with self.subTest(ssid=ssid):
                self.assertEqual(wifi_type("12:34:56:00:00:01", ssid), c.TYPE_DRONE)
        self.assertEqual(wifi_type("00:40:8C:00:00:01", "x"), c.TYPE_CAMERA)   # Axis


if __name__ == "__main__":
    unittest.main()
