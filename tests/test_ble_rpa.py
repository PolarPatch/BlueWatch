"""BLE resolvable private addresses (top two bits of the first octet = 01) count as rotating for identity linking."""
from bluewatch.db import _is_ble_rpa, _is_randomized_mac


def test_rpa_detected():
    # Example RPAs (first octet 0x40-0x7F) that are not locally administered, like the rotations
    # seen from a soundbar and a smart display.
    for mac in ("40:11:22:33:44:01", "54:12:34:56:78:02", "68:AB:CD:EF:01:03", "71:23:45:67:89:04"):
        assert _is_ble_rpa(mac)
        assert not _is_randomized_mac(mac)


def test_non_rpa():
    for mac in ("00:11:22:33:44:55", "A4:00:00:00:00:01", "C4:11:22:33:44:55", "3F:FF:FF:FF:FF:FF"):
        assert not _is_ble_rpa(mac)


def test_malformed():
    for mac in ("", "speaker.local", "40:11:22:33:44", "ZZ:11:22:33:44:01"):
        assert not _is_ble_rpa(mac)
