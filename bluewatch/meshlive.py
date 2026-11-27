"""Mesh 3: the live packet stream. Every MeshCore and Meshtastic packet the
radio hears, kept in memory (the newest 1000) with its type, the repeaters
it came through and the copies heard of the same packet, plus packets per
minute. Nothing is stored on disk and nothing is sent.

The path of a MeshCore flood packet is a list of key bytes, one per
repeater. Which repeater a byte means is guessed the way MESHtop does it
(HamRadioDude/MESHTop, MIT, src/core/model.cpp nodeByPrefix): of the known
repeaters whose key starts with the byte, the one nearest the stop next to
it; a 1-byte guess with several candidates is dropped when the nearest is
over 60 km away, and any hop over 400 km is dropped. Own twist: the path is
walked backwards from here, since the last repeater heard us directly.

A Meshtastic header names its sender, the hops taken and the last byte of
the node that passed it on (relay), so its path is sender, relay, here.
"""

from __future__ import annotations

import hashlib
import struct
import time
from collections import Counter, OrderedDict, deque
from datetime import datetime
from typing import Optional

from . import meshnodes, meshradar

MAX_ITEMS = 1000
MAX_HOP_M = 400_000
ONE_BYTE_MAX_M = 60_000
GROUPS = ("advert", "channel", "dm", "trace", "path", "control")

MC_TYPES = {0: "REQ", 1: "RESPONSE", 2: "TXT_MSG", 3: "ACK", 4: "ADVERT", 5: "GRP_TXT", 6: "GRP_DATA",
            7: "ANON_REQ", 8: "PATH", 9: "TRACE", 10: "MULTIPART", 11: "CONTROL", 15: "RAW"}
MC_LABEL = {"REQ": "REQ", "RESPONSE": "RESP", "TXT_MSG": "DM", "ACK": "ACK", "ADVERT": "ADVERT",
            "GRP_TXT": "CHANNEL", "GRP_DATA": "DATA", "ANON_REQ": "REQ", "PATH": "PATH", "TRACE": "TRACE",
            "MULTIPART": "MULTI", "CONTROL": "CTRL", "RAW": "RAW"}
MC_GROUP = {"ADVERT": "advert", "GRP_TXT": "channel", "GRP_DATA": "channel", "TXT_MSG": "dm",
            "TRACE": "trace", "PATH": "path"}
MT_PORTS = {1: "TEXT", 3: "POSITION", 4: "NODEINFO", 5: "ROUTING", 6: "ADMIN", 8: "WAYPOINT", 67: "TELEMETRY",
            70: "TRACEROUTE", 71: "NEIGHBORINFO", 73: "MAP_REPORT"}
MT_PORT_NAMES = {"TEXT_MESSAGE_APP": "TEXT", "POSITION_APP": "POSITION", "NODEINFO_APP": "NODEINFO",
                 "ROUTING_APP": "ROUTING", "ADMIN_APP": "ADMIN", "WAYPOINT_APP": "WAYPOINT",
                 "TELEMETRY_APP": "TELEMETRY", "TRACEROUTE_APP": "TRACEROUTE", "NEIGHBORINFO_APP": "NEIGHBORINFO",
                 "MAP_REPORT_APP": "MAP_REPORT"}
MT_GROUP = {"NODEINFO": "advert", "POSITION": "advert", "MAP_REPORT": "advert", "TRACEROUTE": "trace",
            "NEIGHBORINFO": "path", "WAYPOINT": "channel"}
ROUTES = {0: "flood", 1: "flood", 2: "direct", 3: "direct"}


def parse_meshcore(raw: bytes) -> Optional[dict]:
    """Type, route, path and sender hint of a MeshCore packet; None when it
    is not one. The packet hash matches MeshCore's own (payload type and
    payload), so copies through other repeaters share it."""
    if len(raw) < 2 or raw[0] >> 6:
        return None
    route, ptype = raw[0] & 0x03, (raw[0] >> 2) & 0x0F
    pos = 5 if route in (0, 3) else 1
    if pos >= len(raw):
        return None
    plen = raw[pos]
    hops, size = plen & 0x3F, (plen >> 6) + 1
    if size > 3 or pos + 1 + hops * size > len(raw):
        return None
    path = [raw[pos + 1 + i * size:pos + 1 + (i + 1) * size].hex() for i in range(hops)]
    payload = raw[pos + 1 + hops * size:]
    name = MC_TYPES.get(ptype, f"T{ptype}")
    out = {"network": "meshcore", "type": name, "label": MC_LABEL.get(name, name), "group": MC_GROUP.get(name, "control"),
           "route": ROUTES[route], "hops": hops, "path": path if route in (0, 1) else [], "src": None, "dst": None,
           "hash": hashlib.sha256(bytes([ptype]) + (bytes([plen]) if name == "TRACE" else b"") + payload).hexdigest()[:16]}
    if name in ("REQ", "RESPONSE", "TXT_MSG", "PATH") and len(payload) >= 2:
        out["dst"], out["src"] = payload[0:1].hex(), payload[1:2].hex()
    elif name == "ANON_REQ" and len(payload) >= 33:
        out["dst"], out["src"] = payload[0:1].hex(), payload[1:9].hex()
    elif name == "TRACE" and len(payload) > 9:
        # the route is in the payload; the path field holds the SNR per hop done
        plan = payload[9:].hex()
        steps = [plan[i:i + 2] for i in range(0, len(plan), 2)]
        out["path"], out["hops"] = steps[:hops], hops
        out["trace_snr"] = [struct.unpack("b", bytes([b]))[0] / 4 for b in raw[pos + 1:pos + 1 + hops]] if size == 1 else []
        out["trace_plan"] = steps
    if route in (2, 3) and name != "TRACE":
        out["hops"] = None   # a direct packet's path is the way ahead, not behind
    return out


def parse_meshtastic(raw: bytes, port: Optional[str] = None) -> Optional[dict]:
    if len(raw) < 16:
        return None
    to, sender, pid, flags, _chash, _next, relay = struct.unpack_from("<IIIBBBB", raw, 0)
    if sender in (0, 0xFFFFFFFF) or flags & 0x10:
        return None
    hop_limit, hop_start = flags & 0x07, flags >> 5
    hops = hop_start - hop_limit if hop_start and hop_start >= hop_limit else None
    return meshtastic_item(sender, pid, to, hops, relay, port)


def meshtastic_port(decoder, raw: bytes) -> Optional[str]:
    """The port of a packet on a known public channel (lorasniff's
    MeshtasticDecoder keys), else None (encrypted to us)."""
    from . import lorasniff
    try:
        _to, sender, pid, _flags, chash = struct.unpack_from("<IIIBB", raw, 0)
        for _name, key in decoder.channels.get(chash, []):
            data = lorasniff.parse_protobuf(lorasniff._aes_ctr(key, lorasniff.meshtastic_nonce(pid, sender), raw[16:]))
            port = data.get(1, [None])[0]
            if isinstance(port, int) and 1 <= port <= 511:
                return MT_PORTS.get(port, f"PORT{port}")
    except (ValueError, TypeError, struct.error):
        pass
    return None


def meshtastic_item(sender: int, pid, to, hops, relay, port: Optional[str]) -> dict:
    name = port or "ENCRYPTED"
    group = MT_GROUP.get(name, "control")
    if name == "TEXT":
        group = "channel" if to == 0xFFFFFFFF else "dm"
    path = []
    if hops and isinstance(relay, int) and 0 < relay < 256 and relay != sender & 0xFF:
        path = ["~" + f"{relay:02x}"]
    return {"network": "meshtastic", "type": name, "label": {"TEXT": "TEXT" if group == "channel" else "DM",
                                                              "ENCRYPTED": "ENC"}.get(name, name[:9]),
            "group": group, "route": "flood", "hops": hops, "path": path, "src": f"!{sender:08x}",
            "dst": None if to in (None, 0xFFFFFFFF) else f"!{to:08x}", "hash": f"{sender:08x}{(pid or 0):08x}"}


class LiveFeed:
    def __init__(self, size: int = MAX_ITEMS) -> None:
        self.items: deque = deque(maxlen=size)
        self.seq = 0
        self.copies: OrderedDict = OrderedDict()   # hash -> [copies, text, sender, channel]
        self.minutes: dict[int, Counter] = {}      # epoch minute -> Counter((network, group))

    def add(self, item: Optional[dict], rssi=None, snr=None, sender_key: Optional[str] = None,
            sender_name: Optional[str] = None, text: Optional[str] = None, channel: Optional[str] = None,
            now: Optional[float] = None) -> Optional[dict]:
        if not item:
            return None
        now = time.time() if now is None else now
        seen = self.copies.get(item["hash"])
        if seen is None:
            seen = self.copies[item["hash"]] = [0, None, None, None, None]
            while len(self.copies) > 3000:
                self.copies.popitem(last=False)
        seen[0] += 1
        # the text only decodes on the first copy: keep it for the rest
        seen[1] = seen[1] or text
        seen[2] = seen[2] or sender_name
        seen[3] = seen[3] or channel
        seen[4] = seen[4] or sender_key
        self.seq += 1
        out = dict(item, seq=self.seq, ts=datetime.fromtimestamp(now).isoformat(timespec="seconds"),
                   rssi=rssi, snr=snr, copy=seen[0], text=(seen[1] or "")[:160] or None,
                   sender_name=seen[2], channel=seen[3], sender_key=seen[4])
        self.items.append(out)
        m = int(now // 60)
        self.minutes.setdefault(m, Counter())[(item["network"], item["group"])] += 1
        for old in [k for k in self.minutes if k < m - 60]:
            del self.minutes[old]
        return out

    def since(self, after: int = 0, limit: int = 400) -> list[dict]:
        out = [i for i in self.items if i["seq"] > after]
        return out[-limit:]

    def rate(self, now: Optional[float] = None) -> dict:
        """Packets per minute: the last full minute and the hour before it."""
        now = time.time() if now is None else now
        m = int(now // 60)
        per_min = []
        for k in range(m - 59, m + 1):
            c = self.minutes.get(k, Counter())
            per_min.append({"meshcore": sum(v for (n, _), v in c.items() if n == "meshcore"),
                            "meshtastic": sum(v for (n, _), v in c.items() if n == "meshtastic")})
        recent = [i for i in self.items if i["ts"] >= datetime.fromtimestamp(now - 60).isoformat(timespec="seconds")]
        return {"last_min": len(recent), "by_group": dict(Counter(i["group"] for i in recent)),
                "by_network": dict(Counter(i["network"] for i in recent)), "minutes": per_min}


LIVE = LiveFeed()


# --- resolving path bytes to nodes ------------------------------------------

def resolver(rows: list[dict], here: Optional[tuple]):
    """A function (network, steps, sender_key) -> resolved stops, each
    {"hash", "key", "guess"}; see the module docstring."""
    mc = [r for r in rows if r["network"] == "meshcore" and r.get("public_key")]
    mt = [r for r in rows if r["network"] == "meshtastic"]
    by_key = {f"{r['network']}|{r['node']}": r for r in rows}

    def pos(key):
        if key == "me":
            return (here[0], here[1]) if here else None
        r = by_key.get(key)
        return (r["lat"], r["lon"]) if r and r.get("lat") is not None and r.get("lon") is not None else None

    def pick(cands: list[dict], prefix: str, near) -> tuple[Optional[str], bool]:
        if not cands:
            return None, False
        relays = [r for r in cands if meshnodes.kind(r.get("role")) == "repeater" or r.get("role") == "room server"]
        cands = relays or cands
        placed = [r for r in cands if r.get("lat") is not None and r.get("lon") is not None]
        if near and placed:
            d = sorted(((meshradar.distance_m(near[0], near[1], r["lat"], r["lon"]), r) for r in placed),
                       key=lambda x: x[0])
            best_d, best = d[0]
            if best_d > MAX_HOP_M or (len(prefix) <= 2 and len(cands) > 1 and best_d > ONE_BYTE_MAX_M):
                return None, False
            return f"{best['network']}|{best['node']}", len(cands) > 1
        if len(cands) == 1:
            return f"{cands[0]['network']}|{cands[0]['node']}", False
        return None, False

    def resolve(network: str, path: list[str], sender: Optional[str]) -> list[dict]:
        stops: list[dict] = [{"hash": None, "key": "me", "guess": False}]
        near = pos("me")
        for h in reversed(path):
            if network == "meshtastic":
                tail = h.lstrip("~")
                key, guess = pick([r for r in mt if r["node"][-2:] == tail], tail, near)
            else:
                key, guess = pick([r for r in mc if r["public_key"].lower().startswith(h.lower())], h, near)
            stops.append({"hash": h.lstrip("~"), "key": key, "guess": guess})
            near = pos(key) if key else None
        if sender:
            stops.append({"hash": None, "key": sender if sender in by_key else None, "guess": False})
        else:
            stops.append({"hash": None, "key": None, "guess": False})
        return stops[::-1]

    return resolve


def sender_key(item: dict, rows: list[dict], by_name: dict) -> Optional[str]:
    """The sender as "network|node" when it can be told."""
    if item.get("sender_key"):
        return item["sender_key"]
    if item["network"] == "meshtastic" and item.get("src"):
        return f"meshtastic|{item['src']}"
    if item.get("sender_name") and item["sender_name"] in by_name:
        return by_name[item["sender_name"]]
    src = item.get("src")
    if item["network"] == "meshcore" and src and len(src) >= 16:
        return f"meshcore|{src[:16]}"
    return None


def view(items: list[dict], rows: list[dict], here: Optional[tuple]) -> list[dict]:
    """Live items with their stops resolved, for /api/mesh3."""
    resolve = resolver(rows, here)
    by_name = {}
    for r in rows:
        if r.get("name"):
            by_name.setdefault(r["name"], f"{r['network']}|{r['node']}")
    out = []
    for i in items:
        s = sender_key(i, rows, by_name)
        o = {k: i.get(k) for k in ("seq", "ts", "network", "type", "label", "group", "route", "hops", "rssi", "snr",
                                    "hash", "copy", "text", "sender_name", "channel", "src", "dst", "trace_snr")}
        o["sender"] = s
        o["stops"] = resolve(i["network"], i.get("path") or [], s)
        out.append(o)
    return out


def history(messages: list[dict], rows: list[dict], here: Optional[tuple]) -> list[dict]:
    """Stored MeshCore channel messages with a path, as live-like items, so
    the page has routes before any live packet comes in."""
    resolve = resolver(rows, here)
    by_name = {}
    for r in rows:
        if r["network"] == "meshcore" and r.get("name"):
            by_name.setdefault(r["name"], f"meshcore|{r['node']}")
    out = []
    for m in messages:
        if m.get("network") != "meshcore" or m.get("path") is None:
            continue
        path = [h for h in str(m["path"]).split(",") if h]
        s = by_name.get(m.get("sender_name") or "")
        out.append({"seq": -int(m.get("id") or 0), "ts": m.get("received_at"), "network": "meshcore", "type": "GRP_TXT",
                    "label": "CHANNEL", "group": "channel", "route": "flood", "hops": len(path), "rssi": m.get("rssi"),
                    "snr": m.get("snr"), "hash": f"db{m.get('id')}", "copy": 1, "text": (m.get("text") or "")[:160],
                    "sender_name": m.get("sender_name"), "channel": m.get("channel"), "sender": s,
                    "stops": resolve("meshcore", path, s), "stored": True})
    return out
