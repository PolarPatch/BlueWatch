"""AntiHunter review 3 (2026-11-22): SIG type table, Meshtastic over mDNS,
malformed ESP32 adverts and the rotation handover check."""

import unittest

from bluewatch import classifier as c
from bluewatch import esp32_scanner, sigtypes


def _uuid(short: int) -> str:
    return f"0000{short:04x}-0000-1000-8000-00805f9b34fb"


class SigTypes(unittest.TestCase):
    def test_member_uuid_in_list(self):
        self.assertEqual(c.classify_device(None, service_uuids=[_uuid(0xFD3A)]), c.TYPE_CAMERA)  # Verkada

    def test_member_uuid_as_service_data(self):
        self.assertEqual(c.classify_device(None, service_data={_uuid(0xFEBC): b"\x01"}), c.TYPE_HEALTH)  # Dexcom

    def test_company_fallback(self):
        self.assertEqual(c.classify_device(None, manufacturer_data={0x0E25: b"\x00"}), c.TYPE_CAMERA)  # Hikvision
        self.assertEqual(c.classify_device(None, manufacturer_data={0x04EC: b"\x00"}), c.TYPE_RADIO)  # Motorola Solutions

    def test_registry_corrections(self):
        self.assertEqual(sigtypes.SIG_COMPANY_TYPES[0x0043], c.TYPE_VEHICLE)  # Parrot Automotive, not a drone
        self.assertEqual(sigtypes.SIG_COMPANY_TYPES[0x0089], c.TYPE_HEALTH)   # GN Hearing
        self.assertNotIn(0xFD44, sigtypes.SIG_UUID_TYPES)
        self.assertNotIn(0xFD59, sigtypes.SIG_UUID_TYPES)

    def test_specific_rules_still_win(self):
        # Meshtastic's own 128-bit UUID decides before the SIG fallback.
        self.assertEqual(
            c.classify_device(None, service_uuids=["6ba1b218-15a8-461f-9fa8-5dcae273eafd", _uuid(0xFE07)]),
            c.TYPE_MESH,
        )

    def test_uuid_names(self):
        self.assertIn("Motorola Solutions", c.get_uuid_names([_uuid(0xFD8E)]))

    def test_all_types_are_known(self):
        known = set(c.TYPE_LABELS)
        for t, _ in sigtypes.SIG_UUID_TYPES.values():
            self.assertIn(t, known)
        for t in sigtypes.SIG_COMPANY_TYPES.values():
            self.assertIn(t, known)


class MeshtasticMdns(unittest.TestCase):
    def test_meshtastic_service(self):
        self.assertEqual(c.classify_device(None, "Meshtastic.local", ["_meshtastic._tcp"]), c.TYPE_MESH)


class MalformedAdverts(unittest.TestCase):
    def test_good_advert(self):
        self.assertIsNone(esp32_scanner.parse_ad_structures("020106")["malformed"])

    def test_length_past_end(self):
        self.assertEqual(esp32_scanner.parse_ad_structures("0aff4c00")["malformed"], "length field past the end")

    def test_overlong(self):
        self.assertEqual(esp32_scanner.parse_ad_structures("00" * 255)["malformed"], "payload over 254 bytes")

    def test_tag_makes_attack(self):
        self.assertEqual(c.classify_device(None, service_uuids=[esp32_scanner.MALFORMED_TAG]), c.TYPE_ATTACK)


class RotationMatch(unittest.TestCase):
    def test_single_close_match(self):
        m = c.pick_rotation_match([{"mac": "a", "gap_s": 20, "last_rssi": -60}], -62)
        self.assertEqual(m["mac"], "a")

    def test_rssi_jump_rejected(self):
        self.assertIsNone(c.pick_rotation_match([{"mac": "a", "gap_s": 20, "last_rssi": -40}], -80))

    def test_ambiguous_rejected(self):
        cands = [{"mac": "a", "gap_s": 20, "last_rssi": -60}, {"mac": "b", "gap_s": 30, "last_rssi": -61}]
        self.assertIsNone(c.pick_rotation_match(cands, -60))

    def test_clear_winner(self):
        cands = [{"mac": "a", "gap_s": 15, "last_rssi": -60}, {"mac": "b", "gap_s": 900, "last_rssi": -70}]
        self.assertEqual(c.pick_rotation_match(cands, -60)["mac"], "a")


if __name__ == "__main__":
    unittest.main()
