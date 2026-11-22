"""LoRa sniffer decoding: packets built the way the Meshtastic and MeshCore
firmware build them, then decoded with public keys only."""

import asyncio
import hashlib
import hmac
import json
import struct
import unittest

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from bluewatch import lorasniff, meshlog


def pb_varint(n):
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        out += bytes([b | (0x80 if n else 0)])
        if not n:
            return out


def pb_field_bytes(num, data):
    return pb_varint((num << 3) | 2) + pb_varint(len(data)) + data


def pb_field_int(num, value):
    return pb_varint(num << 3) + pb_varint(value)


def meshtastic_packet(text_or_data, sender=0x1234ABCD, to=0xFFFFFFFF, pid=0x0A0B0C0D,
                      channel="LongFast", key=lorasniff.MESHTASTIC_DEFAULT_KEY, hop_start=3, hop_limit=1):
    data = text_or_data
    nonce = lorasniff.meshtastic_nonce(pid, sender)
    enc = Cipher(algorithms.AES(key), modes.CTR(nonce)).encryptor()
    ct = enc.update(data) + enc.finalize()
    flags = (hop_start << 5) | hop_limit
    header = struct.pack("<IIIBBBB", to, sender, pid, flags, lorasniff.meshtastic_channel_hash(channel, key), 0, 0)
    return header + ct


def text_data(text):
    return pb_field_int(1, 1) + pb_field_bytes(2, text.encode())


def meshcore_group(text, secret=meshlog.MESHCORE_PUBLIC_KEY, route=1, hops=2, ts=1763820000):
    plain = struct.pack("<IB", ts, 0) + text.encode()
    plain += b"\x00" * (-len(plain) % 16)
    enc = Cipher(algorithms.AES(secret), modes.ECB()).encryptor()
    ct = enc.update(plain) + enc.finalize()
    mac = hmac.new(secret.ljust(32, b"\x00"), ct, hashlib.sha256).digest()[:2]
    payload = bytes([hashlib.sha256(secret).digest()[0]]) + mac + ct
    header = bytes([(lorasniff.MESHCORE_PAYLOAD_GRP_TXT << 2) | route])
    transport = b"\x01\x02\x03\x04" if route in (0, 3) else b""
    return header + transport + bytes([hops]) + bytes(range(hops)) + payload


class Protobuf(unittest.TestCase):
    def test_against_meshtastic_protobufs(self):
        try:
            from meshtastic.protobuf import mesh_pb2, portnums_pb2
        except ImportError:
            try:
                from meshtastic import mesh_pb2, portnums_pb2
            except ImportError:
                self.skipTest("meshtastic package not installed")
        d = mesh_pb2.Data()
        d.portnum = portnums_pb2.PortNum.TEXT_MESSAGE_APP
        d.payload = "hei fra fjellet".encode()
        fields = lorasniff.parse_protobuf(d.SerializeToString())
        self.assertEqual((fields[1][0], fields[2][0]), (1, b"hei fra fjellet"))
        self.assertEqual(text_data("hei fra fjellet"), d.SerializeToString())


class Meshtastic(unittest.TestCase):
    def test_longfast_text(self):
        dec = lorasniff.MeshtasticDecoder()
        msg = dec.decode(meshtastic_packet(text_data("hei alle")), -110.5, -3.25)
        self.assertEqual((msg.text, msg.channel, msg.sender_id, msg.hops), ("hei alle", "LongFast", "!1234abcd", 2))
        self.assertIsNone(dec.decode(meshtastic_packet(text_data("hei alle"))))  # repeat

    def test_nodeinfo_gives_name(self):
        dec = lorasniff.MeshtasticDecoder()
        user = pb_field_bytes(1, b"!1234abcd") + pb_field_bytes(2, b"Hytta Base") + pb_field_bytes(3, b"HYT")
        self.assertIsNone(dec.decode(meshtastic_packet(pb_field_int(1, 4) + pb_field_bytes(2, user), pid=1)))
        self.assertEqual(dec.decode(meshtastic_packet(text_data("test"), pid=2)).sender_name, "Hytta Base")

    def test_private_channel_and_dm_dropped(self):
        dec = lorasniff.MeshtasticDecoder()
        secret = bytes(range(32))
        self.assertIsNone(dec.decode(meshtastic_packet(text_data("hemmelig"), channel="Family", key=secret)))
        self.assertIsNone(dec.decode(meshtastic_packet(text_data("bare til deg"), to=0x55667788, pid=9)))


class MeshCore(unittest.TestCase):
    def test_public(self):
        dec = lorasniff.MeshCoreDecoder()
        msg = dec.decode(meshcore_group("Kari: god kveld"), -100, 5.0)
        self.assertEqual((msg.channel, msg.sender_name, msg.text, msg.hops), ("Public", "Kari", "god kveld", 2))
        self.assertIsNone(dec.decode(meshcore_group("Kari: god kveld")))  # repeated by a repeater

    def test_transport_route_and_hashtag(self):
        dec = lorasniff.MeshCoreDecoder(["oslo"])
        secret = lorasniff.meshcore_hashtag_secret("#oslo")
        msg = dec.decode(meshcore_group("Per: trikk", secret=secret, route=0, hops=1))
        self.assertEqual((msg.channel, msg.text), ("#oslo", "trikk"))

    def test_unknown_channel_and_bad_mac(self):
        dec = lorasniff.MeshCoreDecoder()
        self.assertIsNone(dec.decode(meshcore_group("Ola: privat", secret=bytes(range(16)))))
        pkt = bytearray(meshcore_group("Ola: x"))
        pkt[-1] ^= 1
        self.assertIsNone(dec.decode(bytes(pkt)))


class SnifferLines(unittest.IsolatedAsyncioTestCase):
    async def test_lines(self):
        q = asyncio.Queue()
        src = meshlog.SnifferSource("tcp", "x", 5050, q)
        src.handle_line(json.dumps({"t": "hello", "net": "meshcore", "freq": 869.618}).encode())
        src.handle_line(json.dumps({"t": "pkt", "rssi": -99, "snr": 4.5, "hex": meshcore_group("Kari: hei").hex()}).encode())
        src.handle_line(b"garbage")
        self.assertEqual(q.qsize(), 1)
        self.assertIn("meshcore 869.618", src.describe())

    async def test_dedup_across_sources(self):
        stored = []

        async def store(m):
            stored.append(m)

        mgr = meshlog.MeshLogManager(None, store)
        m1 = meshlog.MeshMessage("meshcore", "Public", 0, "hei", None, "Kari")
        m2 = meshlog.MeshMessage("meshcore", "Public", 0, "hei", None, "Kari")
        self.assertFalse(mgr._duplicate(m1))
        self.assertTrue(mgr._duplicate(m2))


if __name__ == "__main__":
    unittest.main()
