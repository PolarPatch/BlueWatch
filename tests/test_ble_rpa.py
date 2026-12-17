"""BLE resolvable private addresses (top two bits of the first octet = 01)
count as rotating for identity linking, unless the prefix belongs to a
known maker. Tests from PR #13 by sbsecops, plus the maker check."""
import time
import unittest

from bluewatch import db
from bluewatch.db import _is_ble_rpa, _is_randomized_mac, _is_rotating


class BleRpaTest(unittest.TestCase):
    def setUp(self):
        self._saved = (db._OUI_PREFIXES, db._OUI_LOADED_AT)
        db._OUI_PREFIXES, db._OUI_LOADED_AT = frozenset({"6C4008"}), time.time()   # a known maker

    def tearDown(self):
        db._OUI_PREFIXES, db._OUI_LOADED_AT = self._saved

    def test_rpa_detected(self):
        for mac in ("40:11:22:33:44:01", "54:12:34:56:78:02", "68:AB:CD:EF:01:03", "71:23:45:67:89:04"):
            self.assertTrue(_is_ble_rpa(mac))
            self.assertFalse(_is_randomized_mac(mac))
            self.assertTrue(_is_rotating(mac))

    def test_non_rpa(self):
        for mac in ("00:11:22:33:44:55", "A4:00:00:00:00:01", "C4:11:22:33:44:55", "3F:FF:FF:FF:FF:FF"):
            self.assertFalse(_is_ble_rpa(mac))

    def test_malformed(self):
        for mac in ("", "speaker.local", "40:11:22:33:44", "ZZ:11:22:33:44:01"):
            self.assertFalse(_is_ble_rpa(mac))

    def test_known_maker_and_classic_not_rotating(self):
        self.assertTrue(_is_ble_rpa("6C:40:08:12:34:56"))
        self.assertFalse(_is_rotating("6C:40:08:12:34:56"))            # fixed address of a known maker
        self.assertFalse(_is_rotating("54:12:34:56:78:02", "classic"))  # classic BT has no RPAs
        self.assertTrue(_is_rotating("42:12:34:56:78:02", "classic"))   # locally administered still counts


if __name__ == "__main__":
    unittest.main()
