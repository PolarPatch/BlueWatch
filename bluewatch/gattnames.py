"""Names for GATT services and characteristics, for the Scan Unit's
service list. 16-bit UUIDs (Bluetooth SIG assigned numbers and member
UUIDs) and vendor 128-bit UUIDs from NordicSemiconductor/bluetooth-numbers-
database (MIT), see data/gatt_names.csv and CREDITS.md."""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path
from typing import Optional

_PATH = Path(__file__).parent / "data" / "gatt_names.csv"
_SIG_BASE = "-0000-1000-8000-00805f9b34fb"


@lru_cache(maxsize=1)
def _table() -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        with open(_PATH, newline="", encoding="utf-8") as fh:
            for row in csv.reader(line for line in fh if not line.startswith("#")):
                if len(row) == 2 and row[0] != "uuid":
                    out[row[0].lower()] = row[1]
    except OSError:
        pass
    return out


def name(uuid: Optional[str]) -> Optional[str]:
    """ "2a19", "0x2A19" or "00002a19-0000-1000-8000-00805f9b34fb" -> "Battery Level"."""
    if not uuid:
        return None
    u = str(uuid).lower().strip()
    if u.startswith("0x"):
        u = u[2:]
    if len(u) == 36 and u.endswith(_SIG_BASE) and u.startswith("0000"):
        u = u[4:8]
    return _table().get(u.zfill(4) if len(u) < 4 else u)
