"""Mesh radio settings and the one thing BlueWatch may transmit: a short
reply on a public Meshtastic or MeshCore channel, sent by the operator's
Heltec V3 (bluewatch-lora firmware) on that mesh's own frequency.

Nothing else is ever sent. SDRs stay receive-only (sdr.py). The firmware
also checks every transmit: only a mesh preset, at most 255 bytes, and the
EU 869.4-869.65 MHz duty cycle (10 % per hour) on top of the checks here.

Region and preset tables follow the Meshtastic firmware (RadioInterface.cpp,
src/mesh/MeshRadio.h) and MeshCore's suggested presets.
"""

from __future__ import annotations

import os
import secrets
import struct
import time
from dataclasses import dataclass
from typing import Optional

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# --- radio settings -----------------------------------------------------------

# region -> (start MHz, end MHz, duty cycle %, label)
MESHTASTIC_REGIONS = {
    "EU_868": (869.4, 869.65, 10, "Europe 868 MHz"),
    "EU_433": (433.0, 434.0, 10, "Europe 433 MHz"),
    "US": (902.0, 928.0, 100, "USA / Canada 915 MHz"),
    "ANZ": (915.0, 928.0, 100, "Australia / New Zealand"),
}
# preset -> (bandwidth kHz, spreading factor, coding rate 4/x)
MESHTASTIC_PRESETS = {
    "ShortTurbo": (500, 7, 5), "ShortFast": (250, 7, 5), "ShortSlow": (250, 8, 5),
    "MediumFast": (250, 9, 5), "MediumSlow": (250, 10, 5), "LongFast": (250, 11, 5),
    "LongModerate": (125, 11, 8), "LongSlow": (125, 12, 8),
}
MESHTASTIC_SYNC, MESHTASTIC_PREAMBLE = 0x2B, 16

# MeshCore suggested presets: region -> (MHz, bandwidth kHz, SF, CR, label)
MESHCORE_PRESETS = {
    "EU": (869.618, 62.5, 8, 8, "EU/UK Narrow"),
    "US": (910.525, 62.5, 7, 5, "USA/Canada"),
    "ANZ": (915.8, 250.0, 10, 5, "Australia/NZ"),
}
MESHCORE_SYNC, MESHCORE_PREAMBLE = 0x12, 8

REGIONS = {"EU": ("EU_868", "EU"), "US": ("US", "US"), "ANZ": ("ANZ", "ANZ"), "OTHER": (None, None)}


def djb2(text: str) -> int:
    h = 5381
    for ch in text.encode("utf-8"):
        h = ((h << 5) + h + ch) & 0xFFFFFFFF
    return h


def meshtastic_frequency(region: str, preset: str, channel_name: Optional[str] = None) -> float:
    """The primary channel's frequency: the region band split into slots of
    the preset's bandwidth, slot chosen by a hash of the channel name (the
    preset name when the channel has none), as the Meshtastic firmware does."""
    start, end, _, _ = MESHTASTIC_REGIONS[region]
    bw = MESHTASTIC_PRESETS[preset][0] / 1000.0
    slots = max(1, int(round((end - start) / bw, 6)))
    slot = djb2(channel_name or preset) % slots
    return round(start + bw / 2 + slot * bw, 4)


@dataclass
class RadioSetting:
    net: str
    freq: float
    bw: float
    sf: int
    cr: int
    sync: int
    preamble: int

    def command(self) -> str:
        """The bluewatch-lora "def" command that stores this as a preset."""
        return f"def {self.net} {self.freq:.4f} {self.bw:g} {self.sf} {self.cr} {self.sync:02X} {self.preamble}"


def radio_settings(cfg: dict) -> dict[str, RadioSetting]:
    """Meshtastic and MeshCore radio settings for the Mesh config."""
    region = cfg.get("region") or "EU"
    out: dict[str, RadioSetting] = {}
    mt_region, mc_region = REGIONS.get(region, (None, None))
    if region == "OTHER":
        for net in ("meshtastic", "meshcore"):
            c = cfg.get(f"custom_{net}") or {}
            try:
                out[net] = RadioSetting(net, float(c["freq"]), float(c["bw"]), int(c["sf"]), int(c["cr"]),
                                        MESHTASTIC_SYNC if net == "meshtastic" else MESHCORE_SYNC,
                                        MESHTASTIC_PREAMBLE if net == "meshtastic" else MESHCORE_PREAMBLE)
            except (KeyError, TypeError, ValueError):
                pass
        return out
    preset = cfg.get("meshtastic_preset") if cfg.get("meshtastic_preset") in MESHTASTIC_PRESETS else "LongFast"
    bw, sf, cr = MESHTASTIC_PRESETS[preset]
    out["meshtastic"] = RadioSetting("meshtastic", meshtastic_frequency(mt_region, preset), bw, sf, cr,
                                     MESHTASTIC_SYNC, MESHTASTIC_PREAMBLE)
    f, bw, sf, cr, _ = MESHCORE_PRESETS[mc_region]
    out["meshcore"] = RadioSetting("meshcore", f, bw, sf, cr, MESHCORE_SYNC, MESHCORE_PREAMBLE)
    return out


def airtime_ms(length: int, s: RadioSetting) -> float:
    """LoRa time on air (Semtech AN1200.13), explicit header, CRC on."""
    tsym = (2 ** s.sf) / (s.bw * 1000.0) * 1000.0
    de = 1 if tsym > 16 else 0
    payload_sym = 8 + max(0, -(-(8 * length - 4 * s.sf + 28 + 16) // (4 * (s.sf - 2 * de)))) * s.cr
    return (s.preamble + 4.25) * tsym + payload_sym * tsym


# --- packets ------------------------------------------------------------------

MESHTASTIC_DEFAULT_KEY = bytes.fromhex("d4f1bb3a20290759f0bcffabcf4e6901")
MESHCORE_PUBLIC_KEY = bytes.fromhex("8b3387e9c5cdea6ac9e5edbaa115cd72")
MAX_TEXT = {"meshtastic": 200, "meshcore": 120}


def _ctr(key: bytes, nonce: bytes, data: bytes) -> bytes:
    e = Cipher(algorithms.AES(key), modes.CTR(nonce)).encryptor()
    return e.update(data) + e.finalize()


def _pb_varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def _pb_field(num: int, value) -> bytes:
    if isinstance(value, int):
        return _pb_varint(num << 3) + _pb_varint(value)
    data = value.encode("utf-8") if isinstance(value, str) else bytes(value)
    return _pb_varint((num << 3) | 2) + _pb_varint(len(data)) + data


def _xor(b: bytes) -> int:
    h = 0
    for x in b:
        h ^= x
    return h


def meshtastic_packet(node_id: int, channel: str, port: int, payload: bytes,
                      key: bytes = MESHTASTIC_DEFAULT_KEY, packet_id: Optional[int] = None,
                      hop_limit: int = 3) -> bytes:
    """A broadcast Meshtastic packet on a public channel (default key)."""
    packet_id = packet_id if packet_id is not None else secrets.randbits(32)
    chash = _xor(channel.encode("utf-8")) ^ _xor(key)
    flags = (hop_limit & 0x07) | ((hop_limit & 0x07) << 5)
    header = struct.pack("<IIIBBBB", 0xFFFFFFFF, node_id, packet_id, flags, chash, 0, 0)
    data = _pb_field(1, port) + _pb_field(2, payload)
    nonce = struct.pack("<QI", packet_id, node_id) + b"\x00" * 4
    return header + _ctr(key, nonce, data)


def meshtastic_text(node_id: int, channel: str, text: str, **kw) -> bytes:
    return meshtastic_packet(node_id, channel, 1, text.encode("utf-8")[:MAX_TEXT["meshtastic"]], **kw)


def meshtastic_nodeinfo(node_id: int, channel: str, long_name: str, short_name: str, **kw) -> bytes:
    user = _pb_field(1, f"!{node_id:08x}") + _pb_field(2, long_name[:39]) + _pb_field(3, short_name[:4])
    return meshtastic_packet(node_id, channel, 4, user, **kw)


def meshcore_group_text(name: str, text: str, secret: bytes = MESHCORE_PUBLIC_KEY,
                        timestamp: Optional[int] = None) -> bytes:
    """A flood-routed MeshCore group text ("name: text") on Public or a
    #hashtag channel."""
    import hashlib
    import hmac
    ts = int(time.time()) if timestamp is None else timestamp
    plain = struct.pack("<I", ts) + b"\x00" + f"{name}: {text}".encode("utf-8")[:MAX_TEXT["meshcore"] + 40]
    plain += b"\x00" * (-len(plain) % 16)
    e = Cipher(algorithms.AES(secret[:16]), modes.ECB()).encryptor()
    ct = e.update(plain) + e.finalize()
    mac = hmac.new(secret.ljust(32, b"\x00"), ct, hashlib.sha256).digest()[:2]
    chash = hashlib.sha256(secret).digest()[0]
    header = (0x05 << 2) | 0x01        # GRP_TXT, flood route, version 0
    return bytes([header, 0x00, chash]) + mac + ct


# --- limits -------------------------------------------------------------------

class TxBudget:
    """BlueWatch's own limit, before the firmware's: a minimum gap between
    sends and at most `duty_pct` % airtime in any hour."""

    MIN_GAP_S = 5.0

    def __init__(self, duty_pct: float = 10.0) -> None:
        self.duty_pct = duty_pct
        self._sent: list[tuple[float, float]] = []

    def check(self, ms: float, now: Optional[float] = None) -> Optional[str]:
        now = time.time() if now is None else now
        self._sent = [(t, a) for t, a in self._sent if now - t < 3600]
        if self._sent and now - self._sent[-1][0] < self.MIN_GAP_S:
            return f"wait {self.MIN_GAP_S:.0f} s between messages"
        used = sum(a for _, a in self._sent)
        if used + ms > 3600_000 * self.duty_pct / 100:
            return "the hourly airtime limit is used up; try again later"
        return None

    def spend(self, ms: float, now: Optional[float] = None) -> None:
        self._sent.append((time.time() if now is None else now, ms))


def new_node_id() -> int:
    """A random Meshtastic-style node number (not 0, not broadcast)."""
    while True:
        n = int.from_bytes(os.urandom(4), "little")
        if 0 < n < 0xFFFFFFFF:
            return n
