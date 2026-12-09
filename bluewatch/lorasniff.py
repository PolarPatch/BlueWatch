"""Decode raw LoRa packets from a receive-only sniffer (the bluewatch-lora
firmware) into public-channel text messages, for the Mesh page.

Only keys that are public by design are tried, plus the private channel
keys the operator types in on the Mesh page (channels they are a member
of). Direct messages and every other private channel stay ciphertext and
are dropped.

Meshtastic (firmware src/mesh/RadioInterface.h, CryptoEngine.cpp,
Channels.cpp; checked 2026-11-22):
- 16-byte header: to, from, id (uint32 LE each), flags (hop limit bits 0-2,
  hop start bits 5-7), channel hash, next hop, relay node.
- Payload: AES-CTR, nonce = packet id as uint64 LE + from as uint32 LE + 4
  zero bytes. Key: the published default key (psk index 1, "AQ=="), where
  psk index n changes the last byte by n-1.
- Channel hash = XOR of the channel name bytes XOR the XOR of the key bytes;
  an unnamed primary channel is named after its modem preset ("LongFast").
- Plaintext is a protobuf Data message: field 1 portnum, field 2 payload.
  Port 1 = text, port 4 = NodeInfo (User: id, long_name, short_name).

MeshCore (src/Packet.h, Packet.cpp, Mesh.cpp, Utils.cpp,
helpers/BaseChatMesh.cpp; checked 2026-11-22):
- Header byte: route type bits 0-1, payload type bits 2-5, version bits 6-7.
  Route types 0 and 3 carry 4 bytes of transport codes. Then path_len
  (hash size - 1 in bits 6-7, hop count in bits 0-5) and the path.
- Group text (payload type 5): channel hash (first byte of SHA-256 of the
  secret), 2-byte MAC (HMAC-SHA256 keyed with the secret zero-padded to 32
  bytes, over the ciphertext), AES-128-ECB ciphertext. Plaintext: uint32
  timestamp, 1 byte text type, then "name: message".
- Public channel secret: izOH6cXN6mrJ5e26oRXNcg==; a "#hashtag" channel's
  secret is the first 16 bytes of SHA-256 of its name.

Nodes (node_from_packet(), for the Mesh page's node list): every
Meshtastic header names its sender and hop count in the clear (flag 0x10:
came over the internet via MQTT, skipped); on a default channel NodeInfo
(port 4: names, role) and Position (port 3) are read too. A MeshCore
advert (payload type 4: 32-byte Ed25519 public key, uint32 timestamp,
64-byte signature over key + timestamp + app data; app data = flags (role
in bits 0-3, 0x10 location as int32 lat/lon * 1e6, 0x20/0x40 two
feature bytes each, 0x80 name) counts only with a valid signature. Wire
layout as read by valleytechsolutions/Quartermaster's meshpackets.py and
LORA-Tunnel (MIT); checked against Meshtastic mesh.proto and MeshCore's
payloads.md.
"""

from __future__ import annotations

import hashlib
import re
import hmac
import struct
from typing import Optional

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from .meshlog import (MESHCORE_PUBLIC_KEY, NETWORK_MESHCORE, NETWORK_MESHTASTIC, MeshMessage,
                      _clean, split_meshcore_text)

# --- Meshtastic --------------------------------------------------------------

MESHTASTIC_DEFAULT_KEY = bytes.fromhex("d4f1bb3a20290759f0bcffabcf4e6901")
MESHTASTIC_BROADCAST = 0xFFFFFFFF
PORT_TEXT = 1
PORT_POSITION = 3
PORT_NODEINFO = 4
FLAG_VIA_MQTT = 0x10
MESHTASTIC_ROLES = {0: "client", 1: "client (mute)", 2: "router", 3: "router + client", 4: "repeater",
                    5: "tracker", 6: "sensor", 7: "TAK", 8: "client (hidden)", 9: "lost and found",
                    10: "TAK tracker", 11: "router (late)", 12: "client (base)"}
# Modem preset display names; an unnamed primary channel uses these.
MESHTASTIC_PRESET_NAMES = ("LongFast", "LongSlow", "LongModerate", "LongTurbo", "MediumSlow", "MediumFast",
                           "ShortSlow", "ShortFast", "ShortTurbo", "VLongSlow")


def _xor(data: bytes) -> int:
    h = 0
    for b in data:
        h ^= b
    return h


def meshtastic_default_keys() -> list[tuple[int, bytes]]:
    """(psk index, key) for the ten well-known one-byte keys."""
    out = []
    for idx in range(1, 11):
        key = bytearray(MESHTASTIC_DEFAULT_KEY)
        key[-1] = (key[-1] + idx - 1) & 0xFF
        out.append((idx, bytes(key)))
    return out


def meshtastic_channel_hash(name: str, key: bytes) -> int:
    return _xor(name.encode("utf-8")) ^ _xor(key)


# Well-known event channels whose full keys are published (Kismet's
# kismet_meshtastic.conf lists the same two): HackerComms and DEF CON's.
MESHTASTIC_PUBLISHED_CHANNELS = (
    ("HackerComms", "6IzsaoVhx1ETWeWuu0dUWMLqItvYJLbRzwgTAKCfvtY="),
    ("DEFCONnect", "OEu8wB3AItGBvza4YSHh+5a3LlW/dCJ+nWr7SNZMsaE="),
)


def _known_meshtastic_channels(extra_names=()) -> dict[int, list[tuple[str, bytes]]]:
    import base64
    table: dict[int, list[tuple[str, bytes]]] = {}
    for name in list(MESHTASTIC_PRESET_NAMES) + [n for n in extra_names if n]:
        for _, key in meshtastic_default_keys():
            table.setdefault(meshtastic_channel_hash(name, key), []).append((name, key))
    for name, b64 in MESHTASTIC_PUBLISHED_CHANNELS:
        key = base64.b64decode(b64)
        table.setdefault(meshtastic_channel_hash(name, key), []).append((name, key))
    return table


def _varint(buf: bytes, pos: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        if pos >= len(buf) or shift > 63:
            raise ValueError("bad varint")
        b = buf[pos]
        pos += 1
        value |= (b & 0x7F) << shift
        if not b & 0x80:
            return value, pos
        shift += 7


def parse_protobuf(buf: bytes) -> dict[int, list]:
    """Minimal protobuf reader: field number -> list of values (ints for
    varints/fixed, bytes for length-delimited). Raises ValueError on junk."""
    fields: dict[int, list] = {}
    pos = 0
    while pos < len(buf):
        key, pos = _varint(buf, pos)
        num, wire = key >> 3, key & 7
        if num == 0:
            raise ValueError("field 0")
        if wire == 0:
            val, pos = _varint(buf, pos)
        elif wire == 1:
            if pos + 8 > len(buf):
                raise ValueError("short fixed64")
            val = struct.unpack_from("<Q", buf, pos)[0]
            pos += 8
        elif wire == 2:
            n, pos = _varint(buf, pos)
            if pos + n > len(buf):
                raise ValueError("short bytes")
            val = buf[pos:pos + n]
            pos += n
        elif wire == 5:
            if pos + 4 > len(buf):
                raise ValueError("short fixed32")
            val = struct.unpack_from("<I", buf, pos)[0]
            pos += 4
        else:
            raise ValueError("wire type")
        fields.setdefault(num, []).append(val)
    return fields


def _aes_ctr(key: bytes, nonce: bytes, data: bytes) -> bytes:
    d = Cipher(algorithms.AES(key), modes.CTR(nonce)).decryptor()
    return d.update(data) + d.finalize()


def meshtastic_nonce(packet_id: int, sender: int) -> bytes:
    return struct.pack("<QI", packet_id, sender) + b"\x00" * 4


def parse_channel_key(text: str, sizes=(16,)) -> bytes:
    """A channel key typed in by the operator: base64 (as the apps show it)
    or hex. Raises ValueError unless it decodes to one of `sizes` bytes."""
    import base64
    import binascii
    t = (text or "").strip()
    key = None
    if re.fullmatch(r"[0-9a-fA-F]+", t) and len(t) // 2 in sizes and len(t) % 2 == 0:
        key = bytes.fromhex(t)
    else:
        try:
            key = base64.b64decode(t + "=" * (-len(t) % 4), validate=True)
        except (binascii.Error, ValueError):
            key = None
    if key is None or len(key) not in sizes:
        raise ValueError(f"key must be {' or '.join(str(n) for n in sizes)} bytes, base64 or hex")
    return key


def private_channels(entries, network: str) -> list[tuple[str, bytes]]:
    """(name, key) for the saved private channels of one network; entries
    with a bad key are skipped."""
    sizes = (16, 32) if network == NETWORK_MESHTASTIC else (16,)
    out = []
    for e in entries or ():
        if not isinstance(e, dict) or e.get("network") != network:
            continue
        try:
            out.append((str(e.get("name") or "").strip(), parse_channel_key(str(e.get("key") or ""), sizes)))
        except ValueError:
            continue
    return [(n, k) for n, k in out if n]


class MeshtasticDecoder:
    """Keeps the sender names learned from public NodeInfo packets."""

    def __init__(self, extra_channel_names=(), private=()):
        self.channels = _known_meshtastic_channels(extra_channel_names)
        for name, key in private:
            self.channels.setdefault(meshtastic_channel_hash(name, key), []).append((name, key))
        self.names: dict[int, str] = {}
        self._seen: dict[tuple[int, int], None] = {}

    def decode(self, raw: bytes, rssi=None, snr=None) -> Optional[MeshMessage]:
        if len(raw) <= 16:
            return None
        to, sender, packet_id, flags, chash = struct.unpack_from("<IIIBB", raw, 0)
        candidates = self.channels.get(chash)
        if not candidates:
            return None  # not a known public channel: never decrypted
        for name, key in candidates:
            plain = _aes_ctr(key, meshtastic_nonce(packet_id, sender), raw[16:])
            try:
                data = parse_protobuf(plain)
                port = data.get(1, [None])[0]
                payload = data.get(2, [b""])[0]
            except ValueError:
                continue
            if not isinstance(port, int) or not isinstance(payload, (bytes, bytearray)):
                continue
            if port == PORT_NODEINFO:
                try:
                    user = parse_protobuf(bytes(payload))
                    long_name = _clean(bytes(user.get(2, [b""])[0]).decode("utf-8", "replace"))
                    short_name = _clean(bytes(user.get(3, [b""])[0]).decode("utf-8", "replace"))
                except (ValueError, TypeError):
                    return None
                if long_name or short_name:
                    self.names[sender] = long_name or short_name
                    if len(self.names) > 5000:
                        self.names.pop(next(iter(self.names)))
                return None
            if port != PORT_TEXT:
                return None
            if to != MESHTASTIC_BROADCAST:
                return None  # a text to one node: not a channel message
            text = _clean(bytes(payload).decode("utf-8", "replace"))
            if not text:
                return None
            if data.get(8, [0])[0]:   # Data.emoji: a reaction (tapback) to another message
                text = f"{text} (reaction)"
            # The same message comes back from every repeater; keep the first.
            if (sender, packet_id) in self._seen:
                return None
            self._seen[(sender, packet_id)] = None
            if len(self._seen) > 2000:
                self._seen.pop(next(iter(self._seen)))
            hop_limit, hop_start = flags & 0x07, (flags & 0xE0) >> 5
            return MeshMessage(
                network=NETWORK_MESHTASTIC, channel=name, channel_idx=chash, text=text,
                sender_id=f"!{sender:08x}", sender_name=self.names.get(sender),
                rssi=rssi, snr=snr, hops=hop_start - hop_limit if hop_start >= hop_limit else None,
            )
        return None


    def node(self, raw: bytes) -> Optional[dict]:
        """What this packet tells about its sender, or None (see the module
        docstring). Never raises on junk."""
        if len(raw) <= 16:
            return None
        to, sender, packet_id, flags, chash = struct.unpack_from("<IIIBB", raw, 0)
        if sender in (0, MESHTASTIC_BROADCAST) or flags & FLAG_VIA_MQTT:
            return None
        hop_limit, hop_start = flags & 0x07, flags >> 5
        out: dict = {"network": NETWORK_MESHTASTIC, "node": f"!{sender:08x}", "packet": (sender, packet_id),
                     "hops": hop_start - hop_limit if hop_start and hop_start >= hop_limit else None}
        for _, key in self.channels.get(chash, []):
            try:
                data = parse_protobuf(_aes_ctr(key, meshtastic_nonce(packet_id, sender), raw[16:]))
                port = data.get(1, [None])[0]
                body = data.get(2, [b""])[0]
                if not isinstance(port, int) or not 1 <= port <= 511 or not isinstance(body, (bytes, bytearray)):
                    continue
                if port == PORT_NODEINFO:
                    user = parse_protobuf(bytes(body))
                    uid = user.get(1, [None])[0]
                    if uid not in (None, f"!{sender:08x}".encode()):
                        break
                    name = _clean(bytes(user.get(2, [b""])[0]).decode("utf-8", "replace"))[:40]
                    short = _clean(bytes(user.get(3, [b""])[0]).decode("utf-8", "replace"))[:8]
                    role = user.get(7, [0])[0]
                    out.update({k: v for k, v in (("name", name), ("short_name", short)) if v})
                    out["role"] = MESHTASTIC_ROLES.get(role if isinstance(role, int) else 0, "client")
                elif port == PORT_POSITION:
                    pos = parse_protobuf(bytes(body))
                    lat, lon = pos.get(1, [None])[0], pos.get(2, [None])[0]
                    if isinstance(lat, int) and isinstance(lon, int):
                        place = _place(struct.unpack("<i", struct.pack("<I", lat))[0] / 1e7,
                                       struct.unpack("<i", struct.pack("<I", lon))[0] / 1e7)
                        if place:
                            out["lat"], out["lon"] = place
                break
            except (ValueError, TypeError, struct.error):
                continue
        return out


def _place(lat: float, lon: float) -> Optional[tuple[float, float]]:
    """A real position, or None (out of range, or the 0,0 of "no fix")."""
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (abs(lat) < 1e-6 and abs(lon) < 1e-6):
        return None
    return round(lat, 6), round(lon, 6)


# --- MeshCore ----------------------------------------------------------------

MESHCORE_PAYLOAD_GRP_TXT = 0x05
MESHCORE_PAYLOAD_ADVERT = 0x04
MESHCORE_ROLES = {1: "companion", 2: "repeater", 3: "room server", 4: "sensor"}


def meshcore_advert(raw: bytes) -> Optional[dict]:
    """A MeshCore advert with a valid signature, as a node dict; None for
    anything else (other packets name a node only by a byte of its key)."""
    if len(raw) < 3 or raw[0] >> 6:
        return None
    route, ptype = raw[0] & 0x03, (raw[0] >> 2) & 0x0F
    if ptype != MESHCORE_PAYLOAD_ADVERT:
        return None
    pos = 5 if route in (0, 3) else 1
    if pos >= len(raw):
        return None
    hops, size = raw[pos] & 0x3F, (raw[pos] >> 6) + 1
    if size > 3 or pos + 1 + hops * size >= len(raw):
        return None
    payload = raw[pos + 1 + hops * size:]
    if not 100 <= len(payload) <= 132:
        return None
    key, stamp, signature, app = payload[:32], payload[32:36], payload[36:100], payload[100:]
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(signature, key + stamp + app)
    except (ValueError, InvalidSignature):
        return None
    out: dict = {"network": NETWORK_MESHCORE, "node": key[:8].hex(), "public_key": key.hex(),
                 "packet": bytes(signature[:8]), "hops": hops if route in (0, 1) else None}
    if app:
        flags, cur = app[0], 1
        out["role"] = MESHCORE_ROLES.get(flags & 0x0F, "")
        if flags & 0x10 and cur + 8 <= len(app):
            lat, lon = struct.unpack_from("<ii", app, cur)
            place = _place(lat / 1e6, lon / 1e6)
            if place:
                out["lat"], out["lon"] = place
        cur += (8 if flags & 0x10 else 0) + (2 if flags & 0x20 else 0) + (2 if flags & 0x40 else 0)
        if flags & 0x80 and cur < len(app):
            name = _clean(app[cur:].split(b"\x00", 1)[0].decode("utf-8", "replace"))[:32]
            if name:
                out["name"] = name
    return out


def meshcore_flood_path(raw: bytes) -> Optional[list[str]]:
    """The path of a flood packet: the key bytes (hex) of each repeater that
    passed it on, oldest first; [] when heard straight from the sender.
    None for a direct-routed packet (its path is a plan, not a trail) or
    anything malformed."""
    if len(raw) < 3 or raw[0] >> 6:
        return None
    route = raw[0] & 0x03
    if route not in (0, 1):
        return None
    pos = 5 if route == 0 else 1
    if pos >= len(raw):
        return None
    hops, size = raw[pos] & 0x3F, (raw[pos] >> 6) + 1
    if size > 3 or pos + 1 + hops * size > len(raw):
        return None
    start = pos + 1
    return [raw[start + i * size:start + (i + 1) * size].hex() for i in range(hops)]


def meshcore_hashtag_secret(name: str) -> bytes:
    return hashlib.sha256(name.encode("utf-8")).digest()[:16]


class MeshCoreDecoder:
    def __init__(self, hashtags=(), private=()):
        self.channels: dict[int, list[tuple[str, bytes]]] = {}
        self._add("Public", MESHCORE_PUBLIC_KEY)
        for tag in hashtags:
            tag = tag.strip()
            if tag:
                tag = tag if tag.startswith("#") else "#" + tag
                self._add(tag, meshcore_hashtag_secret(tag))
        for name, secret in private:   # the operator's own private channels
            self._add(name, secret)
        self._seen: dict[bytes, None] = {}

    def _add(self, name: str, secret: bytes) -> None:
        self.channels.setdefault(hashlib.sha256(secret).digest()[0], []).append((name, secret))

    def open_group(self, raw: bytes) -> Optional[tuple[str, int, bytes, bytes]]:
        """A channel message on a known channel: (channel name, channel
        hash, ciphertext, plain text). No dedup, no checks on the text."""
        return meshcore_group_plain(self.channels, raw)

    def decode(self, raw: bytes, rssi=None, snr=None) -> Optional[MeshMessage]:
        opened = self.open_group(raw)
        if opened is None:
            return None
        name, chash, ct, plain = opened
        if len(plain) < 5 or (plain[4] >> 2) != 0:
            return None
        if ct in self._seen:  # repeated by another node
            return None
        self._seen[ct] = None
        if len(self._seen) > 2000:
            self._seen.pop(next(iter(self._seen)))
        text = plain[5:].split(b"\x00", 1)[0].decode("utf-8", "replace")
        sender, body = split_meshcore_text(text)
        body = _clean(body)
        if not body:
            return None
        route, hops = raw[0] & 0x03, raw[5 if (raw[0] & 0x03) in (0, 3) else 1] & 0x3F
        return MeshMessage(network=NETWORK_MESHCORE, channel=name, channel_idx=chash, text=body,
                           sender_name=_clean(sender) or None, rssi=rssi, snr=snr,
                           hops=hops if route in (0, 1) else None)


def meshcore_group_sender(channels: dict, raw: bytes) -> Optional[tuple[str, Optional[str]]]:
    """(channel, sender name) of a MeshCore channel message on a known
    channel, for the routing views; None when it cannot be read."""
    opened = meshcore_group_plain(channels, raw)
    if opened is None or len(opened[3]) < 5 or (opened[3][4] >> 2) != 0:
        return None
    text = opened[3][5:].split(b"\x00", 1)[0].decode("utf-8", "replace")
    sender, _body = split_meshcore_text(text)
    return opened[0], (_clean(sender) or None)


def meshcore_group_plain(channels: dict, raw: bytes) -> Optional[tuple[str, int, bytes, bytes]]:
    if len(raw) < 3:
        return None
    header = raw[0]
    route, ptype, ver = header & 0x03, (header >> 2) & 0x0F, header >> 6
    if ver != 0 or ptype != MESHCORE_PAYLOAD_GRP_TXT:
        return None
    pos = 1
    if route in (0, 3):
        pos += 4
    if pos >= len(raw):
        return None
    path_len = raw[pos]
    pos += 1
    hash_size, hops = (path_len >> 6) + 1, path_len & 0x3F
    if hash_size == 4:
        return None
    pos += hash_size * hops
    payload = raw[pos:]
    if len(payload) < 1 + 2 + 16 or (len(payload) - 3) % 16:
        return None
    chash, mac, ct = payload[0], payload[1:3], payload[3:]
    for name, secret in channels.get(chash, []):
        want = hmac.new(secret.ljust(32, b"\x00"), ct, hashlib.sha256).digest()[:2]
        if not hmac.compare_digest(want, mac):
            continue
        d = Cipher(algorithms.AES(secret[:16]), modes.ECB()).decryptor()
        return name, chash, ct, d.update(ct) + d.finalize()
    return None


# --- LoRa APRS -----------------------------------------------------------------

NETWORK_APRS = "aprs"


def decode_lora_aprs(raw: bytes, rssi=None, snr=None) -> Optional[MeshMessage]:
    """A LoRa APRS frame: the "<\\xff\\x01" prefix and then a plain TNC2 line,
    "CALL-SSID>DEST,PATH:payload". Amateur radio is sent in the clear."""
    if not raw.startswith(b"<\xff\x01") or len(raw) < 10:
        return None
    line = raw[3:].decode("latin-1", "replace").strip()
    head, sep, payload = line.partition(":")
    if not sep or ">" not in head:
        return None
    call = head.split(">", 1)[0].strip()
    if not call or len(call) > 12 or not all(c.isalnum() or c == "-" for c in call):
        return None
    path = head.split(">", 1)[1]
    text = _clean(payload)
    if not text:
        return None
    return MeshMessage(network=NETWORK_APRS, channel=path.split(",")[0][:20] or "APRS", channel_idx=0,
                       text=text, sender_id=call, sender_name=call, rssi=rssi, snr=snr)
