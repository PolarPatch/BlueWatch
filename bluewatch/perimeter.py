"""Perimeter ("skallsikring") of one property, from where ears are placed.

Each ear gets a zone name ("Barn", "Garage", "Gate") and a ring: ``outer``
(the edge of the property) or ``inner`` (closer to the house). BlueWatch's own
radio counts as the inner zone "House".

Two kinds of events:
- **crossing**: a device heard first by an outer ear and then, within
  ``CROSS_MINUTES``, by an inner ear or the house: something coming in.
- **night visitor**: a device never seen before, heard by an outer ear in the
  quiet hours (23-06 by default).

All in memory; the per-ear history stays in the ear_heard table ("Heard by").
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

RINGS = ("outer", "inner")
MAIN = (0, "House", "inner")       # ear id 0 = BlueWatch's own radio


@dataclass
class Event:
    kind: str          # "crossing" or "night_visitor"
    mac: str
    title: str
    message: str


DEFAULT_QUIET = "23-06"
_QUIET_RE = re.compile(r"^\s*(\d{1,2})\s*-\s*(\d{1,2})\s*$")


def parse_quiet(quiet: Optional[str]) -> Optional[tuple[int, int]]:
    """(start, end) hours from "23-06", or None if it is not two hours 0-23
    that differ."""
    m = _QUIET_RE.match(quiet or "")
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2))
    return (a, b) if a < 24 and b < 24 and a != b else None


def in_quiet_hours(hour: int, quiet: str) -> bool:
    """quiet = "23-06": from 23:00 up to 06:00. Anything that does not parse
    counts as the default, so night alerts never stop silently."""
    a, b = parse_quiet(quiet) or parse_quiet(DEFAULT_QUIET)
    return (a <= hour < b) if a < b else (hour >= a or hour < b)


def learn_quiet(per_hour: list[float], min_hours: int = 4, max_hours: int = 9) -> str:
    """Quiet hours learned from this property's own traffic: the longest run
    of hours (around midnight allowed) where fewer devices than usual are
    heard -- under 60 % of the median hour. Falls back to 23-06 without
    enough data or a clear quiet stretch."""
    if len(per_hour) != 24 or max(per_hour) <= 0:
        return DEFAULT_QUIET
    limit = 0.6 * sorted(per_hour)[12]
    low = [v < limit for v in per_hour]
    if all(low) or not any(low):
        return DEFAULT_QUIET
    best_start, best_len = 0, 0
    for start in range(24):
        if low[start] and not low[(start - 1) % 24]:
            n = 0
            while n < 24 and low[(start + n) % 24]:
                n += 1
            if n > best_len:
                best_start, best_len = start, n
    if best_len < min_hours:
        return DEFAULT_QUIET
    if best_len > max_hours:   # keep the quietest stretch of max_hours inside it
        sums = [(sum(per_hour[(best_start + i + k) % 24] for k in range(max_hours)), i)
                for i in range(best_len - max_hours + 1)]
        best_start, best_len = (best_start + min(sums)[1]) % 24, max_hours
    return f"{best_start:02d}-{(best_start + best_len) % 24:02d}"


class PerimeterWatch:
    CROSS_MINUTES = 5
    REPEAT_MINUTES = 30

    def __init__(self) -> None:
        self.zones: dict[int, tuple[str, str]] = {}     # ear id -> (zone, ring)
        self.quiet = DEFAULT_QUIET
        self.main_zone = MAIN[1]
        self._outer: dict[str, tuple[float, str]] = {}  # mac -> (time, zone) last heard outside
        self._where: dict[str, tuple[float, str, str]] = {}   # mac -> (time, zone, ring) latest
        self._fired: dict[tuple[str, str], float] = {}

    def set_zones(self, ears: list[dict], main_zone: Optional[str] = None, quiet: Optional[str] = None) -> None:
        self.zones = {int(e["id"]): (e.get("zone") or e.get("name") or f"Ear {e['id']}", e["ring"])
                      for e in ears if e.get("ring") in RINGS}
        if main_zone:
            self.main_zone = main_zone
        if quiet:
            self.quiet = quiet

    @property
    def active(self) -> bool:
        return any(r == "outer" for _, r in self.zones.values())

    def _fire(self, key: tuple[str, str], now: float) -> bool:
        if now - self._fired.get(key, -1e9) < self.REPEAT_MINUTES * 60:
            return False
        self._fired[key] = now
        if len(self._fired) > 5000:
            self._fired.clear()
        return True

    def heard(self, mac: str, ear_id: int, now: Optional[float] = None, *, is_new: bool = False,
              known: bool = False, label: str = "", hour: Optional[int] = None) -> list[Event]:
        """One sighting by ear `ear_id` (0 = the house radio). `known` = the
        device is categorized or watched (expected here)."""
        now = time.time() if now is None else now
        if ear_id == 0:
            zone, ring = self.main_zone, "inner"
        elif ear_id in self.zones:
            zone, ring = self.zones[ear_id]
        else:
            return []
        self._where[mac] = (now, zone, ring)
        if len(self._where) > 20000:
            self._where.clear()
        out: list[Event] = []
        name = label or mac
        if ring == "outer":
            self._outer[mac] = (now, zone)
            hour = datetime.now().hour if hour is None else hour
            if is_new and not known and in_quiet_hours(hour, self.quiet) and self._fire((mac, "night"), now):
                out.append(Event("night_visitor", mac, f"⚠ Unknown device by the {zone}",
                                 f"{name} was heard for the first time, by the {zone} ear, at {hour:02d}:xx."))
        else:
            seen = self._outer.get(mac)
            if seen and now - seen[0] <= self.CROSS_MINUTES * 60 and not known and self._fire((mac, "cross"), now):
                minutes = max(1, round((now - seen[0]) / 60))
                out.append(Event("crossing", mac, f"⚠ Coming in: {seen[1]} → {zone}",
                                 f"{name} was heard by the {seen[1]} ear and then, {minutes} min later, by the {zone}."))
                self._outer.pop(mac, None)
        return out

    def where(self, mac: str, max_age: float = 300) -> Optional[dict]:
        w = self._where.get(mac)
        if not w or time.time() - w[0] > max_age:
            return None
        return {"zone": w[1], "ring": w[2], "seconds_ago": round(time.time() - w[0])}

    def snapshot(self, max_age: float = 300) -> dict:
        """Devices per zone in the last `max_age` seconds."""
        now, out = time.time(), {}
        for mac, (t, zone, ring) in self._where.items():
            if now - t <= max_age:
                z = out.setdefault(zone, {"zone": zone, "ring": ring, "devices": 0})
                z["devices"] += 1
        return out


WATCH = PerimeterWatch()
