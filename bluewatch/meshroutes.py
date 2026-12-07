"""Routing views for the Mesh page: the ways MeshCore packets take to reach
this radio. Ideas from wadamesh's mesh diagnostic apps (ALLFATHER-BV,
GPL-3.0: Route Flap, Hash Clashes, Home Reps, Mesh Depth, Backbone,
Flooders and Message Paths); ideas only, own code.

Every MeshCore packet heard (by the own node's RX log or a listener board)
is noted with the repeaters on its path. Only flooded packets have a path
worth reading: a direct packet carries a plan, not a trail.

- Route flaps: nodes whose adverts keep arriving by another route.
- Mesh depth: the fewest and most hops each advertising node is seen at.
- Backbone: the repeaters on the paths of relayed floods, heard or not.
- Flooders: who puts the most packets on the air, by where they came from.
- Message paths: every route each channel sender's messages took.
- Home repeaters: the first repeater on a channel message's path, the one
  nearest the sender.
- Hash clashes: repeaters whose keys start with the same byte, which a
  one-byte path cannot tell apart.

Kept 7 days and saved to mesh_routes.json in the data folder every 10
minutes: times, paths, key prefixes, node and sender names, channel names.
No message text.
"""

from __future__ import annotations

import atexit
import json
import os
import time
from collections import Counter, deque
from pathlib import Path
from typing import Optional

KEEP_S = 7 * 86400
MAX_OBS = 40000
SAVE_EVERY_S = 600
SAME_PACKET_S = 600       # copies of one packet arrive within this
REPEATER_ROLES = ("repeater", "room server")


class RouteLog:
    def __init__(self, path: Optional[Path] | str = "default") -> None:
        self.obs: deque = deque(maxlen=MAX_OBS)
        self._path = path
        self._loaded = False
        self._saved_at = time.time()
        self._dirty = False
        self._public = None

    # --- storage ---

    def _file(self) -> Optional[Path]:
        if self._path == "default":
            from . import config
            self._path = config.DATA_DIR / "mesh_routes.json"
        return self._path if self._path else None

    def load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        f = self._file()
        if not f or not f.exists():
            return
        try:
            rows = json.loads(f.read_text())
        except (OSError, ValueError):
            return
        cut = time.time() - KEEP_S
        old = [r for r in rows if isinstance(r, dict) and isinstance(r.get("t"), (int, float)) and r["t"] >= cut]
        self.obs.extendleft(reversed(old[-MAX_OBS:]))

    def save(self) -> None:
        f = self._file()
        self._saved_at = time.time()
        if not f or not self._dirty:
            return
        try:
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(list(self.obs), separators=(",", ":")))
            os.replace(tmp, f)
            self._dirty = False
        except OSError:
            pass

    # --- input ---

    def note(self, item: dict, raw: bytes, adv: Optional[dict] = None, mc_channels: Optional[dict] = None,
             now: Optional[float] = None) -> Optional[dict]:
        """One copy of a MeshCore packet, parsed by meshpackets.parse_meshcore."""
        if not item or item.get("network") != "meshcore":
            return None
        self.load()
        now = time.time() if now is None else now
        o = {"t": round(now, 1), "h": item["hash"], "ty": item["type"], "fl": item["route"] == "flood",
             "n": item.get("hops"), "p": list(item.get("path") or [])}
        if adv:
            o["k"] = adv.get("node")
            if adv.get("name"):
                o["nm"] = adv["name"]
            if adv.get("role"):
                o["r"] = adv["role"]
        elif item.get("src"):
            o["s"] = item["src"]
        if item.get("scope"):
            o["sc"] = item["scope"]
        if item["type"] == "CHANNEL MSG":
            from . import lorasniff
            if mc_channels is None:
                if self._public is None:
                    self._public = lorasniff.MeshCoreDecoder().channels
                mc_channels = self._public
            got = lorasniff.meshcore_group_sender(mc_channels, raw)
            if got:
                o["ch"] = got[0]
                if got[1]:
                    o["who"] = got[1]
        self.obs.append(o)
        self._dirty = True
        cut = now - KEEP_S
        while self.obs and self.obs[0]["t"] < cut:
            self.obs.popleft()
        if now - self._saved_at > SAVE_EVERY_S:
            self.save()
        return o

    def rows(self) -> list[dict]:
        self.load()
        return list(self.obs)


# --- views -----------------------------------------------------------------------

def firsts(obs: list[dict]) -> list[dict]:
    """The first copy of each packet (copies share a hash within 10 minutes)."""
    seen: dict[str, float] = {}
    out = []
    for o in obs:
        t0 = seen.get(o["h"])
        if t0 is not None and o["t"] - t0 <= SAME_PACKET_S:
            continue
        seen[o["h"]] = o["t"]
        out.append(o)
    return out


def flaps(obs: list[dict], limit: int = 50) -> list[dict]:
    """Nodes whose adverts arrive by a different route than the advert
    before. One advert floods in as several copies; the first one counts."""
    by: dict[str, list] = {}
    names: dict[str, str] = {}
    for o in firsts(obs):
        if o["ty"] != "ADVERT" or not o.get("k") or not o["fl"]:
            continue
        by.setdefault(o["k"], []).append(o)
        if o.get("nm"):
            names[o["k"]] = o["nm"]
    out = []
    for k, ads in by.items():
        if len(ads) < 2:
            continue
        routes = [tuple(a["p"]) for a in ads]
        changes = sum(1 for i in range(1, len(routes)) if routes[i] != routes[i - 1])
        out.append({"node": k, "name": names.get(k), "adverts": len(ads), "changes": changes,
                    "distinct": len(set(routes)),
                    "routes": [{"t": a["t"], "path": a["p"]} for a in reversed(ads[-8:])]})
    out.sort(key=lambda r: (-r["changes"], -r["adverts"]))
    return out[:limit]


def depth(obs: list[dict]) -> dict:
    """Fewest and most hops each advertising node is heard at (all copies)."""
    by: dict[str, dict] = {}
    for o in obs:
        if o["ty"] != "ADVERT" or not o.get("k") or not o["fl"] or o.get("n") is None:
            continue
        d = by.setdefault(o["k"], {"node": o["k"], "name": None, "min": o["n"], "max": o["n"], "copies": 0, "t": o["t"]})
        d["min"], d["max"] = min(d["min"], o["n"]), max(d["max"], o["n"])
        d["copies"] += 1
        d["t"] = max(d["t"], o["t"])
        if o.get("nm"):
            d["name"] = o["nm"]
    nodes = sorted(by.values(), key=lambda d: (d["min"], d["max"], d["name"] or d["node"]))
    hist = Counter(d["min"] for d in nodes)
    return {"nodes": nodes[:200], "hist": [{"hops": h, "nodes": hist[h]} for h in sorted(hist)],
            "deepest": max(hist) if hist else None}


def backbone(obs: list[dict], now: float, window_s: float, limit: int = 30) -> dict:
    """Repeaters on the paths of relayed floods heard in the window, at any
    position. Shares add up past 100 % because a path has several repeaters.
    Last: the floods where it was the last hop, the one this radio heard."""
    count: Counter = Counter()
    last: Counter = Counter()
    total = 0
    for o in obs:
        if o["t"] < now - window_s or not o["fl"] or not o["p"]:
            continue
        total += 1
        for h in set(o["p"]):
            count[h] += 1
        last[o["p"][-1]] += 1
    rows = [{"hash": h, "packets": c, "share": round(100 * c / total), "last": last[h]}
            for h, c in count.most_common(limit)]
    return {"relayed": total, "repeaters": rows}


def flooders(obs: list[dict], now: float, window_s: float, limit: int = 30) -> dict:
    """Who sends the most, as far as each packet says: an advert names its
    node; a channel message on a known channel its sender; an addressed
    packet one byte of its sender's key (a hint: several nodes can share
    it); any other flood only the first repeater, the one nearest the
    sender."""
    groups: dict[tuple, dict] = {}
    total = 0
    for o in firsts(obs):
        if o["t"] < now - window_s:
            continue
        total += 1
        if o.get("k"):
            key, name = ("node", o["k"]), o.get("nm")
        elif o.get("who"):
            key, name = ("sender", o["who"]), o["who"]
        elif o.get("s"):
            key, name = ("hint", o["s"]), None
        elif o["fl"] and o["p"]:
            key, name = ("via", o["p"][0]), None
        elif o["fl"] and o.get("n") == 0:
            key, name = ("direct", ""), None
        else:
            key, name = ("unknown", ""), None
        g = groups.setdefault(key, {"kind": key[0], "id": key[1], "name": name, "packets": 0, "types": Counter()})
        g["packets"] += 1
        g["types"][o["ty"]] += 1
        if name and not g["name"]:
            g["name"] = name
    rows = sorted(groups.values(), key=lambda g: -g["packets"])[:limit]
    for g in rows:
        g["share"] = round(100 * g["packets"] / total) if total else 0
        g["types"] = [{"type": t, "packets": c} for t, c in g["types"].most_common(3)]
    return {"packets": total, "origins": rows}


def msgpaths(obs: list[dict], limit: int = 40) -> list[dict]:
    """Every route each channel sender's messages came by, most used first."""
    by: dict[str, dict] = {}
    for o in obs:
        if o["ty"] != "CHANNEL MSG" or not o.get("who") or not o["fl"]:
            continue
        s = by.setdefault(o["who"], {"sender": o["who"], "msgs": set(), "routes": {}, "t": 0})
        s["msgs"].add(o["h"])
        s["t"] = max(s["t"], o["t"])
        r = s["routes"].setdefault(tuple(o["p"]), {"path": o["p"], "msgs": set(), "t": 0})
        r["msgs"].add(o["h"])
        r["t"] = max(r["t"], o["t"])
    out = []
    for s in by.values():
        routes = sorted(s["routes"].values(), key=lambda r: (-len(r["msgs"]), -r["t"]))
        out.append({"sender": s["sender"], "messages": len(s["msgs"]), "t": s["t"], "routes_seen": len(routes),
                    "routes": [{"path": r["path"], "messages": len(r["msgs"]), "t": r["t"]} for r in routes[:8]]})
    out.sort(key=lambda s: (-s["messages"], -s["t"]))
    return out[:limit]


def homereps(obs: list[dict], limit: int = 30) -> list[dict]:
    """Channel senders grouped by the first repeater on their messages'
    path: the one that heard them directly. "" is heard directly here."""
    per_sender: Counter = Counter()
    by: dict[str, Counter] = {}
    for o in firsts(obs):
        if o["ty"] != "CHANNEL MSG" or not o.get("who") or not o["fl"]:
            continue
        rep = o["p"][0] if o["p"] else ""
        by.setdefault(rep, Counter())[o["who"]] += 1
        per_sender[o["who"]] += 1
    out = []
    for rep, senders in by.items():
        out.append({"hash": rep, "messages": sum(senders.values()),
                    "senders": [{"sender": s, "messages": c, "share": round(100 * c / per_sender[s])}
                                for s, c in senders.most_common(20)]})
    out.sort(key=lambda r: (-len(r["senders"]), -r["messages"]))
    return out[:limit]


def _key(r: dict) -> str:
    return str(r.get("public_key") or r.get("node") or "").lower()


def clashes(nodes: list[dict]) -> dict:
    """Repeaters and room servers whose keys start with the same byte. Each
    member gets the shortest key prefix that still names it alone."""
    reps = [r for r in nodes if r.get("network") == "meshcore" and r.get("role") in REPEATER_ROLES and len(_key(r)) >= 2]
    keys = [_key(r) for r in reps]

    def short(k: str) -> str:
        for n in range(1, 9):
            p = k[:2 * n]
            if sum(1 for o in keys if o.startswith(p)) <= 1:
                return p
        return k[:16]

    groups: dict[str, list] = {}
    for r in reps:
        groups.setdefault(_key(r)[:2], []).append(r)
    out = []
    for b, members in groups.items():
        if len(members) < 2:
            continue
        out.append({"byte": b, "members": [{"node": m.get("node"), "name": m.get("name"), "role": m.get("role"),
                                            "short": short(_key(m)), "last_seen": m.get("last_seen")}
                                           for m in sorted(members, key=lambda m: m.get("last_seen") or "", reverse=True)]})
    out.sort(key=lambda g: (-len(g["members"]), g["byte"]))
    return {"repeaters": len(reps), "bytes_used": len(groups), "groups": out}


def names(nodes: list[dict], hashes) -> dict:
    """For each path hash: the repeater it names, or how many it could be."""
    reps = [r for r in nodes if r.get("network") == "meshcore" and r.get("role") in REPEATER_ROLES]
    alln = [r for r in nodes if r.get("network") == "meshcore"]
    out = {}
    for h in hashes:
        if not h:
            continue
        h = h.lower()
        m = [r for r in reps if _key(r).startswith(h)] or [r for r in alln if _key(r).startswith(h)]
        if m:
            out[h] = {"name": m[0].get("name") if len(m) == 1 else None, "node": m[0].get("node") if len(m) == 1 else None,
                      "n": len(m)}
    return out


def summary(obs: list[dict], nodes: list[dict], now: Optional[float] = None, window_s: float = 3600) -> dict:
    now = time.time() if now is None else now
    out = {"since": obs[0]["t"] if obs else None, "copies": len(obs), "window_s": window_s,
           "flaps": flaps(obs), "depth": depth(obs), "backbone": backbone(obs, now, window_s),
           "flooders": flooders(obs, now, window_s), "msgpaths": msgpaths(obs), "homereps": homereps(obs),
           "clashes": clashes(nodes)}
    hs = set()
    for f in out["flaps"]:
        for r in f["routes"]:
            hs.update(r["path"])
    for r in out["backbone"]["repeaters"]:
        hs.add(r["hash"])
    for g in out["flooders"]["origins"]:
        if g["kind"] == "via":
            hs.add(g["id"])
    for s in out["msgpaths"]:
        for r in s["routes"]:
            hs.update(r["path"])
    for r in out["homereps"]:
        hs.add(r["hash"])
    out["names"] = names(nodes, hs)
    return out


LOG = RouteLog()
atexit.register(LOG.save)
