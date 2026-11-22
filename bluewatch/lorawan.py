"""LoRaWAN operators, heard by the bluewatch-lora sniffer.

Every LoRaWAN data frame starts with the device's address (DevAddr) in the
clear, and the front of that address is the network operator's NwkID. The
LoRa Alliance's NetID allocation table (data/lorawan_netids.csv, release
R119) gives each operator's DevAddr block, so the operator can be named
without decrypting anything: "The Things Network", "Netmore", "Lyse".

One detection per operator, not per device: a street of utility meters
shares one operator. The payload is encrypted and never touched; join
requests and accepts carry no DevAddr and are skipped.

Idea: SquachWatch-CYD v1.50 (LORAWAN type). Data and frame layout: LoRa
Alliance NetID allocations R119 and the LoRaWAN 1.0.x specification.
"""

from __future__ import annotations

import csv
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

DATA_FILE = Path(__file__).parent / "data" / "lorawan_netids.csv"
TAG = "lorawan-operator"
KEY_PREFIX = "lorawan:"

# MHDR MType (top three bits): data frames only. 2 = unconfirmed up,
# 3 = unconfirmed down, 4 = confirmed up, 5 = confirmed down.
UPLINK_MTYPES = (2, 4)
DOWNLINK_MTYPES = (3, 5)
MIN_FRAME = 12   # MHDR 1 + DevAddr 4 + FCtrl 1 + FCnt 2 + MIC 4


@dataclass
class Operator:
    netid: str
    name: str
    prefix: int
    bits: int


def _load(path: Path = DATA_FILE) -> list[Operator]:
    out = []
    try:
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                out.append(Operator(row["netid"], row["operator"], int(row["devaddr_subnet"], 16), int(row["prefix_len"])))
    except (OSError, KeyError, ValueError):
        return []
    out.sort(key=lambda o: -o.bits)   # longest prefix first
    return out


OPERATORS = _load()


def devaddr_type(addr: int) -> int:
    """DevAddr type 0-7: the number of leading 1 bits (LoRaWAN Backend
    Interfaces 1.0, 13.1). 8 or more means not a valid address."""
    n = 0
    while n < 8 and addr & (0x80000000 >> n):
        n += 1
    return n


def operator_for(addr: int) -> Optional[Operator]:
    for op in OPERATORS:
        if addr >> (32 - op.bits) == op.prefix >> (32 - op.bits):
            return op
    return None


@dataclass
class Frame:
    devaddr: int
    uplink: bool
    fcnt: int


def parse(raw: bytes) -> Optional[Frame]:
    """A LoRaWAN data frame's DevAddr, or None for anything else."""
    if len(raw) < MIN_FRAME:
        return None
    mhdr = raw[0]
    mtype, major = mhdr >> 5, mhdr & 0x03
    if major != 0 or (mhdr >> 2) & 0x07:   # LoRaWAN R1, RFU bits zero
        return None
    if mtype not in UPLINK_MTYPES + DOWNLINK_MTYPES:
        return None
    fopts_len = raw[5] & 0x0F
    if len(raw) < MIN_FRAME + fopts_len:
        return None
    devaddr = int.from_bytes(raw[1:5], "little")
    if devaddr_type(devaddr) > 7:
        return None
    return Frame(devaddr=devaddr, uplink=mtype in UPLINK_MTYPES, fcnt=int.from_bytes(raw[6:8], "little"))


@dataclass
class Hit:
    key: str
    name: str
    netid: str
    rssi: Optional[int]
    state: dict = field(default_factory=dict)


class OperatorWatch:
    """Turns frames into at most one hit per operator per EMIT_SECONDS.
    NetID 0/1 (private / experimental) never counts; an operator whose only
    frames are downlinks must be heard twice within the hour, since the
    firmware has no payload CRC to vouch for a single downlink."""

    EMIT_SECONDS = 60
    WINDOW = 3600

    def __init__(self) -> None:
        self._last_emit: dict[str, float] = {}
        self._devices: dict[str, dict[int, float]] = {}
        self._downlinks: dict[str, list[float]] = {}

    def feed(self, raw: bytes, rssi=None, now: Optional[float] = None) -> Optional[Hit]:
        now = time.time() if now is None else now
        f = parse(raw)
        if f is None:
            return None
        op = operator_for(f.devaddr)
        if op is None:
            return None
        if not f.uplink:
            seen = [t for t in self._downlinks.get(op.netid, []) if now - t < self.WINDOW] + [now]
            self._downlinks[op.netid] = seen
            if len(seen) < 2 and op.netid not in self._devices:
                return None
        devs = self._devices.setdefault(op.netid, {})
        devs[f.devaddr] = now
        for a in [a for a, t in devs.items() if now - t > self.WINDOW]:
            del devs[a]
        if now - self._last_emit.get(op.netid, 0) < self.EMIT_SECONDS:
            return None
        self._last_emit[op.netid] = now
        kind = devaddr_type(f.devaddr)
        return Hit(
            key=KEY_PREFIX + op.netid.lower(), name=f"{op.name} (LoRaWAN)", netid=op.netid,
            rssi=int(round(rssi)) if isinstance(rssi, (int, float)) else None,
            state={"netid": op.netid, "operator": op.name, "devaddr_type": kind,
                   "devices_last_hour": len(devs),
                   "certainty": "certain" if kind <= 2 else "registered block (likely owner)"},
        )
