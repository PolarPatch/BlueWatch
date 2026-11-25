"""The node radar on the Mesh page: nodes that give out a position, by
distance and bearing from here. Idea from wadamesh's Nearby app and the
radar on the LilyGo T-Pager (ALLFATHER-BV/wadamesh, GPL-3.0); own code.

"Here" is a position set on the Mesh page, else the operator's own node's
position. Positions are what the nodes say about themselves.
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Optional

from . import meshnodes

CARDINALS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


def parse_position(text: Optional[str]) -> Optional[tuple[float, float]]:
    """ "69.6492, 18.9553" (also with ; or space) -> (lat, lon), or None."""
    if not text:
        return None
    parts = [p for p in text.replace(";", ",").replace(" ", ",").split(",") if p.strip()]
    if len(parts) != 2:
        return None
    try:
        lat, lon = float(parts[0]), float(parts[1])
    except ValueError:
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (abs(lat) < 1e-6 and abs(lon) < 1e-6):
        return None
    return round(lat, 6), round(lon, 6)


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000 * math.asin(min(1.0, math.sqrt(a)))


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def cardinal(deg: float) -> str:
    return CARDINALS[int((deg + 22.5) // 45) % 8]


def radar(here: Optional[tuple[float, float, str]], rows: list[dict], now: Optional[datetime] = None) -> dict:
    now = now or datetime.now()
    placed, others = [], []
    for n in rows:
        e = {k: n.get(k) for k in ("network", "node", "name", "short_name", "role", "lat", "lon", "rssi", "snr",
                                   "hops", "min_hops", "last_seen", "first_seen", "packets", "best_rssi", "public_key")}
        e["kind"] = meshnodes.kind(n.get("role"))
        try:
            e["age_s"] = max(0, int((now - datetime.fromisoformat(str(n["last_seen"]))).total_seconds()))
        except (KeyError, TypeError, ValueError):
            e["age_s"] = None
        if n.get("lat") is None or n.get("lon") is None:
            others.append(e)      # in the list, not on the radar
            continue
        if here:
            d = distance_m(here[0], here[1], n["lat"], n["lon"])
            if d < 1:          # our own node, or one standing on it
                continue
            e["distance_m"] = round(d)
            e["bearing"] = round(bearing_deg(here[0], here[1], n["lat"], n["lon"]), 1)
            e["cardinal"] = cardinal(e["bearing"])
        placed.append(e)
    placed.sort(key=lambda e: (e.get("distance_m") is None, e.get("distance_m") or 0))
    others.sort(key=lambda e: e.get("age_s") if e.get("age_s") is not None else 10 ** 9)
    return {"here": {"lat": here[0], "lon": here[1], "source": here[2]} if here else None,
            "nodes": (placed + others)[:500], "unplaced": len(others)}
