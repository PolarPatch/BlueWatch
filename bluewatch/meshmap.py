"""The Mesh 2 page: the mesh on a map, its links and routes, hops, power and
alerts. A trial page next to Mesh; what works moves over later.

Everything here is heard, never asked for: links come from relays heard
(Meshtastic's relay byte and hop count), from MeshCore flood paths (each
repeater adds a byte of its key as it passes a packet on) and from
Meshtastic neighbour lists nodes send on their own. Ideas from MeshMonitor
(BSD-3: hop distribution, solar nodes), OverMesh (MIT: new and returning
node alerts), MeshDash (GPL-3, idea only: cold nodes), meshcore-gui (MIT:
message route on a map), meshtastic-groundcontrol (Apache-2.0: links by
packet count) and meshinfo (GPL-3, idea only: neighbour links). Own code.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional

from . import meshnodes, meshradar

COLD_HOURS = 24          # not heard for this long: a cold node
MOVING_M = 500           # a trail this long (end to end, 7 days): a moving node
NETWORKS = ("meshtastic", "meshcore")
SOLAR_MIN_SWING = 8      # battery points up by day, down by night
SOLAR_MIN_DAYS = 2


def _age_s(ts: Optional[str], now: datetime) -> Optional[int]:
    try:
        return max(0, int((now - datetime.fromisoformat(str(ts))).total_seconds()))
    except (TypeError, ValueError):
        return None


def resolver(rows: list[dict]):
    """A function that turns a link end into a node key "network|node", "me",
    or None when it cannot be told which node it is. A MeshCore "#ab" end is
    the first byte(s) of a repeater's key: it counts only when exactly one
    known node fits, repeaters and room servers first."""
    by_key = {(r["network"], r["node"]): r for r in rows}
    mc = [r for r in rows if r["network"] == "meshcore" and r.get("public_key")]
    cache: dict[str, Optional[str]] = {}

    def resolve(network: str, end: str) -> Optional[str]:
        if end == meshnodes.ME:
            return "me"
        if not end.startswith("#"):
            return f"{network}|{end}" if (network, end) in by_key else None
        if end in cache:
            return cache[end]
        prefix = end[1:].lower()
        fits = [r for r in mc if r["public_key"].lower().startswith(prefix)]
        relays = [r for r in fits if meshnodes.kind(r.get("role")) == "repeater" or r.get("role") == "room server"]
        pick = relays if relays else fits
        cache[end] = f"meshcore|{pick[0]['node']}" if len(pick) == 1 else None
        return cache[end]

    return resolve


def solar_nodes(telemetry: list[dict]) -> dict[str, dict]:
    """Nodes whose battery climbs by day and drops by night, as a solar node
    does (MeshMonitor's idea). Per node: days that fit and the day shape
    (mean battery per hour). A node on outside power (101) is not solar."""
    per: dict[str, dict] = defaultdict(lambda: defaultdict(list))
    plugged: set[str] = set()
    for t in telemetry:
        b = t.get("battery")
        if b is None:
            continue
        key = f"{t['network']}|{t['node']}"
        if b > 100:
            plugged.add(key)
            continue
        try:
            ts = datetime.fromisoformat(t["ts"])
        except (TypeError, ValueError):
            continue
        per[key][ts.date()].append((ts.hour, float(b)))
    out = {}
    for key, days in per.items():
        if key in plugged:
            continue
        good, hours = 0, defaultdict(list)
        for samples in days.values():
            for h, b in samples:
                hours[h].append(b)
            morning = [b for h, b in samples if 4 <= h < 10]
            afternoon = [b for h, b in samples if 12 <= h < 18]
            if morning and afternoon and max(afternoon) - min(morning) >= SOLAR_MIN_SWING:
                good += 1
        if good >= SOLAR_MIN_DAYS:
            out[key] = {"days": good, "shape": [round(sum(hours[h]) / len(hours[h]), 1) if hours[h] else None
                                                 for h in range(24)]}
    return out


def trails(positions: list[dict]) -> dict[str, list[list]]:
    """Per node with two or more positions: [[lat, lon, ts], ...], oldest
    first, at most 200 points (the newest)."""
    per: dict[str, list[list]] = defaultdict(list)
    for p in positions:
        per[f"{p['network']}|{p['node']}"].append([p["lat"], p["lon"], p["ts"]])
    return {k: v[-200:] for k, v in per.items() if len(v) > 1}


def _span_m(points: list[list]) -> float:
    best = 0.0
    for p in points:
        best = max(best, meshradar.distance_m(points[0][0], points[0][1], p[0], p[1]))
    return best


def records(here, nodes: list[dict], links: list[dict], routes: list[dict]) -> dict:
    """The mesh's records per network ("all" too): the farthest node heard
    directly, the farthest node at all, the longest link between two placed
    ends, the longest route and the node with the most links."""
    pos = {n["key"]: (n["lat"], n["lon"]) for n in nodes if n.get("lat") is not None and n.get("lon") is not None}
    if here:
        pos["me"] = (here[0], here[1])
    by_key = {n["key"]: n for n in nodes}
    out = {}
    for net in ("all",) + NETWORKS:
        mine = [n for n in nodes if net in ("all", n["network"])]
        placed = [n for n in mine if n.get("distance_m") is not None]
        direct = [n for n in placed if n.get("min_hops") == 0]
        rec: dict = {}
        if direct:
            n = max(direct, key=lambda n: n["distance_m"])
            rec["farthest_direct"] = {"key": n["key"], "distance_m": n["distance_m"]}
        if placed:
            n = max(placed, key=lambda n: n["distance_m"])
            rec["farthest"] = {"key": n["key"], "distance_m": n["distance_m"], "hops": n.get("min_hops")}
        best = None
        for ln in links:
            if net not in ("all", ln["network"]) or ln["a"] not in pos or ln["b"] not in pos:
                continue
            d = meshradar.distance_m(*pos[ln["a"]], *pos[ln["b"]])
            if best is None or d > best["distance_m"]:
                best = {"a": ln["a"], "b": ln["b"], "distance_m": round(d), "packets": ln.get("packets")}
        if best:
            rec["longest_link"] = best
        rs = [r for r in routes if net in ("all", "meshcore")]
        if rs:
            r = max(rs, key=lambda r: r["hops"])
            if r["hops"]:
                rec["longest_route"] = {"id": r["id"], "hops": r["hops"], "sender": r["sender"]}
        degree: dict[str, int] = defaultdict(int)
        for ln in links:
            if net in ("all", ln["network"]):
                for end in (ln["a"], ln["b"]):
                    if end in by_key:
                        degree[end] += 1
        if degree:
            k = max(degree, key=lambda k: degree[k])
            rec["most_links"] = {"key": k, "links": degree[k]}
        out[net] = rec
    return out


def relays(links: list[dict], limit: int = 12) -> list[dict]:
    """Nodes that carry the most: packets over the links they are an end of,
    and how many others they link. Our own node is left out."""
    per: dict[str, dict] = {}
    for ln in links:
        for end, other in ((ln["a"], ln["b"]), (ln["b"], ln["a"])):
            if end == "me":
                continue
            r = per.setdefault(end, {"key": end, "network": ln["network"], "packets": 0, "partners": set()})
            r["packets"] += ln.get("packets") or 0
            r["partners"].add(other)
    out = sorted(per.values(), key=lambda r: (-r["packets"], r["key"]))[:limit]
    return [dict(r, partners=len(r["partners"])) for r in out]


def week(hours: list[tuple]) -> dict[str, list[list]]:
    """db.get_mesh_hours() rows to a weekday x hour grid per network ("all"
    too): the mean number of nodes heard in that hour on that weekday.
    Rows are Monday first."""
    sums = {net: [[0.0] * 24 for _ in range(7)] for net in ("all",) + NETWORKS}
    days: dict[int, set] = defaultdict(set)
    per_all: dict[tuple, float] = defaultdict(float)
    for net, day, hour, n in hours:
        try:
            wd = datetime.fromisoformat(day).weekday()
        except (TypeError, ValueError):
            continue
        if not 0 <= int(hour) < 24:
            continue
        days[wd].add(day)
        if net in sums:
            sums[net][wd][int(hour)] += n
        per_all[(wd, int(hour))] += n
    for (wd, h), n in per_all.items():
        sums["all"][wd][h] = n
    for net in sums:
        for wd in range(7):
            d = len(days[wd]) or 1
            sums[net][wd] = [round(v / d, 1) for v in sums[net][wd]]
    return sums


def new_per_day(rows: list[dict], now: Optional[datetime] = None, days: int = 30) -> dict[str, list[int]]:
    """Nodes heard for the first time, per day over the last 30 days, oldest
    day first, per network."""
    now = now or datetime.now()
    start = (now - timedelta(days=days - 1)).date()
    out = {net: [0] * days for net in NETWORKS}
    for r in rows:
        try:
            d = (datetime.fromisoformat(str(r.get("first_seen"))).date() - start).days
        except (TypeError, ValueError):
            continue
        if 0 <= d < days and r["network"] in out:
            out[r["network"]][d] += 1
    return out


def node_hours(hours: list[tuple]) -> list[float]:
    """One node's db.get_mesh_hours() rows: mean minutes heard per hour of day."""
    total, days = [0.0] * 24, set()
    for _net, day, hour, n in hours:
        if 0 <= int(hour) < 24:
            total[int(hour)] += n
            days.add(day)
    d = len(days) or 1
    return [round(v / d, 1) for v in total]


def build(here: Optional[tuple[float, float, str]], rows: list[dict], links: list[dict],
          messages: list[dict], telemetry: list[dict], favorites: set[str],
          now: Optional[datetime] = None, positions: Optional[list[dict]] = None,
          hours: Optional[list[tuple]] = None) -> dict:
    now = now or datetime.now()
    resolve = resolver(rows)
    solar = solar_nodes(telemetry)
    trail = trails(positions or [])
    nodes = []
    hops: dict[str, list[int]] = {"meshtastic": [0] * 9, "meshcore": [0] * 9}   # 0..7 hops, then unknown
    for r in rows:
        key = f"{r['network']}|{r['node']}"
        age = _age_s(r.get("last_seen"), now)
        n = {k: r.get(k) for k in ("network", "node", "name", "short_name", "role", "lat", "lon", "hw", "packets",
                                   "rssi", "best_rssi", "snr", "hops", "min_hops", "first_seen", "last_seen",
                                   "battery", "voltage", "ch_util", "air_util", "temp", "humidity", "uptime",
                                   "telemetry_at")}
        n.update(key=key, kind=meshnodes.kind(r.get("role")), age_s=age, favorite=key in favorites,
                 cold=age is not None and age > COLD_HOURS * 3600, solar=key in solar,
                 moving=key in trail and _span_m(trail[key]) >= MOVING_M)
        if here and r.get("lat") is not None and r.get("lon") is not None:
            n["distance_m"] = round(meshradar.distance_m(here[0], here[1], r["lat"], r["lon"]))
            n["bearing"] = round(meshradar.bearing_deg(here[0], here[1], r["lat"], r["lon"]), 1)
        nodes.append(n)
        if r["network"] in hops and age is not None and age < 7 * 86400:
            h = r.get("min_hops")
            hops[r["network"]][h if isinstance(h, int) and 0 <= h < 8 else 8] += 1
    out_links, unresolved = [], 0
    for ln in links:
        a, b = resolve(ln["network"], ln["a"]), resolve(ln["network"], ln["b"])
        if not a or not b or a == b:
            unresolved += 1
            continue
        out_links.append({"network": ln["network"], "a": a, "b": b, "packets": ln.get("packets") or 0,
                          "last_seen": ln.get("last_seen"), "age_s": _age_s(ln.get("last_seen"), now),
                          "snr": ln.get("snr")})
    by_name = {}
    for r in rows:
        if r["network"] == "meshcore" and r.get("name"):
            by_name.setdefault(r["name"], f"meshcore|{r['node']}")
    routes = []
    for m in messages:
        if m.get("network") != "meshcore" or m.get("path") is None:
            continue
        hashes = [h for h in str(m["path"]).split(",") if h]
        steps = [{"hash": None, "key": by_name.get(m.get("sender_name") or "")}]
        steps += [{"hash": h, "key": resolve("meshcore", "#" + h)} for h in hashes]
        steps.append({"hash": None, "key": "me"})
        routes.append({"id": m.get("id"), "ts": m.get("received_at"), "sender": m.get("sender_name"),
                       "channel": m.get("channel"), "text": (m.get("text") or "")[:140], "hops": len(hashes),
                       "steps": steps})
    return {
        "here": {"lat": here[0], "lon": here[1], "source": here[2]} if here else None,
        "nodes": nodes, "links": out_links, "unresolved_links": unresolved, "routes": routes[:60],
        "hops": hops, "solar": solar, "cold_hours": COLD_HOURS, "trails": trail,
        "records": records(here, nodes, out_links, routes), "relays": relays(out_links),
        "week": week(hours or []), "new_per_day": new_per_day(rows, now),
        "stats": {"nodes": len(nodes), "placed": sum(1 for n in nodes if n.get("lat") is not None),
                  "cold": sum(1 for n in nodes if n["cold"]), "favorites": sum(1 for n in nodes if n["favorite"]),
                  "links": len(out_links), "moving": sum(1 for n in nodes if n["moving"]), "mqtt_skipped": meshnodes.BOOK.mqtt_skipped,
                  "with_telemetry": sum(1 for n in nodes if n.get("telemetry_at"))},
    }


def node_history(telemetry: list[dict], network: str, node: str) -> list[dict]:
    """One node's telemetry over time, for its charts."""
    return [{k: t.get(k) for k in ("ts", "battery", "voltage", "ch_util", "air_util", "temp", "humidity")}
            for t in telemetry if t["network"] == network and t["node"] == node]


def feed(rows: list[dict], messages: list[dict], now: Optional[datetime] = None) -> list[dict]:
    """Items for the RSS feed (meshcore-hub's idea): new nodes of the last 7
    days and the latest public messages, newest first."""
    now = now or datetime.now()
    since = (now - timedelta(days=7)).isoformat()
    items = []
    for r in rows:
        if (r.get("first_seen") or "") >= since:
            net = "MeshCore" if r["network"] == "meshcore" else "Meshtastic"
            name = r.get("name") or r.get("short_name") or r["node"]
            items.append({"ts": r["first_seen"], "title": f"New {net} node: {name}",
                          "text": f"{net} {r.get('role') or 'node'} {name} ({r['node']}) heard for the first time.",
                          "guid": f"node-{r['network']}-{r['node']}"})
    for m in messages:
        net = "MeshCore" if m.get("network") == "meshcore" else "Meshtastic"
        items.append({"ts": m.get("received_at"), "title": f"{m.get('sender_name') or 'Someone'} on {m.get('channel') or net}",
                      "text": m.get("text") or "", "guid": f"msg-{m.get('id')}"})
    items.sort(key=lambda i: str(i["ts"] or ""), reverse=True)
    return items[:100]
