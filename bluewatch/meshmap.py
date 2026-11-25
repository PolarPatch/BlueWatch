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


def build(here: Optional[tuple[float, float, str]], rows: list[dict], links: list[dict],
          messages: list[dict], telemetry: list[dict], favorites: set[str],
          now: Optional[datetime] = None) -> dict:
    now = now or datetime.now()
    resolve = resolver(rows)
    solar = solar_nodes(telemetry)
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
                 cold=age is not None and age > COLD_HOURS * 3600, solar=key in solar)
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
        "hops": hops, "solar": solar, "cold_hours": COLD_HOURS,
        "stats": {"nodes": len(nodes), "placed": sum(1 for n in nodes if n.get("lat") is not None),
                  "cold": sum(1 for n in nodes if n["cold"]), "favorites": sum(1 for n in nodes if n["favorite"]),
                  "links": len(out_links), "mqtt_skipped": meshnodes.BOOK.mqtt_skipped,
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
