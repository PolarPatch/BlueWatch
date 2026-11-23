"""Second-by-second signal of one device, for the Live panel in Device
Details: every advertisement or frame heard from it, per radio path (this
unit's Bluetooth, Wi-Fi ears, the RTL-SDR, each remote ear listener).

Every device heard keeps its last minute or so (a short ring per path),
so the panel is full the moment it opens; a device not heard for a while
is dropped. All in memory, gone on restart.

Layout idea (NOW / FLOOR / PEAK tiles, a 60 s trace with a threshold line,
a list of radio paths with dBm, rate and a bar) from SquachWatch-CYD's
HUMAN SENSING screen (GPL-3.0); no code from it is used.
"""

from __future__ import annotations

import statistics
import time
from collections import deque
from typing import Optional

WATCH_SECONDS = 90.0     # a watch lapses this long after the panel's last poll
WINDOW_SECONDS = 60.0
RATE_SECONDS = 10.0
QUIET_SECONDS = 15.0
MAX_SAMPLES = 400        # per path
KEEP_SECONDS = WINDOW_SECONDS + 15  # a device unheard this long is dropped
PRUNE_EVERY = 5000       # notes between prunes
MOVING_STD_DB = 5.0
TREND_DB = 4.0


class LiveSignal:
    skip = None   # predicate for addresses never kept (db.py sets EXCLUDE.matches)

    def __init__(self) -> None:
        self._watch: dict[str, float] = {}                       # MAC -> watch expiry
        self._paths: dict[str, dict[str, deque]] = {}            # MAC -> path -> (t, rssi)
        self._notes = 0

    def watch(self, mac: str, now: Optional[float] = None) -> None:
        now = time.monotonic() if now is None else now
        mac = mac.upper()
        self._watch[mac] = now + WATCH_SECONDS
        for m in [m for m, until in self._watch.items() if until < now]:
            del self._watch[m]

    def note(self, mac: str, rssi, path: str, at: Optional[float] = None) -> None:
        """Called for every advertisement/frame heard."""
        if rssi is None or (self.skip is not None and self.skip(mac)):
            return
        at = time.monotonic() if at is None else at
        paths = self._paths.setdefault(mac.upper(), {})
        ring = paths.get(path)
        if ring is None:
            ring = paths[path] = deque(maxlen=MAX_SAMPLES)
        ring.append((at, float(rssi)))
        self._notes += 1
        if self._notes >= PRUNE_EVERY:
            self._notes = 0
            self.prune(at)

    def prune(self, now: float) -> None:
        for mac in [m for m, paths in self._paths.items()
                    if m not in self._watch and all(not r or now - r[-1][0] > KEEP_SECONDS for r in paths.values())]:
            del self._paths[mac]

    def snapshot(self, mac: str, now: Optional[float] = None) -> dict:
        now = time.monotonic() if now is None else now
        paths = self._paths.get(mac.upper(), {})
        out_paths = []
        merged: list[tuple[float, float]] = []
        for name, ring in paths.items():
            recent = [(t, r) for t, r in ring if now - t <= WINDOW_SECONDS]
            if not recent:
                continue
            merged.extend(recent)
            last_t, last_r = recent[-1]
            rate_n = sum(1 for t, _ in recent if now - t <= RATE_SECONDS)
            out_paths.append({
                "path": name,
                "rssi": round(last_r),
                "seconds_ago": round(now - last_t, 1),
                "rate": round(rate_n / RATE_SECONDS, 1),
                "low": round(min(r for _, r in recent)),
                "high": round(max(r for _, r in recent)),
            })
        out_paths.sort(key=lambda p: (p["seconds_ago"] > QUIET_SECONDS, -p["rssi"]))
        merged.sort()
        samples = [[round(t - now, 2), round(r)] for t, r in merged]
        stats: dict = {"now": None, "floor": None, "peak": None, "spread": None, "median": None,
                       "rate": 0.0, "state": "waiting"}
        if merged:
            values = [r for _, r in merged]
            last_t = merged[-1][0]
            stats.update(
                now=round(merged[-1][1]),
                floor=round(min(values)),
                peak=round(max(values)),
                spread=round(max(values) - min(values)),
                median=round(statistics.median(values), 1),
                rate=round(sum(1 for t, _ in merged if now - t <= RATE_SECONDS) / RATE_SECONDS, 1),
                state=self._state(merged, now, last_t),
            )
        return {"watching": mac.upper() in self._watch, "window": WINDOW_SECONDS, "stats": stats,
                "samples": samples, "paths": out_paths}

    @staticmethod
    def _state(merged: list[tuple[float, float]], now: float, last_t: float) -> str:
        """What the signal is doing: quiet, closer, further, moving or steady.
        Not a measure of motion, only of how this one device's signal
        changes as heard here."""
        if now - last_t > QUIET_SECONDS:
            return "quiet"
        recent = [r for t, r in merged if now - t <= 10]
        before = [r for t, r in merged if 10 < now - t <= 30]
        if len(recent) >= 3 and len(before) >= 3:
            trend = statistics.fmean(recent) - statistics.fmean(before)
            if trend >= TREND_DB:
                return "closer"
            if trend <= -TREND_DB:
                return "further"
        if len(recent) >= 4 and statistics.pstdev(recent) >= MOVING_STD_DB:
            return "moving"
        return "steady"


LIVE = LiveSignal()
