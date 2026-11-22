"""Mesh replies: packets, frequencies, limits (meshtx.py)."""

import unittest

from bluewatch import lorasniff, meshlog, meshtx


class MeshTxTest(unittest.TestCase):
    def test_meshtastic_roundtrip(self):
        pkt = meshtx.meshtastic_text(0x1234ABCD, "LongFast", "hello mesh")
        msg = lorasniff.MeshtasticDecoder().decode(pkt)
        self.assertEqual((msg.text, msg.sender_id, msg.channel), ("hello mesh", "!1234abcd", "LongFast"))

    def test_nodeinfo_teaches_the_name(self):
        d = lorasniff.MeshtasticDecoder()
        self.assertIsNone(d.decode(meshtx.meshtastic_nodeinfo(0x1234ABCD, "LongFast", "BlueWatch Tromsø", "BW")))
        self.assertEqual(d.decode(meshtx.meshtastic_text(0x1234ABCD, "LongFast", "hi")).sender_name, "BlueWatch Tromsø")

    def test_meshcore_roundtrip_public_and_hashtag(self):
        msg = lorasniff.MeshCoreDecoder().decode(meshtx.meshcore_group_text("BW", "hei"))
        self.assertEqual((msg.sender_name, msg.text, msg.channel), ("BW", "hei", "Public"))
        secret = lorasniff.meshcore_hashtag_secret("#norway")
        msg = lorasniff.MeshCoreDecoder(["#norway"]).decode(meshtx.meshcore_group_text("BW", "hei", secret=secret))
        self.assertEqual(msg.channel, "#norway")

    def test_frequencies(self):
        self.assertEqual(meshtx.meshtastic_frequency("EU_868", "LongFast"), 869.525)
        self.assertEqual(meshtx.meshtastic_frequency("US", "LongFast"), 906.875)
        r = meshtx.radio_settings({"region": "EU"})
        self.assertEqual(r["meshcore"].command(), "def meshcore 869.6180 62.5 8 8 12 8")
        r = meshtx.radio_settings({"region": "OTHER", "custom_meshtastic": {"freq": 433.875, "bw": 250, "sf": 11, "cr": 5}})
        self.assertEqual(list(r), ["meshtastic"])

    def test_budget(self):
        b = meshtx.TxBudget(10)
        self.assertIsNone(b.check(500, now=0)); b.spend(500, now=0)
        self.assertIn("wait", b.check(500, now=2))
        for t in range(10, 3600, 10):
            if b.check(1100, now=t) is None:
                b.spend(1100, now=t)
        self.assertIn("airtime", b.check(5000, now=3599))

    def test_airtime_reasonable(self):
        s = meshtx.radio_settings({"region": "EU"})["meshtastic"]
        self.assertTrue(300 < meshtx.airtime_ms(50, s) < 1500)


if __name__ == "__main__":
    unittest.main()


class LoraAprsTest(unittest.TestCase):
    def test_decode(self):
        m = lorasniff.decode_lora_aprs(b"<\xff\x01LA1ABC-7>APLRT1,WIDE1-1:!6939.12N/01857.20E>LoRa test", -110, 5.5)
        self.assertEqual((m.network, m.sender_name, m.channel), ("aprs", "LA1ABC-7", "APLRT1"))
        self.assertIn("LoRa test", m.text)
        self.assertIsNone(lorasniff.decode_lora_aprs(b"\x00\x01\x02garbage"))
