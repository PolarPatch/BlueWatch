import struct
import unittest
from datetime import datetime, timedelta

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from bluewatch import lorasniff
from bluewatch.meshnodes import NodeBook


def _varint(n):
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        out += bytes([b | (0x80 if n else 0)])
        if not n:
            return out


def _field(num, wire, value):
    key = _varint(num << 3 | wire)
    if wire == 0:
        return key + _varint(value)
    if wire == 2:
        return key + _varint(len(value)) + value
    if wire == 5:
        return key + struct.pack("<I", value & 0xFFFFFFFF)
    raise ValueError


def meshtastic_packet(sender, packet_id, port, body, flags=0x63, to=0xFFFFFFFF):
    key = lorasniff.MESHTASTIC_DEFAULT_KEY
    chash = lorasniff.meshtastic_channel_hash("LongFast", key)
    plain = _field(1, 0, port) + _field(2, 2, body)
    ct = lorasniff._aes_ctr(key, lorasniff.meshtastic_nonce(packet_id, sender), plain)
    return struct.pack("<IIIBBBB", to, sender, packet_id, flags, chash, 0, 0) + ct


def meshcore_advert(name=b"Hilltop RPT", role=2, lat=None, lon=None, route=1, hops=2, tamper=False):
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    flags = role | 0x80 | (0x10 if lat is not None else 0)
    app = bytes([flags]) + (struct.pack("<ii", int(lat * 1e6), int(lon * 1e6)) if lat is not None else b"") + name
    stamp = struct.pack("<I", 1_790_000_000)
    sig = priv.sign(pub + stamp + app)
    if tamper:
        app = app[:-1] + b"X"
    header = bytes([route | (lorasniff.MESHCORE_PAYLOAD_ADVERT << 2)])
    path = bytes([hops]) + bytes(range(hops))
    return header + path + pub + stamp + sig + app, pub


class MeshtasticNodeTests(unittest.TestCase):
    def test_header_alone_names_the_sender_and_hops(self):
        raw = struct.pack("<IIIBBBB", 0xFFFFFFFF, 0x1234ABCD, 7, 0x62, 0x99, 0, 0) + b"x" * 20  # unknown channel
        info = lorasniff.MeshtasticDecoder().node(raw)
        self.assertEqual(info["node"], "!1234abcd")
        self.assertEqual(info["hops"], 1)      # hop start 3, limit 2
        self.assertNotIn("name", info)

    def test_nodeinfo_gives_names_and_role(self):
        user = _field(1, 2, b"!1234abcd") + _field(2, 2, b"Fjellstua") + _field(3, 2, b"FJS") + _field(7, 0, 2)
        info = lorasniff.MeshtasticDecoder().node(meshtastic_packet(0x1234ABCD, 9, 4, user))
        self.assertEqual((info["name"], info["short_name"], info["role"]), ("Fjellstua", "FJS", "router"))
        self.assertEqual(info["hops"], 0)

    def test_position(self):
        pos = _field(1, 5, int(69.6492 * 1e7)) + _field(2, 5, int(18.9553 * 1e7))
        info = lorasniff.MeshtasticDecoder().node(meshtastic_packet(0x1234ABCD, 10, 3, pos))
        self.assertAlmostEqual(info["lat"], 69.6492, places=4)
        self.assertAlmostEqual(info["lon"], 18.9553, places=4)

    def test_negative_position_and_no_fix(self):
        pos = _field(1, 5, int(-33.86 * 1e7)) + _field(2, 5, int(-151.2 * 1e7))
        info = lorasniff.MeshtasticDecoder().node(meshtastic_packet(1, 11, 3, pos))
        self.assertAlmostEqual(info["lat"], -33.86, places=4)
        zero = lorasniff.MeshtasticDecoder().node(meshtastic_packet(1, 12, 3, _field(1, 5, 0) + _field(2, 5, 0)))
        self.assertNotIn("lat", zero)

    def test_mqtt_packets_are_left_out(self):
        self.assertIsNone(lorasniff.MeshtasticDecoder().node(meshtastic_packet(1, 13, 1, b"hi", flags=0x73)))

    def test_nodeinfo_for_another_node_is_ignored(self):
        user = _field(1, 2, b"!deadbeef") + _field(2, 2, b"Spoof")
        info = lorasniff.MeshtasticDecoder().node(meshtastic_packet(0x1234ABCD, 14, 4, user))
        self.assertNotIn("name", info)


class MeshCoreAdvertTests(unittest.TestCase):
    def test_signed_advert(self):
        raw, pub = meshcore_advert(lat=69.65, lon=18.96)
        info = lorasniff.meshcore_advert(raw)
        self.assertEqual(info["public_key"], pub.hex())
        self.assertEqual(info["node"], pub[:8].hex())
        self.assertEqual((info["name"], info["role"], info["hops"]), ("Hilltop RPT", "repeater", 2))
        self.assertAlmostEqual(info["lat"], 69.65, places=5)

    def test_bad_signature_is_dropped(self):
        raw, _ = meshcore_advert(tamper=True)
        self.assertIsNone(lorasniff.meshcore_advert(raw))

    def test_direct_route_has_no_hop_count_and_transport_codes_are_skipped(self):
        raw, _ = meshcore_advert(route=2, hops=0)
        self.assertIsNone(lorasniff.meshcore_advert(raw)["hops"])
        raw, pub = meshcore_advert(route=0, hops=0)
        raw = raw[:1] + b"\x01\x02\x03\x04" + raw[1:]   # transport codes
        self.assertEqual(lorasniff.meshcore_advert(raw)["public_key"], pub.hex())

    def test_junk_never_raises(self):
        for raw in (b"", b"\x11", bytes(200), b"\x11\x3f" + bytes(120)):
            self.assertIsNone(lorasniff.meshcore_advert(raw))
            lorasniff.MeshtasticDecoder().node(raw)


class NodeBookTests(unittest.TestCase):
    def test_copies_of_one_packet_count_once_and_details_stay(self):
        book, t = NodeBook(), datetime(2026, 11, 23, 20, 0)
        book.note({"network": "meshtastic", "node": "!1", "packet": (1, 5), "hops": 2, "name": "A"}, -90, 5.0, t)
        book.note({"network": "meshtastic", "node": "!1", "packet": (1, 5), "hops": 3}, -70, 9.0, t)   # repeated
        book.note({"network": "meshtastic", "node": "!1", "packet": (1, 6), "hops": 0}, -80, 7.0, t + timedelta(seconds=5))
        row = book.rows()[0]
        self.assertEqual((row["packets"], row["min_hops"], row["best_rssi"], row["name"]), (2, 0, -80, "A"))
        self.assertEqual(len(book.take_dirty()), 1)
        self.assertEqual(book.take_dirty(), [])


class SnifferNodeTests(unittest.TestCase):
    def test_sniffer_line_feeds_the_node_book(self):
        import asyncio
        import json
        from bluewatch import meshlog, meshnodes
        meshnodes.BOOK = NodeBook()
        src = meshlog.SnifferSource("tcp", "x", 1, asyncio.Queue())
        raw, pub = meshcore_advert()
        src.handle_line(json.dumps({"t": "pkt", "net": "meshcore", "hex": raw.hex(), "rssi": -101, "snr": 4.5}).encode())
        rows = meshnodes.BOOK.rows()
        self.assertEqual(rows[0]["public_key"], pub.hex())
        self.assertEqual(rows[0]["rssi"], -101)


class NodeStoreTests(unittest.IsolatedAsyncioTestCase):
    async def test_saved_and_loaded_back(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from bluewatch import db
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "m.db"):
            await db.init_db()
            book = NodeBook()
            book.note({"network": "meshcore", "node": "ab", "name": "R", "lat": 69.6, "lon": 18.9, "hops": 1}, -95, 3.0)
            await db.save_mesh_nodes(book.take_dirty())
            again = NodeBook()
            again.load(await db.get_mesh_nodes())
            self.assertEqual(again.rows()[0]["name"], "R")
            self.assertEqual(await db.prune_mesh_nodes(30), 0)


if __name__ == "__main__":
    unittest.main()
