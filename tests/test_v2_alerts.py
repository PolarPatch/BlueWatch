"""Drone alerts, watched names and LoRaWAN operators (2026-11-22)."""

import unittest
from datetime import datetime, timedelta

from bluewatch import lorawan, watchnames, wifi
from bluewatch.notifications import DroneSwarmWatch


def lorawan_frame(devaddr: int, mtype: int = 2, fopts: int = 0) -> bytes:
    return bytes([mtype << 5]) + devaddr.to_bytes(4, "little") + bytes([fopts]) + b"\x01\x00" + b"\x00" * fopts + b"\xaa" * 4 + b"\x11\x22\x33\x44"


class LorawanTest(unittest.TestCase):
    def test_registry_loaded(self):
        self.assertGreater(len(lorawan.OPERATORS), 100)

    def test_devaddr_type_and_operator(self):
        ttn = 0x26011234            # 0x26000000/7 -> The Things Network (NetID 0x000013)
        self.assertEqual(lorawan.devaddr_type(ttn), 0)
        self.assertEqual(lorawan.operator_for(ttn).name, "The Things Network")
        lyse = 0xFC004C00 | 0x123   # FC004C00/22 -> Lyse AS
        self.assertEqual(lorawan.devaddr_type(lyse), 6)
        self.assertEqual(lorawan.operator_for(lyse).name, "Lyse AS")
        self.assertIsNone(lorawan.operator_for(0x00001234))   # NetID 0: private

    def test_parse_rejects_join_and_short(self):
        self.assertIsNone(lorawan.parse(b"\x00" + b"\x01" * 22))           # join request
        self.assertIsNone(lorawan.parse(lorawan_frame(0x26011234)[:10]))
        self.assertIsNotNone(lorawan.parse(lorawan_frame(0x26011234)))
        self.assertIsNone(lorawan.parse(lorawan_frame(0x26011234, fopts=15)[:14]))

    def test_one_hit_per_operator_per_minute(self):
        w = lorawan.OperatorWatch()
        h = w.feed(lorawan_frame(0x26011234), -110, now=1000)
        self.assertEqual(h.key, "lorawan:0x000013")
        self.assertEqual(h.state["devices_last_hour"], 1)
        self.assertIsNone(w.feed(lorawan_frame(0x26015678), -100, now=1010))
        h = w.feed(lorawan_frame(0x26019999), -100, now=1070)
        self.assertEqual(h.state["devices_last_hour"], 3)

    def test_single_downlink_does_not_count(self):
        w = lorawan.OperatorWatch()
        self.assertIsNone(w.feed(lorawan_frame(0x26011234, mtype=3), now=0))
        self.assertIsNotNone(w.feed(lorawan_frame(0x26011234, mtype=3), now=120))


class WatchNamesTest(unittest.TestCase):
    def test_prefix_glob_and_short_lines(self):
        names = watchnames.compile_names("veh\nMy*Car\nx\n  \n")
        self.assertEqual(len(names), 2)
        self.assertEqual(watchnames.match("VEH1234", names), "veh")
        self.assertEqual(watchnames.match("my red car", names), "My*Car")
        self.assertIsNone(watchnames.match("my car is red", names))
        self.assertIsNone(watchnames.match("vehicle"[:2], names))

    def test_wifi_hit_for_watched_name(self):
        w = wifi.WifiWatch()
        w.watch_names = watchnames.compile_names("veh")
        f = wifi.Frame(subtype=wifi.SUBTYPE_BEACON, addr1="FF:FF:FF:FF:FF:FF", addr2="12:34:56:00:00:01",
                       addr3="12:34:56:00:00:01", channel=6, ssid="veh204", security="protected", ies=[(0, b"veh204")])
        hit, _ = w.feed(f, 0)
        self.assertIsNotNone(hit)
        self.assertIn("wifi-sig:watch-name", hit.tags)


class DroneSwarmTest(unittest.TestCase):
    def test_three_new_drones_in_ten_minutes(self):
        w, t = DroneSwarmWatch(), datetime(2026, 11, 22, 12, 0)
        self.assertFalse(w.seen("a", t))
        self.assertFalse(w.seen("b", t + timedelta(minutes=4)))
        self.assertTrue(w.seen("c", t + timedelta(minutes=8)))
        self.assertFalse(w.seen("d", t + timedelta(minutes=30)))


if __name__ == "__main__":
    unittest.main()


class PublishedMeshChannelsTest(unittest.TestCase):
    def test_hackercomms_key_in_table(self):
        import base64
        from bluewatch import lorasniff
        key = base64.b64decode(lorasniff.MESHTASTIC_PUBLISHED_CHANNELS[0][1])
        h = lorasniff.meshtastic_channel_hash("HackerComms", key)
        self.assertIn(("HackerComms", key), lorasniff._known_meshtastic_channels()[h])


class PopupWalkTest(unittest.TestCase):
    def test_one_address_many_products(self):
        from bluewatch.notifications import PopupWalkWatch
        w, t = PopupWalkWatch(), datetime(2026, 11, 23, 1, 0)
        self.assertEqual(w.seen("aa", b"\x07\x01\x02\x20", t), 0)
        self.assertEqual(w.seen("aa", b"\x07\x01\x0e\x20", t), 0)
        self.assertEqual(w.seen("aa", b"FP\x00\x01\x02", t), 0)
        self.assertEqual(w.seen("aa", b"FP\x00\x01\x02", t), 0)          # same product again
        self.assertEqual(w.seen("aa", b"\x07\x01\x0a\x20", t), 4)
        self.assertEqual(w.seen("aa", b"\x07\x01\x0b\x20", t), 0)        # alerted once
        self.assertEqual(w.seen("bb", b"\x07\x01\x02\x20", t), 0)


class KismetStyleWifiTest(unittest.TestCase):
    def beacon(self, bssid, ssid_raw, tsf=0):
        return wifi.Frame(subtype=wifi.SUBTYPE_BEACON, addr1="FF:FF:FF:FF:FF:FF", addr2=bssid, addr3=bssid, channel=6,
                          ssid=ssid_raw.decode("utf-8", "replace"), security="protected", ies=[(0, ssid_raw)],
                          tsf=tsf.to_bytes(8, "little"))

    def test_long_and_format_ssids(self):
        w = wifi.WifiWatch()
        _, ev = w.feed(self.beacon("12:00:00:00:00:01", b"A" * 40), 0)
        self.assertEqual(ev.kind, "malformed_beacon")
        _, ev = w.feed(self.beacon("12:00:00:00:00:02", b"hi%n%n%n"), 0)
        self.assertEqual(ev.kind, "malformed_beacon")

    def test_tsf_jumps(self):
        w, ev, t = wifi.WifiWatch(), None, 0.0
        for i in range(10):
            tsf = 500_000_000 + i * 102_400 if i % 2 == 0 else 100_000_000 + i * 102_400
            _, e = w.feed(self.beacon("12:00:00:00:00:03", b"Home", tsf), t)
            ev = ev or (e if e and e.kind == "bssid_spoof" else None)
            t += 0.1
        self.assertIsNotNone(ev)
        w2 = wifi.WifiWatch()
        for i in range(10):
            _, e = w2.feed(self.beacon("12:00:00:00:00:04", b"Home", 500_000_000 + i * 102_400), i * 0.1)
            self.assertFalse(e and e.kind == "bssid_spoof")
