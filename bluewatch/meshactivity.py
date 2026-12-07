"""The day ring on the Mesh page: messages on the public channels, the
companions, repeaters and other nodes heard, and all packets, by hour.

Sources: mesh_messages (the message log), mesh_hits (the minutes each node
was heard, from LoRa listeners and from the operator's own Meshtastic and
MeshCore nodes) and mesh_signal (packets and their signal per minute, also those that name
no node). The kind of a node comes from its role (meshnodes.kind).
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from . import meshnodes

KINDS = ("message", "companion", "repeater", "other")


def day(activity: dict, nodes: list[dict], now: Optional[datetime] = None) -> dict:
    now = now or datetime.now()
    day_ago = now - timedelta(hours=24)
    by_key = {(n["network"], n["node"]): n for n in nodes}
    kind_of = {k: meshnodes.kind(n.get("role")) for k, n in by_key.items()}

    hours = [{"message": 0, "companion": set(), "repeater": set(), "other": set(), "packets": 0,
              "meshtastic": 0, "meshcore": 0} for _ in range(24)]
    week = [[{"message": 0, "nodes": set()} for _ in range(24)] for _ in range(7)]

    def back_of(ts: datetime) -> int:
        return int((now - ts).total_seconds() // 86400) - 1

    heard: dict[tuple, dict] = {}
    for h in activity.get("hits", []):
        key, ts = (h["network"], h["node"]), h["ts"]
        if ts > now:
            continue
        if ts >= day_ago:
            hours[ts.hour][kind_of.get(key, "other")].add(key)
            e = heard.setdefault(key, {"minutes": 0, "hours": set()})
            e["minutes"] += 1
            e["hours"].add(ts.hour)
            e["last"] = ts
        elif 0 <= back_of(ts) < 7:
            week[back_of(ts)][ts.hour]["nodes"].add(key)
    signal = {net: _signal_new() for net in ("meshtastic", "meshcore")}
    for t in activity.get("traffic", []):
        if day_ago <= t["ts"] <= now:
            hours[t["ts"].hour]["packets"] += t["packets"]
        if t["network"] in signal:
            _signal_add(signal[t["network"]], t, now)
    msgs, senders, per_net = [], {}, {"meshtastic": 0, "meshcore": 0}
    for m in activity.get("messages", []):
        ts = m["ts"]
        if ts > now:
            continue
        if ts >= day_ago:
            o = hours[ts.hour]
            o["message"] += 1
            if m["network"] in o:
                o[m["network"]] += 1
            per_net[m["network"]] = per_net.get(m["network"], 0) + 1
            name = m.get("sender_name") or m.get("sender_id") or "?"
            s = senders.setdefault((m["network"], name), {"name": name, "network": m["network"], "messages": 0, "hops": []})
            s["messages"] += 1
            s["last"] = ts
            if m.get("hops") is not None:
                s["hops"].append(m["hops"])
            msgs.append({k: m.get(k) for k in ("ts", "network", "channel", "sender_name", "sender_id", "hops", "rssi", "snr")})
        elif 0 <= back_of(ts) < 7:
            week[back_of(ts)][ts.hour]["message"] += 1

    def node_out(key: tuple) -> dict:
        n, e = by_key.get(key, {}), heard.get(key, {})
        return {"network": key[0], "node": key[1], "name": n.get("name") or n.get("short_name"), "role": n.get("role") or "",
                "kind": kind_of.get(key, "other"), "last": e.get("last") or n.get("last_seen"), "minutes_24h": e.get("minutes", 0),
                "hours_24h": len(e.get("hours", ())), "hours": sorted(e.get("hours", ())), "hops": n.get("hops"), "min_hops": n.get("min_hops"),
                "rssi": n.get("rssi"), "snr": n.get("snr"), "first_seen": n.get("first_seen"),
                "new": bool(n.get("first_seen")) and str(n.get("first_seen")) >= day_ago.isoformat()}

    nodes_24h = sorted((node_out(k) for k in heard), key=lambda n: str(n["last"]), reverse=True)
    hop_list = [m["hops"] for m in msgs if m.get("hops") is not None]
    totals = {"message": len(msgs)}
    for k in ("companion", "repeater", "other"):
        totals[k] = sum(1 for n in nodes_24h if n["kind"] == k)
    busiest = max(range(24), key=lambda h: hours[h]["message"])
    return {
        "now": now,
        "hours": [{**{k: (len(v) if isinstance(v, set) else v) for k, v in o.items()}} for o in hours],
        "week": [[{"message": c["message"], "nodes": len(c["nodes"])} for c in row] for row in week],
        "totals": totals,
        "messages": msgs[-400:],
        "nodes": nodes_24h[:300],
        "known": {k: sum(1 for v in kind_of.values() if v == k) for k in ("companion", "repeater", "other")},
        "senders": sorted(({**s, "hops": round(sum(s["hops"]) / len(s["hops"]), 1) if s["hops"] else None}
                           for s in senders.values()), key=lambda s: s["messages"], reverse=True)[:15],
        "signal": {net: _signal_out(sig) for net, sig in signal.items()},
        "stats": {"per_network": per_net, "packets_24h": sum(o["packets"] for o in hours),
                  "busiest_hour": busiest if hours[busiest]["message"] else None,
                  "avg_hops": round(sum(hop_list) / len(hop_list), 1) if hop_list else None,
                  "max_hops": max(hop_list) if hop_list else None,
                  "new_nodes": sum(1 for n in nodes_24h if n["new"])},
    }


# Reception chart per network, like the signal charts in Device details:
# the last 24 h in 15-minute slots and the last 7 days by hour.
def _signal_new() -> dict:
    return {"day": [[0, 0.0, 0, None, None, 0.0, 0] for _ in range(96)],
            "week": [[0, 0.0, 0, 0.0, 0] for _ in range(168)], "rssi": []}


def _signal_add(sig: dict, t: dict, now: datetime) -> None:
    age = (now - t["ts"]).total_seconds()
    if not 0 <= age < 7 * 86400:
        return
    w = sig["week"][167 - int(age // 3600)]
    w[0] += t["packets"]
    w[1] += t.get("rssi_sum") or 0
    w[2] += t.get("rssi_n") or 0
    w[3] += t.get("snr_sum") or 0
    w[4] += t.get("snr_n") or 0
    if age >= 86400:
        return
    d = sig["day"][95 - int(age // 900)]
    d[0] += t["packets"]
    d[1] += t.get("rssi_sum") or 0
    d[2] += t.get("rssi_n") or 0
    for i, f in ((3, min), (4, max)):
        v = t.get("rssi_min" if i == 3 else "rssi_max")
        if v is not None:
            d[i] = v if d[i] is None else f(d[i], v)
    d[5] += t.get("snr_sum") or 0
    d[6] += t.get("snr_n") or 0
    if t.get("rssi_n"):
        sig["rssi"].append(t["rssi_sum"] / t["rssi_n"])


def _signal_out(sig: dict) -> dict:
    avg = lambda total, n: round(total / n, 1) if n else None   # noqa: E731
    day = [{"packets": d[0], "rssi": avg(d[1], d[2]), "lo": d[3], "hi": d[4], "snr": avg(d[5], d[6])} for d in sig["day"]]
    week = [{"packets": w[0], "rssi": avg(w[1], w[2]), "snr": avg(w[3], w[4])} for w in sig["week"]]
    vals = sorted(sig["rssi"])
    heard = [d for d in day if d["rssi"] is not None]
    snrs = [d["snr"] for d in day if d["snr"] is not None]
    lows = [d["lo"] for d in day if d["lo"] is not None]
    highs = [d["hi"] for d in day if d["hi"] is not None]
    return {"day": day, "week": week, "packets_24h": sum(d["packets"] for d in day),
            "now": heard[-1]["rssi"] if heard else None,
            "median": round(vals[len(vals) // 2], 1) if vals else None,
            "floor": min(lows) if lows else None, "peak": max(highs) if highs else None,
            "snr": round(sum(snrs) / len(snrs), 1) if snrs else None}
