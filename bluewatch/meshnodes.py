"""Mesh nodes heard by a LoRa sniffer, for the node list on the Mesh page.

lorasniff.node_from_packet() says which node a packet came from (and, on
public channels or in a signed MeshCore advert, its name, role and the
position it gives out about itself). NodeBook keeps one row per node in
memory; the daemon saves changed rows to the mesh_nodes table every 30 s
and loads them back on start.

A relayed packet only says the node exists somewhere in the mesh; the hop
count says how far away it is in the mesh, and 0 hops means it was heard
directly. RSSI/SNR are of the copy heard here, which may come from a
repeater. Idea from valleytechsolutions/Quartermaster (MIT); own code.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

MAX_NODES = 5000
KEEP_FIELDS = ("name", "short_name", "role", "lat", "lon", "public_key")

# Kinds for the Mesh page's day ring (meshactivity.py).
_REPEATER_ROLES = {"repeater", "router", "router + client", "router (late)"}
_COMPANION_ROLES = {"companion", "client", "client (mute)", "client (hidden)", "client (base)", "TAK"}

# Meshtastic's role names as the Python library gives them (User.role).
MESHTASTIC_ROLE_NAMES = {
    "CLIENT": "client", "CLIENT_MUTE": "client (mute)", "ROUTER": "router", "ROUTER_CLIENT": "router + client",
    "REPEATER": "repeater", "TRACKER": "tracker", "SENSOR": "sensor", "TAK": "TAK", "CLIENT_HIDDEN": "client (hidden)",
    "LOST_AND_FOUND": "lost and found", "TAK_TRACKER": "TAK tracker", "ROUTER_LATE": "router (late)", "CLIENT_BASE": "client (base)",
}


def kind(role: Optional[str]) -> str:
    """companion, repeater or other (room servers, sensors, trackers, unknown)."""
    if role in _REPEATER_ROLES:
        return "repeater"
    if role in _COMPANION_ROLES:
        return "companion"
    return "other"


class NodeBook:
    def __init__(self) -> None:
        self.nodes: dict[tuple[str, str], dict] = {}
        self.dirty: set[tuple[str, str]] = set()
        self._packets: dict = {}   # packet key -> None: copies of one packet count once
        # For the day ring: (network, node, minute) a node was heard, and
        # packets per (network, minute) including those that name no node.
        self.hits: set[tuple[str, str, str]] = set()
        # (network, minute) -> [packets, rssi sum, rssi n, rssi min, rssi max, snr sum, snr n]
        self.traffic: dict[tuple[str, str], list] = {}

    def load(self, rows: list[dict]) -> None:
        for r in rows:
            self.nodes[(r["network"], r["node"])] = dict(r)

    def note(self, info: Optional[dict], rssi=None, snr=None, now: Optional[datetime] = None) -> None:
        if not info or not info.get("node"):
            return
        now = now or datetime.now()
        key = (info["network"], info["node"])
        packet = info.get("packet")
        repeat = packet is not None and (key, packet) in self._packets
        if packet is not None and not repeat:
            self._packets[(key, packet)] = None
            if len(self._packets) > 4000:
                self._packets.pop(next(iter(self._packets)))
        row = self.nodes.get(key)
        if row is None:
            if len(self.nodes) >= MAX_NODES:
                oldest = min(self.nodes, key=lambda k: self.nodes[k]["last_seen"])
                del self.nodes[oldest]
            row = self.nodes[key] = {"network": key[0], "node": key[1], "first_seen": now.isoformat(),
                                     "packets": 0, "best_rssi": None, "min_hops": None}
        for f in KEEP_FIELDS:
            if info.get(f) not in (None, ""):
                row[f] = info[f]
        row["last_seen"] = now.isoformat()
        self.hits.add((key[0], key[1], now.replace(second=0, microsecond=0).isoformat()))
        if not repeat:
            row["packets"] = (row.get("packets") or 0) + 1
            hops = info.get("hops")
            row["hops"] = hops
            if hops is not None and (row.get("min_hops") is None or hops < row["min_hops"]):
                row["min_hops"] = hops
            if rssi is not None:
                row["rssi"] = rssi
                if row.get("best_rssi") is None or rssi > row["best_rssi"]:
                    row["best_rssi"] = rssi
            if snr is not None:
                row["snr"] = snr
        self.dirty.add(key)

    def count_packet(self, network: str, now: Optional[datetime] = None, rssi=None, snr=None) -> None:
        """One packet heard on a network, whether or not it names its sender,
        with its signal for the Mesh page's reception chart."""
        k = (network, (now or datetime.now()).replace(second=0, microsecond=0).isoformat())
        t = self.traffic.setdefault(k, [0, 0.0, 0, None, None, 0.0, 0])
        t[0] += 1
        if isinstance(rssi, (int, float)) and -150 < rssi < 10:
            t[1] += rssi
            t[2] += 1
            t[3] = rssi if t[3] is None else min(t[3], rssi)
            t[4] = rssi if t[4] is None else max(t[4], rssi)
        if isinstance(snr, (int, float)) and -40 < snr < 40:
            t[5] += snr
            t[6] += 1

    def learn(self, info: dict, last_seen: Optional[datetime] = None) -> None:
        """What a node's own contact list or node database says about a node:
        name, role, position, key. Counts no packet. A node not in the book is
        added only with a time it was last heard."""
        if not info or not info.get("node"):
            return
        key = (info["network"], info["node"])
        row = self.nodes.get(key)
        if row is None:
            if last_seen is None:
                return
            row = self.nodes[key] = {"network": key[0], "node": key[1], "first_seen": last_seen.isoformat(),
                                     "last_seen": last_seen.isoformat(), "packets": 0, "best_rssi": None, "min_hops": None}
        elif last_seen is not None and last_seen.isoformat() > (row.get("last_seen") or ""):
            row["last_seen"] = last_seen.isoformat()
        for f in KEEP_FIELDS:
            if info.get(f) not in (None, ""):
                row[f] = info[f]
        if info.get("hops") is not None and row.get("min_hops") is None:
            row["min_hops"] = row["hops"] = info["hops"]
        self.dirty.add(key)

    def take_activity(self) -> tuple[list[tuple], list[tuple]]:
        hits, traffic = sorted(self.hits), sorted((n, ts, *v) for (n, ts), v in self.traffic.items())
        self.hits, self.traffic = set(), {}
        return hits, traffic

    def take_dirty(self) -> list[dict]:
        rows = [dict(self.nodes[k]) for k in self.dirty if k in self.nodes]
        self.dirty.clear()
        return rows

    def rows(self, network: Optional[str] = None) -> list[dict]:
        out = [dict(r) for r in self.nodes.values() if network in (None, r["network"])]
        out.sort(key=lambda r: r.get("last_seen") or "", reverse=True)
        return out


BOOK = NodeBook()
