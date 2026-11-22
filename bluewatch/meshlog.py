"""Mesh log: text messages on the public Meshtastic and MeshCore channels,
read from the operator's own node over USB serial or TCP.

BlueWatch only reads. It never sends a message, never changes the node's
settings and never joins a channel. The node itself keeps doing what its
own firmware is set to do (a Meshtastic node still sends its NodeInfo and a
MeshCore companion its adverts), so it is not a silent receiver; that is a
property of the radio, not of BlueWatch.

Only *public* channels are logged, and only messages sent to the whole
channel (never direct messages):
- Meshtastic: a channel whose key is empty or one of the well-known one-byte
  default keys (psk 0x01 = the published "AQ==" default; firmware
  src/mesh/Channels.cpp expands 1..10 to the default key with a changed last
  byte, all public).
- MeshCore: the pre-configured "Public" channel (key izOH6cXN6mrJ5e26oRXNcg==,
  MeshCore examples/companion_radio/MyMesh.cpp PUBLIC_GROUP_PSK) and
  "#hashtag" channels, whose key is the first 16 bytes of SHA-256 of the name
  and so known to anyone.

Both client libraries are optional (pip install bluewatch[mesh]):
`meshtastic` (GPL-3.0, separate package, only imported when a Meshtastic
node is configured) and `meshcore` (MIT). Without them this module does
nothing but log one line.

Targets are strings: "" (off), "/dev/ttyUSB0" or "COM5" (serial),
"tcp:192.168.1.50" or "tcp:192.168.1.50:4403" (TCP; Meshtastic's API port
is 4403, MeshCore's TCP companion port 5000).
"""

import asyncio
import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Awaitable, Callable, Optional

logger = logging.getLogger(__name__)

NETWORK_MESHTASTIC = "meshtastic"
NETWORK_MESHCORE = "meshcore"

MESHCORE_PUBLIC_KEY = bytes.fromhex("8b3387e9c5cdea6ac9e5edbaa115cd72")
MESHTASTIC_TCP_PORT = 4403
MESHCORE_TCP_PORT = 5000
MAX_TEXT = 500
RETRY_SECONDS = 60


@dataclass
class MeshMessage:
    network: str
    channel: str
    channel_idx: int
    text: str
    sender_id: Optional[str] = None
    sender_name: Optional[str] = None
    rssi: Optional[float] = None
    snr: Optional[float] = None
    hops: Optional[int] = None
    received_at: datetime = field(default_factory=datetime.now)


def parse_target(target: Optional[str], default_port: int) -> Optional[tuple[str, str, int]]:
    """("serial", path, 0) or ("tcp", host, port), or None when off/invalid."""
    t = (target or "").strip()
    if not t:
        return None
    if t.lower().startswith("tcp:"):
        rest = t[4:].strip()
        host, _, port = rest.rpartition(":") if rest.count(":") == 1 else (rest, "", "")
        if not host:
            host, port = rest, ""
        try:
            port_n = int(port) if port else default_port
        except ValueError:
            return None
        return ("tcp", host, port_n) if host and 0 < port_n < 65536 else None
    return ("serial", t, 0)


def meshtastic_channel_is_public(psk: Optional[bytes]) -> bool:
    """Empty key (no encryption) or a one-byte shorthand for the published
    default key."""
    psk = bytes(psk or b"")
    return len(psk) == 0 or (len(psk) == 1 and 0 <= psk[0] <= 10)


def meshcore_channel_is_public(name: Optional[str], secret: Optional[bytes]) -> bool:
    secret = bytes(secret or b"")
    if secret == MESHCORE_PUBLIC_KEY:
        return True
    if name and name.startswith("#"):
        return secret == hashlib.sha256(name.encode("utf-8")).digest()[:16]
    return False


def split_meshcore_text(text: str) -> tuple[Optional[str], str]:
    """MeshCore channel text arrives as "SenderName: message"."""
    name, sep, body = text.partition(": ")
    if sep and name and len(name) <= 32:
        return name, body
    return None, text


def _clean(text) -> str:
    s = "".join(ch for ch in str(text or "") if ch.isprintable() or ch in "\n")
    return s.strip()[:MAX_TEXT]


class MeshtasticSource:
    """Runs the meshtastic library's own reader thread; messages are handed
    back to the event loop through a queue."""

    def __init__(self, kind: str, where: str, port: int, queue: "asyncio.Queue[MeshMessage]", loop):
        self.kind, self.where, self.port = kind, where, port
        self.queue, self.loop = queue, loop
        self.iface = None
        self.lost = False
        self.public: dict[int, str] = {}

    def _connect(self) -> None:
        from pubsub import pub
        if self.kind == "tcp":
            from meshtastic.tcp_interface import TCPInterface
            try:
                self.iface = TCPInterface(hostname=self.where, portNumber=self.port)
            except TypeError:  # older library versions have no portNumber
                self.iface = TCPInterface(hostname=self.where)
        else:
            from meshtastic.serial_interface import SerialInterface
            self.iface = SerialInterface(devPath=self.where)
        self.public = {}
        node = getattr(self.iface, "localNode", None)
        for ch in (getattr(node, "channels", None) or []):
            try:
                role = int(getattr(ch, "role", 0))
                if role == 0:  # DISABLED
                    continue
                settings = ch.settings
                if meshtastic_channel_is_public(settings.psk):
                    self.public[int(ch.index)] = settings.name or ("Primary" if int(ch.index) == 0 else f"Channel {ch.index}")
            except Exception:
                continue
        pub.subscribe(self._on_text, "meshtastic.receive.text")
        pub.subscribe(self._on_lost, "meshtastic.connection.lost")
        logger.info(f"Mesh log: Meshtastic connected ({self.where}), public channels: {self.public or 'none'}")

    async def start(self) -> None:
        await asyncio.to_thread(self._connect)

    def _on_lost(self, interface=None, **_):
        if interface is None or interface is self.iface:
            self.lost = True

    def _on_text(self, packet=None, interface=None, **_):
        if interface is not self.iface or not packet:
            return
        try:
            if packet.get("toId") != "^all":
                return  # direct message: never logged
            idx = int(packet.get("channel", 0) or 0)
            if idx not in self.public:
                return
            text = _clean((packet.get("decoded") or {}).get("text"))
            if not text:
                return
            sender = packet.get("fromId")
            user = ((self.iface.nodes or {}).get(sender) or {}).get("user") or {}
            hops = None
            if packet.get("hopStart") is not None and packet.get("hopLimit") is not None:
                hops = int(packet["hopStart"]) - int(packet["hopLimit"])
            msg = MeshMessage(
                network=NETWORK_MESHTASTIC, channel=self.public[idx], channel_idx=idx, text=text,
                sender_id=sender, sender_name=_clean(user.get("longName") or user.get("shortName")) or None,
                rssi=packet.get("rxRssi"), snr=packet.get("rxSnr"), hops=hops,
            )
            self.loop.call_soon_threadsafe(self.queue.put_nowait, msg)
        except Exception as e:
            logger.debug(f"Mesh log: Meshtastic packet skipped: {e}")

    @property
    def alive(self) -> bool:
        return self.iface is not None and not self.lost

    async def stop(self) -> None:
        try:
            from pubsub import pub
            pub.unsubscribe(self._on_text, "meshtastic.receive.text")
            pub.unsubscribe(self._on_lost, "meshtastic.connection.lost")
        except Exception:
            pass
        if self.iface is not None:
            iface, self.iface = self.iface, None
            await asyncio.to_thread(iface.close)


class MeshCoreSource:
    def __init__(self, kind: str, where: str, port: int, queue: "asyncio.Queue[MeshMessage]"):
        self.kind, self.where, self.port, self.queue = kind, where, port, queue
        self.mc = None
        self.public: dict[int, str] = {}

    async def start(self) -> None:
        from meshcore import EventType, MeshCore
        if self.kind == "tcp":
            self.mc = await MeshCore.create_tcp(self.where, self.port)
        else:
            self.mc = await MeshCore.create_serial(self.where)
        if self.mc is None:
            raise ConnectionError("no answer from the MeshCore node")
        self.public = {}
        for idx in range(8):
            try:
                ev = await self.mc.commands.get_channel(idx)
            except Exception:
                break
            if ev is None or ev.type != EventType.CHANNEL_INFO:
                continue
            name = (ev.payload or {}).get("channel_name") or ""
            if name and meshcore_channel_is_public(name, (ev.payload or {}).get("channel_secret")):
                self.public[idx] = name
        self.mc.subscribe(EventType.CHANNEL_MSG_RECV, self._on_channel_msg)
        await self.mc.start_auto_message_fetching()
        logger.info(f"Mesh log: MeshCore connected ({self.where}), public channels: {self.public or 'none'}")

    async def _on_channel_msg(self, event) -> None:
        p = event.payload or {}
        try:
            idx = int(p.get("channel_idx", -1))
        except (TypeError, ValueError):
            return
        if idx not in self.public:
            return
        name, body = split_meshcore_text(str(p.get("text") or ""))
        body = _clean(body)
        if not body:
            return
        path_len = p.get("path_len")
        self.queue.put_nowait(MeshMessage(
            network=NETWORK_MESHCORE, channel=self.public[idx], channel_idx=idx, text=body,
            sender_name=_clean(name) or None, rssi=p.get("RSSI"), snr=p.get("SNR"),
            hops=path_len if isinstance(path_len, int) and 0 <= path_len < 64 else None,
        ))

    @property
    def alive(self) -> bool:
        return self.mc is not None and bool(getattr(self.mc, "is_connected", True))

    async def stop(self) -> None:
        if self.mc is not None:
            mc, self.mc = self.mc, None
            try:
                await mc.stop_auto_message_fetching()
            except Exception:
                pass
            try:
                await mc.disconnect()
            except Exception:
                pass


# Connection state per network, shown on the /mesh page.
STATUS: dict[str, str] = {NETWORK_MESHTASTIC: "off", NETWORK_MESHCORE: "off"}


class MeshLogManager:
    """Keeps one source per network running to match the saved settings,
    and hands every message to `store`."""

    def __init__(self, get_targets: Callable[[], Awaitable[tuple[str, str]]],
                 store: Callable[[MeshMessage], Awaitable[None]]):
        self._get_targets = get_targets
        self._store = store
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._sources: dict[str, object] = {}
        self._targets: dict[str, str] = {}
        self._retry_at: dict[str, float] = {}
        self.status = STATUS

    async def _ensure(self, network: str, target: str) -> None:
        loop = asyncio.get_running_loop()
        src = self._sources.get(network)
        if src is not None and (self._targets.get(network) != target or not src.alive):
            await src.stop()
            self._sources.pop(network, None)
            src = None
            if self._targets.get(network) == target:
                self.status[network] = "connection lost, retrying"
                self._retry_at[network] = loop.time() + RETRY_SECONDS
        self._targets[network] = target
        if src is not None:
            return
        default_port = MESHTASTIC_TCP_PORT if network == NETWORK_MESHTASTIC else MESHCORE_TCP_PORT
        parsed = parse_target(target, default_port)
        if parsed is None:
            self.status[network] = "off" if not target.strip() else "invalid address"
            return
        if loop.time() < self._retry_at.get(network, 0):
            return
        kind, where, port = parsed
        try:
            if network == NETWORK_MESHTASTIC:
                src = MeshtasticSource(kind, where, port, self._queue, loop)
            else:
                src = MeshCoreSource(kind, where, port, self._queue)
            await asyncio.wait_for(src.start(), timeout=60)
        except ImportError:
            pkg = "meshtastic" if network == NETWORK_MESHTASTIC else "meshcore"
            self.status[network] = f"needs the {pkg} package (pip install {pkg})"
            self._retry_at[network] = loop.time() + 600
            return
        except Exception as e:
            self.status[network] = f"cannot connect: {e or type(e).__name__}"
            self._retry_at[network] = loop.time() + RETRY_SECONDS
            try:
                await src.stop()
            except Exception:
                pass
            logger.info(f"Mesh log: {network} at {target}: {self.status[network]}")
            return
        self._sources[network] = src
        names = ", ".join(src.public.values()) or "none found"
        self.status[network] = f"connected, public channels: {names}"

    async def _drain(self) -> None:
        while True:
            msg = await self._queue.get()
            try:
                await self._store(msg)
            except Exception as e:
                logger.warning(f"Mesh log: could not store message: {e}")

    async def run(self, running: Callable[[], bool]) -> None:
        drain = asyncio.create_task(self._drain())
        try:
            while running():
                try:
                    meshtastic_t, meshcore_t = await self._get_targets()
                    await self._ensure(NETWORK_MESHTASTIC, meshtastic_t or "")
                    await self._ensure(NETWORK_MESHCORE, meshcore_t or "")
                except Exception as e:
                    logger.warning(f"Mesh log: {e}")
                await asyncio.sleep(15)
        finally:
            drain.cancel()
            for src in list(self._sources.values()):
                try:
                    await src.stop()
                except Exception:
                    pass
            self._sources.clear()
