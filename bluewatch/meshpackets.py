"""Mesh 2 trial page: the packet analyser, echoes, network health, status
lights, listeners compared, 24-hour replay, movers and battery runway.
Ideas from MeshEye and Vigito (MalinchevART, GPL-3.0) and live-mesh-map
(sauveteur71, GPL-3.0); ideas only, no code. Own code; the packet parsing
is the one from the old Mesh 3 trial.

- Packet analyser: every LoRa packet a listener board or the own node
  hears, newest 500, with type, sender, hops, signal and hex. Kept in
  memory only, never written to disk.
- Echoes: the same packet heard more than once (through other repeaters,
  or by another listener), with the signal of each copy.
- Network health: five numbers over the last hour, each with what it
  means and a grade (ok, watch, bad).
- Status lights: a node is late when it has been quiet much longer than
  its own usual gap between visits, not after a fixed time.
"""

from __future__ import annotations

import hashlib
import statistics
import struct
import time
from collections import OrderedDict, deque
from datetime import datetime, timedelta
from typing import Optional

MAX_ITEMS = 500
MAX_GROUPS = 3000
MAX_COPIES = 16
DAY_MIN = 24 * 60
VISIT_GAP_MIN = 10        # hits closer than this are one visit
MIN_VISITS = 3            # fewer visits: no usual gap yet (grey light)

MC_TYPES = {0: "REQ", 1: "RESPONSE", 2: "TXT_MSG", 3: "ACK", 4: "ADVERT", 5: "GRP_TXT", 6: "GRP_DATA",
            7: "ANON_REQ", 8: "PATH", 9: "TRACE", 10: "MULTIPART", 11: "CONTROL", 15: "RAW"}
MC_LABEL = {"REQ": "REQUEST", "RESPONSE": "RESPONSE", "TXT_MSG": "DIRECT MSG", "ACK": "ACK", "ADVERT": "ADVERT",
            "GRP_TXT": "CHANNEL MSG", "GRP_DATA": "CHANNEL DATA", "ANON_REQ": "LOGIN/REQ", "PATH": "PATH",
            "TRACE": "TRACE", "MULTIPART": "MULTIPART", "CONTROL": "CONTROL", "RAW": "RAW"}
MT_PORTS = {1: "TEXT", 3: "POSITION", 4: "NODEINFO", 5: "ROUTING", 6: "ADMIN", 8: "WAYPOINT", 67: "TELEMETRY",
            70: "TRACEROUTE", 71: "NEIGHBORINFO", 73: "MAP_REPORT"}
MT_PORT_NAMES = {"TEXT_MESSAGE_APP": "TEXT", "POSITION_APP": "POSITION", "NODEINFO_APP": "NODEINFO",
                 "ROUTING_APP": "ROUTING", "ADMIN_APP": "ADMIN", "WAYPOINT_APP": "WAYPOINT",
                 "TELEMETRY_APP": "TELEMETRY", "TRACEROUTE_APP": "TRACEROUTE", "NEIGHBORINFO_APP": "NEIGHBORINFO",
                 "MAP_REPORT_APP": "MAP_REPORT"}
ROUTES = {0: "flood", 1: "flood", 2: "direct", 3: "direct"}


# --- parsing -------------------------------------------------------------------

def parse_meshcore(raw: bytes) -> Optional[dict]:
    """Type, route, hops, path and sender/receiver hint of a MeshCore packet,
    or None. The hash is MeshCore's own packet hash (type + payload), so
    copies through other repeaters share it."""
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
    out = {"network": "meshcore", "type": MC_LABEL.get(name, name), "route": ROUTES[route],
           "hops": hops if route in (0, 1) else None, "path": path if route in (0, 1) else [],
           "src": None, "dst": None,
           "hash": hashlib.sha256(bytes([ptype]) + (bytes([plen]) if name == "TRACE" else b"") + payload).hexdigest()[:16]}
    if name in ("REQ", "RESPONSE", "TXT_MSG", "PATH") and len(payload) >= 2:
        out["dst"], out["src"] = "#" + payload[0:1].hex(), "#" + payload[1:2].hex()
    elif name == "ANON_REQ" and len(payload) >= 33:
        out["dst"], out["src"] = "#" + payload[0:1].hex(), payload[1:9].hex()
    elif name == "ACK":
        out["hash"] = hashlib.sha256(bytes([ptype]) + payload).hexdigest()[:16]
    return out


def parse_meshtastic(raw: bytes) -> Optional[dict]:
    """Sender, receiver, hops and the relay byte from a Meshtastic header."""
    if len(raw) < 16:
        return None
    to, sender, pid, flags, _chash, _next, relay = struct.unpack_from("<IIIBBBB", raw, 0)
    if sender in (0, 0xFFFFFFFF) or flags & 0x10:
        return None
    hop_limit, hop_start = flags & 0x07, flags >> 5
    hops = hop_start - hop_limit if hop_start and hop_start >= hop_limit else None
    return {"network": "meshtastic", "type": "ENCRYPTED", "route": "flood", "hops": hops,
            "path": ["~" + f"{relay:02x}"] if hops and relay and relay != sender & 0xFF else [],
            "src": f"!{sender:08x}", "dst": None if to == 0xFFFFFFFF else f"!{to:08x}",
            "hash": f"{sender:08x}{pid:08x}"}


def meshtastic_port(channels: dict, raw: bytes) -> Optional[str]:
    """The port of a packet on a known public channel, else None."""
    from . import lorasniff
    try:
        _to, sender, pid, _flags, chash = struct.unpack_from("<IIIBB", raw, 0)
        for _name, key in channels.get(chash, []):
            data = lorasniff.parse_protobuf(lorasniff._aes_ctr(key, lorasniff.meshtastic_nonce(pid, sender), raw[16:]))
            port = data.get(1, [None])[0]
            if isinstance(port, int) and 1 <= port <= 511:
                return MT_PORTS.get(port, f"PORT {port}")
    except (ValueError, TypeError, struct.error):
        pass
    return None


# --- the log -------------------------------------------------------------------

class PacketLog:
    def __init__(self) -> None:
        self.items: deque = deque(maxlen=MAX_ITEMS)
        self.seq = 0
        self.groups: OrderedDict = OrderedDict()   # hash -> group (first heard, copies)
        # epoch minute -> {network: [packets, copies, airtime ms, noise sum, noise n]}
        self.minutes: dict[int, dict[str, list]] = {}
        self.radio: dict = {}                       # meshtx.radio_settings(cfg), set by the daemon
        # (network, node) -> {listener: [packets, snr sum, snr n, rssi sum, rssi n, last]}
        self.heard: OrderedDict = OrderedDict()

    def _airtime(self, network: str, length: int) -> float:
        from . import meshtx
        s = self.radio.get(network)
        try:
            return meshtx.airtime_ms(max(1, length), s) if s else 0.0
        except Exception:
            return 0.0

    def add(self, item: Optional[dict], length: int, rssi=None, snr=None, listener: str = "",
            raw: Optional[bytes] = None, name: Optional[str] = None, now: Optional[float] = None) -> Optional[dict]:
        if not item:
            return None
        now = time.time() if now is None else now
        rssi = float(rssi) if isinstance(rssi, (int, float)) and -150 < rssi < 10 else None
        snr = float(snr) if isinstance(snr, (int, float)) and -40 < snr < 40 else None
        group = self.groups.get(item["hash"])
        if group is not None and now - group["t"] > 600:
            group = None                       # an old hash: a new packet
        if group is None:
            group = {"t": now, "network": item["network"], "type": item["type"], "src": item.get("src"),
                     "name": name, "copies": []}
            self.groups[item["hash"]] = group
            self.groups.move_to_end(item["hash"])
            while len(self.groups) > MAX_GROUPS:
                self.groups.popitem(last=False)
        if name and not group.get("name"):
            group["name"] = name
        copy_no = len(group["copies"]) + 1
        if len(group["copies"]) < MAX_COPIES:
            group["copies"].append({"t": now, "listener": listener, "rssi": rssi, "snr": snr,
                                    "hops": item.get("hops"), "path": item.get("path") or []})
        if item.get("src"):
            k = (item["network"], item["src"])
            per = self.heard.setdefault(k, {})
            self.heard.move_to_end(k)
            while len(self.heard) > MAX_GROUPS:
                self.heard.popitem(last=False)
            st = per.setdefault(listener, [0, 0.0, 0, 0.0, 0, 0.0])
            st[0] += 1
            st[5] = now
            if snr is not None:
                st[1] += snr
                st[2] += 1
            if rssi is not None:
                st[3] += rssi
                st[4] += 1
        self.seq += 1
        row = dict(item, seq=self.seq, t=now, listener=listener, len=length, rssi=rssi, snr=snr,
                   copy=copy_no, name=name or group.get("name"),
                   hex=raw.hex() if raw is not None else None)
        self.items.append(row)
        m = self.minutes.setdefault(int(now // 60), {}).setdefault(item["network"], [0, 0, 0.0, 0.0, 0])
        m[0] += 1
        m[1] += 1 if copy_no > 1 else 0
        m[2] += self._airtime(item["network"], length)
        if rssi is not None and snr is not None:
            m[3] += rssi - snr if snr > 0 else rssi    # noise ~ RSSI - SNR; under the noise, RSSI is the noise
            m[4] += 1
        cutoff = int(now // 60) - DAY_MIN
        for k in [k for k in self.minutes if k < cutoff]:
            del self.minutes[k]
        return row

    def add_raw(self, network: str, raw: bytes, rssi=None, snr=None, listener: str = "",
                channels: Optional[dict] = None, now: Optional[float] = None) -> Optional[dict]:
        """A raw packet from a listener board or the MeshCore node's RX log."""
        name = None
        if network == "meshcore":
            item = parse_meshcore(raw)
            if item and item["type"] == "ADVERT":
                from . import lorasniff
                adv = lorasniff.meshcore_advert(raw)
                if adv:
                    item["src"], name = adv["node"], adv.get("name")
        elif network == "meshtastic":
            item = parse_meshtastic(raw)
            if item and channels:
                item["type"] = meshtastic_port(channels, raw) or "ENCRYPTED"
        else:
            return None
        if item and not name and item.get("src"):
            name = _book_name(network, item["src"])
        return self.add(item, len(raw), rssi, snr, listener, raw, name, now)

    def add_meshtastic(self, packet: dict, listener: str, now: Optional[float] = None) -> Optional[dict]:
        """A packet from the own Meshtastic node (already decoded, no raw bytes)."""
        sender, pid = packet.get("from"), packet.get("id")
        if not isinstance(sender, int) or sender in (0, 0xFFFFFFFF) or not isinstance(pid, int):
            return None
        hops = None
        if packet.get("hopStart") is not None and packet.get("hopLimit") is not None:
            h = int(packet["hopStart"]) - int(packet["hopLimit"])
            hops = h if 0 <= h < 8 else None
        to = packet.get("to")
        port = (packet.get("decoded") or {}).get("portnum")
        relay = packet.get("relayNode")
        item = {"network": "meshtastic", "type": MT_PORT_NAMES.get(port, "ENCRYPTED" if not port else str(port)[:12]),
                "route": "flood", "hops": hops,
                "path": ["~" + f"{relay:02x}"] if hops and isinstance(relay, int) and 0 < relay < 256 else [],
                "src": f"!{sender:08x}", "dst": None if to in (None, 0xFFFFFFFF) else f"!{int(to):08x}",
                "hash": f"{sender:08x}{pid:08x}"}
        raw = packet.get("raw")
        length = 40
        try:
            length = len(raw.SerializeToString()) if raw is not None else 40
        except Exception:
            pass
        return self.add(item, length, packet.get("rxRssi"), packet.get("rxSnr"), listener, None,
                        _book_name("meshtastic", item["src"]), now)

    # --- views ---

    def packets(self, since: int = 0, limit: int = 200) -> list[dict]:
        out = [dict(p) for p in self.items if p["seq"] > since]
        return out[-limit:]

    def echoes(self, limit: int = 40) -> list[dict]:
        """Packets heard more than once, newest first."""
        out = []
        for h, g in reversed(self.groups.items()):
            if len(g["copies"]) > 1:
                out.append(dict(g, hash=h, copies=[dict(c) for c in g["copies"]]))
                if len(out) >= limit:
                    break
        return out

    def listeners(self) -> dict:
        """Listeners compared (Vigito's A/B idea): for each node, which
        listener heard it and how well; nodes only one listener hears, and
        which listener hears better where both do."""
        names = sorted({lst for per in self.heard.values() for lst in per})
        only = {n: 0 for n in names}
        better = {n: 0 for n in names}
        rows = []
        for (net, node), per in reversed(self.heard.items()):
            cells = {}
            for lst, st in per.items():
                cells[lst] = {"packets": st[0], "snr": round(st[1] / st[2], 1) if st[2] else None,
                              "rssi": round(st[3] / st[4]) if st[4] else None, "last": st[5]}
            if len(cells) == 1:
                only[next(iter(cells))] += 1
            else:
                scored = [(c["snr"], lst) for lst, c in cells.items() if c["snr"] is not None]
                if len(scored) >= 2:
                    better[max(scored)[1]] += 1
            rows.append({"network": net, "node": node, "name": _book_name(net, node), "by": cells})
        return {"listeners": names, "only": only, "better": better, "nodes": rows[:300]}

    def health(self, nodes: list[dict], now: Optional[float] = None) -> dict:
        """Five numbers over the last hour, each against the day before."""
        now = time.time() if now is None else now
        here = int(now // 60)
        hour = [self.minutes[k] for k in range(here - 59, here + 1) if k in self.minutes]
        day = [v for k, v in self.minutes.items() if k <= here - 60]
        day_minutes = len({k for k in self.minutes if k <= here - 60})

        def total(rows, i, net=None):
            return sum(v[i] for r in rows for n, v in r.items() if net in (None, n))

        packets = total(hour, 0)
        copies = total(hour, 1)
        per_min = packets / 60
        base = total(day, 0) / day_minutes if day_minutes >= 60 else None
        busy = {n: round(total(hour, 2, n) / 36000, 2) for n in ("meshtastic", "meshcore")}
        noise_now = _avg(total(hour, 3), total(hour, 4))
        noise_day = _avg(total(day, 3), total(day, 4))
        cut1 = datetime.fromtimestamp(now - 3600).isoformat()
        cut24 = datetime.fromtimestamp(now - 86400).isoformat()
        active = sum(1 for r in nodes if (r.get("last_seen") or "") >= cut1)
        known = sum(1 for r in nodes if (r.get("last_seen") or "") >= cut24)
        out = []

        grade = "ok"
        if packets == 0:
            grade = "watch"
        elif base and per_min > 3 * base:
            grade = "bad" if per_min > 6 * base else "watch"
        out.append({"key": "traffic", "label": "Traffic", "value": f"{per_min:.1f}", "unit": "packets/min",
                    "grade": grade, "compare": f"usual {base:.1f}/min" if base is not None else "no day to compare yet",
                    "why": "Packets heard per minute in the last hour. A sudden jump is a chatty node, a broken "
                           "repeater looping, or an advert storm; nothing at all means the listener hears nothing."})
        worst = max(busy.values()) if busy else 0
        out.append({"key": "airtime", "label": "Channel busy", "value": "<0.1" if 0 < worst < 0.1 else f"{worst:.1f}", "unit": "% of the hour",
                    "grade": "ok" if worst < 10 else "watch" if worst < 25 else "bad",
                    "compare": " · ".join(f"{'MT' if n == 'meshtastic' else 'MC'} {v:.1f} %" for n, v in busy.items()),
                    "why": "Time on air of everything heard here, from packet size and the radio preset. Above "
                           "25 % Meshtastic nodes start holding back their own packets and messages get lost."})
        share = round(100 * copies / packets) if packets else 0
        out.append({"key": "repeats", "label": "Repeats", "value": str(share), "unit": "% copies",
                    "grade": "ok" if share < 60 else "watch" if share < 80 else "bad",
                    "compare": f"{copies} of {packets} packets",
                    "why": "How many packets were a copy of one already heard, passed on by another repeater. "
                           "Some is the mesh working; most of all traffic being copies means too many repeaters "
                           "flooding the same packets."})
        if noise_now is None:
            out.append({"key": "noise", "label": "Noise floor", "value": "–", "unit": "dBm", "grade": "watch",
                        "compare": "no signal readings yet",
                        "why": "The background noise on the mesh frequency, from RSSI and SNR of each packet."})
        else:
            rise = noise_now - noise_day if noise_day is not None else 0
            out.append({"key": "noise", "label": "Noise floor", "value": f"{noise_now:.0f}", "unit": "dBm",
                        "grade": "ok" if rise <= 6 else "watch" if rise <= 10 else "bad",
                        "compare": f"usual {noise_day:.0f} dBm" if noise_day is not None else "no day to compare yet",
                        "why": "The background noise on the mesh frequency, from RSSI and SNR of each packet. "
                               "Higher than usual means something nearby is loud on the band and weak nodes "
                               "drown."})
        out.append({"key": "nodes", "label": "Active nodes", "value": str(active), "unit": f"of {known}",
                    "grade": "ok" if active or not known else "watch",
                    "compare": "heard in the last hour, of those heard in 24 h",
                    "why": "Nodes heard in the last hour, against all heard in the last 24 hours. Many fewer than "
                           "usual points at a dead repeater or a deaf listener."})
        return {"metrics": out, "packets_hour": packets}


def _avg(s: float, n: int) -> Optional[float]:
    return s / n if n else None


def _book_name(network: str, node: str) -> Optional[str]:
    from . import meshnodes
    row = meshnodes.BOOK.nodes.get((network, node))
    return (row or {}).get("name")


# --- status lights ---------------------------------------------------------------

def usual_gap(minutes: list[int]) -> tuple[Optional[float], int]:
    """A node's usual gap between visits in minutes (median), and the visits.
    Minutes heard close together are one visit."""
    visits = []
    for m in sorted(set(minutes)):
        if not visits or m - visits[-1][1] > VISIT_GAP_MIN:
            visits.append([m, m])
        else:
            visits[-1][1] = m
    if len(visits) < MIN_VISITS:
        return None, len(visits)
    gaps = [b[0] - a[0] for a, b in zip(visits, visits[1:])]
    return float(statistics.median(gaps)), len(visits)


def light(late_min: Optional[float], usual: Optional[float]) -> str:
    if late_min is None:
        return "grey"
    if usual is None:
        return "grey"
    usual = max(usual, 15.0)
    r = late_min / usual
    return "green" if r <= 1.5 else "yellow" if r <= 3 else "orange" if r <= 6 else "red"


def lights(hits: list[tuple], rows: list[dict], now: Optional[datetime] = None) -> list[dict]:
    """hits: (network, node, ts) from mesh_hits. One row per node in the book."""
    now = now or datetime.now()
    by: dict[tuple[str, str], list[int]] = {}
    for net, node, ts in hits:
        try:
            by.setdefault((net, node), []).append(int(datetime.fromisoformat(ts).timestamp() // 60))
        except (TypeError, ValueError):
            continue
    out = []
    now_min = now.timestamp() / 60
    for r in rows:
        key = (r["network"], r["node"])
        usual, visits = usual_gap(by.get(key, []))
        late = None
        try:
            late = max(0.0, now_min - datetime.fromisoformat(r["last_seen"]).timestamp() / 60)
        except (TypeError, ValueError, KeyError):
            pass
        out.append({"network": key[0], "node": key[1], "name": r.get("name"), "role": r.get("role"),
                    "public_key": r.get("public_key"), "last_seen": r.get("last_seen"),
                    "late_min": round(late) if late is not None else None,
                    "usual_min": round(usual) if usual is not None else None, "visits": visits,
                    "light": light(late, usual)})
    order = {"red": 0, "orange": 1, "yellow": 2, "green": 3, "grey": 4}
    out.sort(key=lambda x: (order[x["light"]], x["late_min"] if x["late_min"] is not None else 1e9))
    return out


# --- 24-hour replay, movers, battery runway ------------------------------------

REPLAY_SLOT_MIN = 10


def _db(lat1, lon1, lat2, lon2) -> tuple[float, float]:
    from . import meshradar
    return meshradar.distance_m(lat1, lon1, lat2, lon2), meshradar.bearing_deg(lat1, lon1, lat2, lon2)


def replay(hits: list[tuple], rows: list[dict], here: Optional[tuple], now: Optional[datetime] = None) -> dict:
    """The last 24 hours in 10-minute slots: which nodes were heard in each
    (live-mesh-map's replay idea). Each node with its distance and bearing
    from here when both positions are known."""
    now = now or datetime.now()
    start = now - timedelta(hours=24)
    slots: dict[tuple[str, str], set[int]] = {}
    for net, node, ts in hits:
        try:
            t = datetime.fromisoformat(ts)
        except (TypeError, ValueError):
            continue
        if t < start:
            continue
        slots.setdefault((net, node), set()).add(int((t - start).total_seconds() // (REPLAY_SLOT_MIN * 60)))
    book = {(r["network"], r["node"]): r for r in rows}
    nodes = []
    for (net, node), s in slots.items():
        r = book.get((net, node)) or {}
        d = b = None
        if here and r.get("lat") is not None and r.get("lon") is not None:
            d, b = _db(here[0], here[1], r["lat"], r["lon"])
        nodes.append({"network": net, "node": node, "name": r.get("name"), "role": r.get("role"),
                      "distance_m": round(d) if d is not None else None, "bearing": round(b) if b is not None else None,
                      "slots": sorted(s)})
    nodes.sort(key=lambda n: -len(n["slots"]))
    return {"start": start.isoformat(timespec="seconds"), "slot_min": REPLAY_SLOT_MIN,
            "slots": 24 * 60 // REPLAY_SLOT_MIN, "nodes": nodes[:400]}


def movers(positions: list[dict], rows: list[dict], here: Optional[tuple]) -> list[dict]:
    """Nodes that moved in the given positions (a day's trail): how far
    along their trail, from where to where, and their distance from here at
    the start and the end, for the zone watch on the page."""
    by: dict[tuple[str, str], list[dict]] = {}
    for p in positions:
        by.setdefault((p["network"], p["node"]), []).append(p)
    book = {(r["network"], r["node"]): r for r in rows}
    out = []
    for key, ps in by.items():
        if len(ps) < 2:
            continue
        ps.sort(key=lambda p: p["ts"])
        path = sum(_db(a["lat"], a["lon"], b["lat"], b["lon"])[0] for a, b in zip(ps, ps[1:]))
        r = book.get(key) or {}
        item = {"network": key[0], "node": key[1], "name": r.get("name"), "role": r.get("role"),
                "points": len(ps), "path_m": round(path), "first_ts": ps[0]["ts"], "last_ts": ps[-1]["ts"],
                "straight_m": round(_db(ps[0]["lat"], ps[0]["lon"], ps[-1]["lat"], ps[-1]["lon"])[0])}
        if here:
            item["from_here_start_m"] = round(_db(here[0], here[1], ps[0]["lat"], ps[0]["lon"])[0])
            item["from_here_end_m"] = round(_db(here[0], here[1], ps[-1]["lat"], ps[-1]["lon"])[0])
        out.append(item)
    out.sort(key=lambda x: -x["path_m"])
    return out[:100]


def runway(telemetry: list[dict], rows: list[dict], now: Optional[datetime] = None) -> list[dict]:
    """Battery runway (live-mesh-map's node autonomy idea): the battery
    trend of each node over its last 48 hours of reports, and how many hours
    are left at that rate. 101 % means outside power."""
    now = now or datetime.now()
    since = (now - timedelta(hours=48)).isoformat()
    by: dict[tuple[str, str], list[tuple[float, float]]] = {}
    for t in telemetry:
        b = t.get("battery")
        if not isinstance(b, (int, float)) or t.get("ts", "") < since:
            continue
        try:
            h = datetime.fromisoformat(t["ts"]).timestamp() / 3600
        except (TypeError, ValueError, KeyError):
            continue
        by.setdefault((t["network"], t["node"]), []).append((h, float(b)))
    book = {(r["network"], r["node"]): r for r in rows}
    out = []
    for key, pts in by.items():
        pts.sort()
        last = pts[-1][1]
        r = book.get(key) or {}
        item = {"network": key[0], "node": key[1], "name": r.get("name"), "role": r.get("role"),
                "battery": round(last), "reports": len(pts), "slope": None, "hours_left": None, "state": "unknown"}
        if last > 100:
            item["state"] = "powered"
        elif len(pts) >= 3 and pts[-1][0] - pts[0][0] >= 3:
            n = len(pts)
            mx, my = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
            den = sum((p[0] - mx) ** 2 for p in pts)
            slope = sum((p[0] - mx) * (p[1] - my) for p in pts) / den if den else 0.0
            item["slope"] = round(slope, 2)
            if slope < -0.05:
                item["state"], item["hours_left"] = "draining", round(last / -slope)
            elif slope > 0.05:
                item["state"] = "charging"
            else:
                item["state"] = "steady"
        out.append(item)
    order = {"draining": 0, "steady": 1, "charging": 2, "unknown": 3, "powered": 4}
    out.sort(key=lambda x: (order[x["state"]], x["hours_left"] if x["hours_left"] is not None else 1e9, x["battery"]))
    return out


LOG = PacketLog()
