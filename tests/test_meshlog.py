"""Mesh log: target parsing, public-channel rules, message handling and storage."""

import asyncio
import hashlib
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from bluewatch import db, meshlog, timefmt


class Targets(unittest.TestCase):
    def test_parse(self):
        self.assertIsNone(meshlog.parse_target("", 4403))
        self.assertEqual(meshlog.parse_target("/dev/ttyUSB0", 4403), ("serial", "/dev/ttyUSB0", 0))
        self.assertEqual(meshlog.parse_target("tcp:192.168.1.50", 4403), ("tcp", "192.168.1.50", 4403))
        self.assertEqual(meshlog.parse_target("tcp:node.local:5000", 4403), ("tcp", "node.local", 5000))
        self.assertIsNone(meshlog.parse_target("tcp:host:notaport", 4403))
        self.assertIsNone(meshlog.parse_target("tcp:", 4403))


class PublicChannels(unittest.TestCase):
    def test_meshtastic(self):
        self.assertTrue(meshlog.meshtastic_channel_is_public(b""))
        self.assertTrue(meshlog.meshtastic_channel_is_public(b"\x01"))
        self.assertFalse(meshlog.meshtastic_channel_is_public(bytes(16)))
        self.assertFalse(meshlog.meshtastic_channel_is_public(bytes(32)))

    def test_meshcore(self):
        self.assertTrue(meshlog.meshcore_channel_is_public("Public", meshlog.MESHCORE_PUBLIC_KEY))
        tag = hashlib.sha256(b"#oslo").digest()[:16]
        self.assertTrue(meshlog.meshcore_channel_is_public("#oslo", tag))
        self.assertFalse(meshlog.meshcore_channel_is_public("#oslo", bytes(16)))
        self.assertFalse(meshlog.meshcore_channel_is_public("Family", bytes(range(16))))

    def test_split(self):
        self.assertEqual(meshlog.split_meshcore_text("Ola: hei alle"), ("Ola", "hei alle"))
        self.assertEqual(meshlog.split_meshcore_text("no sender here"), (None, "no sender here"))


class MeshtasticHandling(unittest.IsolatedAsyncioTestCase):
    async def test_only_public_broadcasts(self):
        loop = asyncio.get_running_loop()
        q = asyncio.Queue()
        src = meshlog.MeshtasticSource("serial", "/dev/null", 0, q, loop)
        src.iface = SimpleNamespace(nodes={"!abcd1234": {"user": {"longName": "Ola Base", "shortName": "OLA"}}})
        src.public = {0: "LongFast"}
        base = {"fromId": "!abcd1234", "decoded": {"text": "hei"}, "rxRssi": -101, "rxSnr": 4.5,
                "hopStart": 3, "hopLimit": 1}
        src._on_text({**base, "toId": "^all", "channel": 0}, src.iface)
        src._on_text({**base, "toId": "!ffff0000", "channel": 0}, src.iface)  # direct message
        src._on_text({**base, "toId": "^all", "channel": 2}, src.iface)       # private channel
        src._on_text({**base, "toId": "^all"}, SimpleNamespace())             # other interface
        await asyncio.sleep(0)
        self.assertEqual(q.qsize(), 1)
        msg = q.get_nowait()
        self.assertEqual((msg.sender_name, msg.channel, msg.hops, msg.rssi), ("Ola Base", "LongFast", 2, -101))


class MeshCoreHandling(unittest.IsolatedAsyncioTestCase):
    async def test_public_channel_message(self):
        q = asyncio.Queue()
        src = meshlog.MeshCoreSource("serial", "/dev/null", 0, q)
        src.public = {0: "Public"}
        await src._on_channel_msg(SimpleNamespace(payload={"channel_idx": 0, "text": "Kari: test 1 2", "SNR": 7.25, "path_len": 2}))
        await src._on_channel_msg(SimpleNamespace(payload={"channel_idx": 3, "text": "Kari: secret"}))
        self.assertEqual(q.qsize(), 1)
        msg = q.get_nowait()
        self.assertEqual((msg.network, msg.sender_name, msg.text, msg.hops), ("meshcore", "Kari", "test 1 2", 2))


class Storage(unittest.IsolatedAsyncioTestCase):
    async def test_store_search_prune(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(db, "DB_PATH", Path(directory) / "m.db"):
            await db.init_db()
            await db.add_mesh_message(meshlog.MeshMessage("meshtastic", "LongFast", 0, "hei 100% sikker", "!a", "Ola"))
            await db.add_mesh_message(meshlog.MeshMessage("meshcore", "Public", 0, "2026-11-22T10:00:00", None, "Kari"))
            old = meshlog.MeshMessage("meshcore", "Public", 0, "gammel", None, "Per",
                                      received_at=datetime.now() - timedelta(days=100))
            await db.add_mesh_message(old)
            self.assertEqual(len(await db.get_mesh_messages()), 3)
            self.assertEqual([m["sender_name"] for m in await db.get_mesh_messages(query="100%")], ["Ola"])
            self.assertEqual(len(await db.get_mesh_messages(network="meshcore")), 2)
            counts = await db.get_mesh_counts(datetime.now() - timedelta(hours=24))
            self.assertEqual(counts["meshtastic"]["messages"], 1)
            self.assertEqual(await db.prune_mesh_messages(90), 1)
            await db.set_mesh_settings("/dev/ttyUSB0", "tcp:10.0.0.2", 30)
            self.assertEqual(await db.get_mesh_settings(), {"meshtastic": "/dev/ttyUSB0", "meshcore": "tcp:10.0.0.2", "keep_days": 30,
                                                             "sniffers": [], "hashtags": []})
            await db.set_mesh_settings("", "", 90, ["tcp:10.0.0.9", " "], ["oslo", "#oslo", "#norway"])
            got = await db.get_mesh_settings()
            self.assertEqual((got["sniffers"], got["hashtags"]), (["tcp:10.0.0.9"], ["#oslo", "#norway"]))
            # Message text that looks like a time stays text in API output.
            rows = timefmt.stamp(await db.get_mesh_messages(network="meshcore"))
            self.assertEqual(rows[0]["text"], "2026-11-22T10:00:00")
            self.assertTrue(rows[0]["received_at"].endswith("Z"))


if __name__ == "__main__":
    unittest.main()
