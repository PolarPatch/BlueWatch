"""The RF day ring on the RF log page: everything rtl_433 hears, by hour,
sorted into cars (tyre sensors), remotes (switches, doorbells, alarm
buttons), weather (rfstations) and other.

rf_hits keeps one row per device per minute (weather: per 15 minutes) for
30 days. From that the page gets the last 24 h by hour and category, the
7 days before as thin rings, the passes of cars and the presses of
remotes, each at its own minute.

A car carries four tyre sensors with fixed IDs. Sensors of the same make
heard within PASS_GAP of each other are one pass. A pass that shares a
sensor with a pass on another day is a car that comes back (a "regular").
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Optional

from . import rfstations

KEEP_DAYS = 30
PASS_GAP = timedelta(seconds=120)
BACKFILL = "2"
CATEGORIES = ("car", "remote", "weather", "other")

_REMOTE_RE = re.compile(r"switch|remote|doorbell|door-?bell|button|security|smoke|alarm|pir|motion|door|window|"
                        r"contact|keyfob|key-?fob|garage|gate|chime|panic|sensor-?trigger|nexa|proove|klikaan|"
                        r"intertechno|kerui|chuango|honeywell-activlink|byron|friedland|"
                        # rolling-code remotes by rtl_433 model name: Somfy RTS (blinds),
                        # KeeLoq (Microchip HCS200/HCS300), Security+ garage openers
                        r"somfy|keeloq|hcs[23]00|secplus", re.I)
_REMOTE_FIELDS = ("button", "state", "command", "cmd", "event", "alarm", "tamper", "trigger", "closed", "motion")


def category(model: Optional[str], raw: dict) -> str:
    if rfstations.is_tyre(raw):
        return "car"
    if rfstations.is_station(model, rfstations.sensor_values(raw)):
        return "weather"
    if _REMOTE_RE.search(model or "") or (any(k in raw for k in _REMOTE_FIELDS)
                                                and not any(k in raw for k in ("temperature_C", "temperature_F", "humidity"))):
        return "remote"
    return "other"


def info(cat: str, raw: dict) -> Optional[str]:
    """A short word kept with a remote press: ON/OFF, the button or the event."""
    if cat != "remote":
        return None
    for k in ("state", "command", "cmd", "event", "button", "alarm"):
        v = raw.get(k)
        if v not in (None, ""):
            return f"{k}={v}"[:24] if k in ("button", "alarm") else str(v)[:24]
    return None


def minute(now: datetime, cat: str) -> datetime:
    t = now.replace(second=0, microsecond=0)
    if cat == "weather":
        t = t.replace(minute=t.minute - t.minute % 15)
    return t


def _ident(key: str) -> str:
    return key.split(":", 2)[2] if key.count(":") >= 2 else key


def _model(key: str) -> str:
    parts = key.split(":", 2)
    return parts[1] if len(parts) > 1 else key


def passes(car_rows: list[dict]) -> list[dict]:
    """Tyre-sensor hits (oldest first) -> car passes with their sensors."""
    out: list[dict] = []
    open_by_model: dict[str, dict] = {}
    for r in car_rows:
        model = _model(r["key"])
        p = open_by_model.get(model)
        if p is None or r["ts"] - p["end"] > PASS_GAP:
            p = open_by_model[model] = {"start": r["ts"], "end": r["ts"], "model": model, "sensors": set()}
            out.append(p)
        p["end"] = r["ts"]
        p["sensors"].add(_ident(r["key"]))
    return out


def link_cars(all_passes: list[dict]) -> None:
    """Give each pass a car id: passes sharing a sensor are the same car.
    Sets p["car"], p["days"] (days that car was heard) and p["regular"]."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for p in all_passes:
        ids = [f"{p['model']}:{s}" for s in sorted(p["sensors"])]
        for a in ids[1:]:
            parent[find(a)] = find(ids[0])
        find(ids[0])
    days: dict[str, set] = {}
    for p in all_passes:
        car = find(f"{p['model']}:{sorted(p['sensors'])[0]}")
        p["car"] = car
        days.setdefault(car, set()).add(p["start"].date())
    for p in all_passes:
        p["days"] = len(days[p["car"]])
        p["regular"] = p["days"] >= 2


def presses(remote_rows: list[dict]) -> list[dict]:
    """One press per remote id per minute: one button press often decodes as
    several models (Nexa, Proove, KlikAanKlikUit) with the same id."""
    out: dict = {}
    for r in remote_rows:
        k = (_ident(r["key"]), r["ts"])
        if k not in out:
            out[k] = {"ts": r["ts"], "key": r["key"], "model": _model(r["key"]), "info": r.get("info")}
    return sorted(out.values(), key=lambda p: p["ts"])


def day(rows: list[dict], now: Optional[datetime] = None) -> dict:
    """rf_hits rows (oldest first, up to 30 days) -> what the ring draws."""
    now = now or datetime.now()
    day_ago, week_ago = now - timedelta(hours=24), now - timedelta(days=8)
    hours = [{c: 0 for c in CATEGORIES} | {"devices": set()} for _ in range(24)]
    # The 7 days before the last 24 h (0 = the day before): car passes,
    # remote presses and other devices heard, per hour. Weather is left
    # out here: it is there every hour and would drown the rest.
    week = [[{"car": 0, "remote": 0, "other": 0} for _ in range(24)] for _ in range(7)]

    def back_of(ts: datetime) -> int:
        return int((now - ts).total_seconds() // 86400) - 1
    devices: dict[str, set] = {c: set() for c in CATEGORIES}
    other: dict[str, dict] = {}
    cars, remotes = [], []
    for r in rows:
        if r["cat"] == "car":
            cars.append(r)
        elif r["cat"] == "remote":
            remotes.append(r)
        if r["ts"] < week_ago:
            continue
        if r["ts"] >= day_ago:
            o = hours[r["ts"].hour]
            if r["cat"] != "car" and r["cat"] != "remote":
                o[r["cat"]] += 1
            o["devices"].add(r["key"])
            devices[r["cat"]].add(r["key"])
            if r["cat"] == "other":
                e = other.setdefault(r["key"], {"key": r["key"], "model": _model(r["key"]), "id": _ident(r["key"]), "minutes_24h": 0, "hours": set()})
                e["minutes_24h"] += 1
                e["last"] = r["ts"]
                e["hours"].add(r["ts"].hour)
        elif r["cat"] == "other" and 0 <= back_of(r["ts"]) < 7:
            week[back_of(r["ts"])][r["ts"].hour]["other"] += 1
    all_passes = passes(cars)
    link_cars(all_passes)
    recent_passes = [p for p in all_passes if p["end"] >= day_ago]
    for p in recent_passes:
        hours[p["start"].hour]["car"] += 1
    for p in all_passes:
        if p["end"] < day_ago and 0 <= back_of(p["start"]) < 7:
            week[back_of(p["start"])][p["start"].hour]["car"] += 1
    all_presses = presses(remotes)
    recent_presses = [p for p in all_presses if p["ts"] >= day_ago]
    for p in recent_presses:
        hours[p["ts"].hour]["remote"] += 1
    for p in all_presses:
        if p["ts"] < day_ago and 0 <= back_of(p["ts"]) < 7:
            week[back_of(p["ts"])][p["ts"].hour]["remote"] += 1
    regulars: dict[str, dict] = {}
    for p in all_passes:
        if not p["regular"]:
            continue
        c = regulars.setdefault(p["car"], {"car": p["car"], "model": p["model"], "days": p["days"], "passes": 0, "sensors": set(), "hours": [0] * 24})
        c["passes"] += 1
        c["last"] = p["start"]
        c["sensors"] |= p["sensors"]
        c["hours"][p["start"].hour] += 1
    for c in regulars.values():
        c["sensors"] = sorted(c["sensors"])
        c["usual_hour"] = max(range(24), key=lambda h: c["hours"][h]) if c["passes"] else None
        del c["hours"]
    remote_last: dict[str, dict] = {}
    for p in all_presses:
        rid = _ident(p["key"])
        e = remote_last.setdefault(rid, {"id": rid, "model": p["model"], "presses_24h": 0})
        e["last"], e["info"] = p["ts"], p["info"]
        if p["ts"] >= day_ago:
            e["presses_24h"] += 1
    return {
        "now": now,
        "hours": [{**{c: o[c] for c in CATEGORIES}, "devices": len(o["devices"])} for o in hours],
        "week": week,
        "totals": {"car": len(recent_passes), "remote": len(recent_presses),
                   "weather": len(devices["weather"]), "other": len(devices["other"])},
        "passes": [{"start": p["start"], "end": p["end"], "model": p["model"], "sensors": len(p["sensors"]),
                    "car": p["car"], "regular": p["regular"], "days": p["days"]} for p in recent_passes],
        "presses": [{"ts": p["ts"], "model": p["model"], "info": p["info"], "id": _ident(p["key"])} for p in recent_presses],
        "regulars": sorted(regulars.values(), key=lambda c: c["last"], reverse=True)[:20],
        "remotes": sorted(remote_last.values(), key=lambda e: e["last"], reverse=True)[:20],
        "other": [{**{k: v for k, v in e.items() if k != "hours"}, "hours": len(e["hours"])}
                  for e in sorted(other.values(), key=lambda e: e["last"], reverse=True)[:40]],
    }
