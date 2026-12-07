import json
import tempfile
import unittest
from pathlib import Path

from bluewatch import lorasniff, meshpackets, meshroutes, meshtx


def meshcore_advert(name=b"Kystvakt", role=1, hops=0):
    """A signed MeshCore advert (as in test_mesh_nodes), flood, no path."""
    import struct
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    app = bytes([role | 0x80]) + name
    stamp = struct.pack("<I", 1_790_000_000)
    header = bytes([1 | (lorasniff.MESHCORE_PAYLOAD_ADVERT << 2)])
    return header + bytes([hops]) + pub + stamp + priv.sign(pub + stamp + app) + app, pub


def with_path(pkt: bytes, path: bytes) -> bytes:
    return pkt[:1] + bytes([len(path)]) + path + pkt[2:]


def note(log, raw, t, channels=None):
    item = meshpackets.parse_meshcore(raw)
    return log.note(item, raw, lorasniff.meshcore_advert(raw), channels, now=t)


class RouteLogTest(unittest.TestCase):
    def setUp(self):
        self.log = meshroutes.RouteLog(path=None)
        self.adv, _pub = meshcore_advert(b"Kystvakt", role=1, hops=0)
        self.node = lorasniff.meshcore_advert(self.adv)["node"]
        t = 1_800_000_000.0
        # adverts an hour apart: routes a3, a3, b7>a3, a3; each with an echo copy
        for i, p in enumerate([b"\xa3", b"\xa3", b"\xb7\xa3", b"\xa3"]):
            note(self.log, with_path(self.adv, p), t + i * 3600)
            note(self.log, with_path(self.adv, b"\xc1" + p), t + i * 3600 + 2)
        msg = meshtx.meshcore_group_text("Hiker", "hello", timestamp=1700000000)
        note(self.log, with_path(msg, b"\xb7\xa3"), t + 4 * 3600)
        note(self.log, with_path(msg, b"\xb7"), t + 4 * 3600 + 1)
        self.now = t + 4 * 3600 + 10

    def test_flaps_and_depth(self):
        obs = self.log.rows()
        f = meshroutes.flaps(obs)
        self.assertEqual(f[0]["node"], self.node)
        self.assertEqual(f[0]["adverts"], 4)
        self.assertEqual(f[0]["changes"], 2)
        self.assertEqual(f[0]["routes"][0]["path"], ["a3"])
        d = meshroutes.depth(obs)
        self.assertEqual((d["nodes"][0]["min"], d["nodes"][0]["max"]), (1, 3))
        self.assertEqual(d["hist"], [{"hops": 1, "nodes": 1}])

    def test_channel_sender_paths_and_home(self):
        obs = self.log.rows()
        mp = meshroutes.msgpaths(obs)
        self.assertEqual(mp[0]["sender"], "Hiker")
        self.assertEqual(mp[0]["messages"], 1)
        self.assertEqual(mp[0]["routes_seen"], 2)
        hr = meshroutes.homereps(obs)
        self.assertEqual(hr[0]["hash"], "b7")
        self.assertEqual(hr[0]["senders"][0]["share"], 100)

    def test_backbone_and_flooders(self):
        obs = self.log.rows()
        bb = meshroutes.backbone(obs, self.now, 3600)
        self.assertEqual(bb["relayed"], 2)
        self.assertEqual({r["hash"]: r["packets"] for r in bb["repeaters"]}, {"b7": 2, "a3": 1})
        self.assertEqual({r["hash"]: r["last"] for r in bb["repeaters"]}, {"b7": 1, "a3": 1})
        fl = meshroutes.flooders(obs, self.now, 86400)
        kinds = {g["kind"]: g["packets"] for g in fl["origins"]}
        self.assertEqual(kinds, {"node": 4, "sender": 1})

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "r.json"
            log = meshroutes.RouteLog(path=f)
            for o in self.log.rows():
                log.obs.append(o)
            log._dirty = True
            log.save()
            self.assertTrue(json.loads(f.read_text()))
            again = meshroutes.RouteLog(path=f)
            again.obs.clear()
            again._loaded = False
            again.load()
            self.assertEqual(len(again.obs), len(self.log.obs))
            f.write_text(json.dumps([{"t": 1000.0, "h": "x"}]))     # older than 7 days: dropped
            old = meshroutes.RouteLog(path=f)
            old.load()
            self.assertEqual(len(old.obs), 0)


class ClashTest(unittest.TestCase):
    def test_clashes_and_names(self):
        nodes = [{"network": "meshcore", "node": "a1b2000000000000", "name": "A", "role": "repeater"},
                 {"network": "meshcore", "node": "a1f0000000000000", "name": "B", "role": "repeater"},
                 {"network": "meshcore", "node": "c3d4000000000000", "name": "C", "role": "room server"},
                 {"network": "meshcore", "node": "a1aa000000000000", "name": "D", "role": "companion"}]
        c = meshroutes.clashes(nodes)
        self.assertEqual(c["repeaters"], 3)
        self.assertEqual(len(c["groups"]), 1)
        self.assertEqual(sorted(m["short"] for m in c["groups"][0]["members"]), ["a1b2", "a1f0"])
        n = meshroutes.names(nodes, ["a1", "c3", "ee"])
        self.assertEqual(n["a1"], {"name": None, "node": None, "n": 2})
        self.assertEqual(n["c3"]["name"], "C")
        self.assertNotIn("ee", n)


class ParseTest(unittest.TestCase):
    def test_scope_zero_is_unscoped(self):
        pkt = meshtx.meshcore_group_text("Ann", "hi", timestamp=1700000000)
        scoped = bytes([pkt[0] & 0xFC]) + b"\x00\x00\x00\x00" + pkt[1:]     # route 0: transport codes
        self.assertIsNone(meshpackets.parse_meshcore(scoped)["scope"])
        scoped = bytes([pkt[0] & 0xFC]) + b"\x12\x34\x00\x00" + pkt[1:]
        self.assertEqual(meshpackets.parse_meshcore(scoped)["scope"], "1234")


if __name__ == "__main__":
    unittest.main()
