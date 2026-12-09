import base64
import os
import unittest

from bluewatch import lorasniff, meshlog, meshtx


class PrivateChannelTest(unittest.TestCase):
    def test_parse_key(self):
        key = os.urandom(16)
        self.assertEqual(lorasniff.parse_channel_key(base64.b64encode(key).decode()), key)
        self.assertEqual(lorasniff.parse_channel_key(key.hex()), key)
        self.assertEqual(lorasniff.parse_channel_key(base64.b64encode(key).decode().rstrip("=")), key)
        with self.assertRaises(ValueError):
            lorasniff.parse_channel_key("not a key")
        with self.assertRaises(ValueError):
            lorasniff.parse_channel_key(base64.b64encode(os.urandom(32)).decode())   # MeshCore: 16 only
        self.assertEqual(len(lorasniff.parse_channel_key(base64.b64encode(os.urandom(32)).decode(), (16, 32))), 32)

    def test_private_channels_filter(self):
        key = os.urandom(16)
        entries = [{"network": "meshcore", "name": "Family", "key": base64.b64encode(key).decode()},
                   {"network": "meshcore", "name": "Bad", "key": "xx"},
                   {"network": "meshtastic", "name": "Hike", "key": key.hex()}]
        self.assertEqual(lorasniff.private_channels(entries, "meshcore"), [("Family", key)])
        self.assertEqual(lorasniff.private_channels(entries, "meshtastic"), [("Hike", key)])

    def test_meshcore_private_decoded_only_with_key(self):
        key = os.urandom(16)
        pkt = meshtx.meshcore_group_text("Ann", "secret plan", secret=key, timestamp=1700000000)
        self.assertIsNone(lorasniff.MeshCoreDecoder().decode(pkt))
        msg = lorasniff.MeshCoreDecoder(private=[("Family", key)]).decode(pkt)
        self.assertEqual((msg.channel, msg.sender_name, msg.text), ("Family", "Ann", "secret plan"))

    def test_meshtastic_private_decoded_only_with_key(self):
        key = os.urandom(32)
        pkt = meshtx.meshtastic_text(0x1234ABCD, "Hike", "meet at 9", key=key, packet_id=7)
        self.assertIsNone(lorasniff.MeshtasticDecoder().decode(pkt))
        msg = lorasniff.MeshtasticDecoder(private=[("Hike", key)]).decode(pkt)
        self.assertEqual((msg.channel, msg.text), ("Hike", "meet at 9"))

    def test_sniffer_lists_private_names(self):
        import asyncio
        src = meshlog.SnifferSource("tcp", "x", 1, asyncio.Queue(), (), [("Hike", os.urandom(16))], [])
        self.assertEqual(src.mt.channels and len(src.mt_private), 1)


if __name__ == "__main__":
    unittest.main()
