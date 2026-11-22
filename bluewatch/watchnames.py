"""Names the owner wants an alert for, on Bluetooth names and Wi-Fi network
names (Config > Drones and Names). Idea: SquachWatch-CYD's "MY ALERTS",
asked for there by someone whose local patrol cars run routers named "veh"
plus the unit number.

Plain text is a prefix; with * or ? it is a whole-name pattern. Case is
ignored. A line with fewer than two letters or digits is ignored, since it
would match nearly everything.
"""

from __future__ import annotations

import fnmatch
import re
from typing import Optional


def compile_names(text: Optional[str]) -> list[tuple[str, re.Pattern]]:
    out = []
    for line in (text or "").splitlines():
        line = line.strip()
        if sum(ch.isalnum() for ch in line) < 2:
            continue
        if "*" in line or "?" in line:
            rx = fnmatch.translate(line)
        else:
            rx = re.escape(line) + ".*"
        out.append((line, re.compile(rx, re.IGNORECASE | re.DOTALL)))
    return out


def match(name: Optional[str], names: list[tuple[str, re.Pattern]]) -> Optional[str]:
    """The watched line that `name` matches, or None."""
    if not name:
        return None
    for line, rx in names:
        if rx.fullmatch(name.strip()):
            return line
    return None
