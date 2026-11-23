"""Second-by-second signal of one device, for the Live panel in Device
Details: every advertisement or frame heard from it, per radio path (this
unit's Bluetooth, Wi-Fi ears, the RTL-SDR, each remote ear listener).

Every device heard keeps its last minute or so (a short ring per path),
so the panel is full the moment it opens; a device not heard for a while
is dropped. All in memory, gone on restart.

Layout idea (NOW / FLOOR / PEAK tiles, a 60 s trace with a threshold line,
a list of radio paths with dBm, rate and a bar) from SquachWatch-CYD's
HUMAN SENSING screen (GPL-3.0); no code from it is used.

Smoothing (smooth()): median of the last few samples, then an exponential
filter over elapsed time, restarting gently after a gap. Method from
valleytechsolutions/Dragon-Detector's signal estimation (MIT, see its
docs/RADAR-AND-ACTIVITY.md); own code.
"""

from __future__ import annotations

import math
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
TREND_DB = 3.0           # on the smoothed signal
MEDIAN_OF = 5            # samples in the median
MEDIAN_SPACING = 0.1     # seconds: at most one sample per 100 ms enters it
SMOOTH_TAU = 1.8         # seconds, exponential filter time constant
GAP_RESTART = 1.5        # seconds of silence: the median starts over
RESTART_WEIGHT = 0.55    # the first sample after a gap moves at most this much
RESTART_STEP_DB = 8.0    # ... and at most this many dB
GAP_RESET = 15.0         # seconds of silence: start from scratch


def smooth(samples: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """(time, smoothed dBm) for time-ordered (time, raw dBm) samples from
    one radio path. Takes out single-packet spikes and fading without
    lagging far behind a real change."""
    out: list[tuple[float, float]] = []
    window: deque = deque(maxlen=MEDIAN_OF)
    value = None
    last_t = last_in = None
    for t, r in samples:
        gap = None if last_t is None else t - last_t
        if value is None or gap > GAP_RESET:
            window.clear()
            window.append(r)
            value, last_in = r, t
        else:
            restart = gap > GAP_RESTART
            if restart:
                window.clear()
            if restart or last_in is None or t - last_in >= MEDIAN_SPACING:
                window.append(r)
                last_in = t
            else:
                window[-1] = r     # same 100 ms slot: keep the newest
            target = statistics.median(window)
            weight = 1.0 - math.exp(-max(gap, 0.0) / SMOOTH_TAU)
            if restart:
                weight = min(weight, RESTART_WEIGHT)
                step = max(-RESTART_STEP_DB, min(RESTART_STEP_DB, (target - value) * weight))
                value += step
            else:
                value += (target - value) * weight
        last_t = t
        out.append((t, value))
    return out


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
        smoothed: dict[str, list[tuple[float, float]]] = {}
        for name, ring in paths.items():
            recent = [(t, r) for t, r in ring if now - t <= WINDOW_SECONDS]
            if not recent:
                continue
            merged.extend(recent)
            last_t, last_r = recent[-1]
            smoothed[name] = smooth(recent)
            rate_n = sum(1 for t, _ in recent if now - t <= RATE_SECONDS)
            out_paths.append({
                "path": name,
                "rssi": round(smoothed[name][-1][1]),
                "raw": round(last_r),
                "seconds_ago": round(now - last_t, 1),
                "rate": round(rate_n / RATE_SECONDS, 1),
                "low": round(min(r for _, r in recent)),
                "high": round(max(r for _, r in recent)),
            })
        out_paths.sort(key=lambda p: (p["seconds_ago"] > QUIET_SECONDS, -p["rssi"]))
        merged.sort()
        samples = [[round(t - now, 2), round(r)] for t, r in merged]
        # The smoothed line and NOW follow the main path: the strongest one
        # still heard (paths are different receivers, so not mixed).
        main = smoothed.get(out_paths[0]["path"], []) if out_paths else []
        smooth_line = [[round(t - now, 2), round(v, 1)] for t, v in main]
        stats: dict = {"now": None, "raw": None, "floor": None, "peak": None, "spread": None, "median": None,
                       "rate": 0.0, "state": "waiting"}
        if merged:
            values = [r for _, r in merged]
            last_t = merged[-1][0]
            stats.update(
                now=round(main[-1][1]) if main else round(merged[-1][1]),
                raw=round(merged[-1][1]),
                floor=round(min(values)),
                peak=round(max(values)),
                spread=round(max(values) - min(values)),
                median=round(statistics.median(values), 1),
                rate=round(sum(1 for t, _ in merged if now - t <= RATE_SECONDS) / RATE_SECONDS, 1),
                state=self._state(main or merged, now, last_t, raw=merged),
            )
        return {"watching": mac.upper() in self._watch, "window": WINDOW_SECONDS, "stats": stats,
                "samples": samples, "smooth": smooth_line, "paths": out_paths}

    @staticmethod
    def _state(merged: list[tuple[float, float]], now: float, last_t: float,
               raw: Optional[list[tuple[float, float]]] = None) -> str:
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
        # Moving: the raw signal swings (smoothing would hide it).
        recent = [r for t, r in (raw or merged) if now - t <= 10]
        if len(recent) >= 4 and statistics.pstdev(recent) >= MOVING_STD_DB:
            return "moving"
        return "steady"


LIVE = LiveSignal()
