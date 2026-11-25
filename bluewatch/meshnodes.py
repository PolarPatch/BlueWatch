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
KEEP_FIELDS = ("name", "short_name", "role", "lat", "lon", "public_key", "hw")
# What a node says about its own power and air (Meshtastic telemetry), kept
# with its time. battery 101 means it runs on outside power.
TELEMETRY_FIELDS = ("battery", "voltage", "ch_util", "air_util", "temp", "humidity", "uptime")
# Heard again after this long away: a "back" event for the Mesh 2 alerts.
BACK_AFTER_DAYS = 3
ME = "me"   # the own node, as one end of a link
# A node's position is added to its trail when it moves at least this far.
TRAIL_MIN_MOVE_M = 50


def _moved_m(lat1, lon1, lat2, lon2) -> float:
    """Rough distance in metres, good enough to tell a move from a jitter."""
    import math
    dx = (lon2 - lon1) * 111320 * math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot(dx, (lat2 - lat1) * 111320)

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
        # Radio links seen in the mesh (Mesh 2 map): (network, a, b) with a < b
        # -> [packets, last heard, last snr]. An end is a node id, ME, or for
        # MeshCore "#ab12" (the first bytes of a repeater's key from a path).
        self.links: dict[tuple[str, str, str], list] = {}
        self.dirty_links: set[tuple[str, str, str]] = set()
        self.telemetry: list[tuple] = []     # (network, node, ts, *TELEMETRY_FIELDS) to save
        self.events: list[tuple[str, dict]] = []   # ("new" | "back", row) for alerts
        self.mqtt_skipped = 0                 # Meshtastic packets that came over the internet
        self.positions: list[tuple] = []      # (network, node, ts, lat, lon) for trails, to save

    def _keep(self, row: dict, info: dict, now: datetime) -> None:
        """Copy what a node says about itself; a new position goes on its trail."""
        lat, lon = info.get("lat"), info.get("lon")
        if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
            old_lat, old_lon = row.get("lat"), row.get("lon")
            if old_lat is None or old_lon is None or _moved_m(old_lat, old_lon, lat, lon) >= TRAIL_MIN_MOVE_M:
                self.positions.append((row["network"], row["node"], now.isoformat(timespec="seconds"),
                                       round(float(lat), 6), round(float(lon), 6)))
                del self.positions[:-5000]
        for f in KEEP_FIELDS:
            if info.get(f) not in (None, ""):
                row[f] = info[f]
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
            self._event("new", row)
        elif not repeat and row.get("last_seen"):
            try:
                away = now - datetime.fromisoformat(row["last_seen"])
            except ValueError:
                away = None
            if away is not None and away.days >= BACK_AFTER_DAYS:
                self._event("back", dict(row, away_days=away.days))
        self._keep(row, info, now)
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
        self._keep(row, info, last_seen or datetime.now())
        if info.get("hops") is not None and row.get("min_hops") is None:
            row["min_hops"] = row["hops"] = info["hops"]
        self.dirty.add(key)

    def _event(self, kind_: str, row: dict) -> None:
        self.events.append((kind_, row))
        del self.events[:-50]

    def link(self, network: str, a: str, b: str, now: Optional[datetime] = None, snr=None) -> None:
        """Two ends heard talking over the air: a relay and who it heard, a
        node heard directly by us, or a node's own neighbour list."""
        if not a or not b or a == b:
            return
        a, b = sorted((a, b))
        k = (network, a, b)
        rec = self.links.setdefault(k, [0, None, None])
        rec[0] += 1
        rec[1] = (now or datetime.now()).isoformat(timespec="seconds")
        if isinstance(snr, (int, float)) and -40 < snr < 40:
            rec[2] = round(float(snr), 1)
        self.dirty_links.add(k)
        if len(self.links) > 20000:
            self.links.pop(min(self.links, key=lambda x: self.links[x][1] or ""))

    def path_links(self, network: str, path: list[str], sender: Optional[str] = None,
                   now: Optional[datetime] = None, snr=None) -> None:
        """A flood packet's path, in the order the repeaters passed it on: each
        repeater heard the one before, and we heard the last one."""
        ends = ([sender] if sender else []) + list(path) + [ME]
        for i in range(len(ends) - 1):
            self.link(network, ends[i], ends[i + 1], now, snr if i == len(ends) - 2 else None)

    def load_links(self, rows: list[dict]) -> None:
        for r in rows:
            self.links[(r["network"], r["a"], r["b"])] = [r["packets"], r["last_seen"], r.get("snr")]

    def take_links(self) -> list[tuple]:
        out = [(k[0], k[1], k[2], *self.links[k]) for k in self.dirty_links if k in self.links]
        self.dirty_links.clear()
        return out

    def set_telemetry(self, network: str, node: str, values: dict, now: Optional[datetime] = None) -> None:
        """Battery, voltage, air and climate a node sends about itself."""
        row = self.nodes.get((network, node))
        clean = {}
        for f in TELEMETRY_FIELDS:
            v = values.get(f)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v:
                clean[f] = round(float(v), 2)
        if row is None or not clean:
            return
        ts = (now or datetime.now()).isoformat(timespec="seconds")
        row.update(clean)
        row["telemetry_at"] = ts
        self.dirty.add((network, node))
        self.telemetry.append((network, node, ts, *(clean.get(f) for f in TELEMETRY_FIELDS)))
        del self.telemetry[:-5000]

    def take_telemetry(self) -> list[tuple]:
        out, self.telemetry = self.telemetry, []
        return out

    def take_positions(self) -> list[tuple]:
        out, self.positions = self.positions, []
        return out

    def take_events(self) -> list[tuple[str, dict]]:
        out, self.events = self.events, []
        return out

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
