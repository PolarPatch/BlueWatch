import struct
import unittest

from bluewatch import lorasniff, meshtx, rfactivity


class RemotesTest(unittest.TestCase):
    def test_rolling_code_remotes(self):
        for model in ("Secplus-v2", "Microchip-HCS200", "Somfy-RTS", "Secplus-v1"):
            self.assertEqual(rfactivity.category(model, {"id": 1}), "remote", model)
        self.assertNotEqual(rfactivity.category("Acurite-Tower", {"temperature_C": 3.1}), "remote")


class ReactionTest(unittest.TestCase):
    def test_meshtastic_reaction_is_marked(self):
        node, pid = 0x12345678, 4242
        data = meshtx._pb_field(1, 1) + meshtx._pb_field(2, "👍".encode()) + bytes([(8 << 3) | 5]) + struct.pack("<I", 1)
        key = meshtx.MESHTASTIC_DEFAULT_KEY
        chash = meshtx._xor(b"LongFast") ^ meshtx._xor(key)
        header = struct.pack("<IIIBBBB", 0xFFFFFFFF, node, pid, 0x63, chash, 0, 0)
        nonce = struct.pack("<QI", pid, node) + b"\x00" * 4
        msg = lorasniff.MeshtasticDecoder().decode(header + meshtx._ctr(key, nonce, data))
        self.assertIsNotNone(msg)
        self.assertEqual(msg.text, "👍 (reaction)")
        plain = lorasniff.MeshtasticDecoder().decode(meshtx.meshtastic_text(node, "LongFast", "hi", packet_id=5))
        self.assertEqual(plain.text, "hi")


if __name__ == "__main__":
    unittest.main()
