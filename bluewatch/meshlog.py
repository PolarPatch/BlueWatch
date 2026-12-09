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
- Private channels: only those the operator adds on the Mesh page with
  their key (a channel they are a member of). The key is kept in the
  settings table and never sent back to the browser.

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
    path: Optional[str] = None   # MeshCore: repeater key bytes in order, hex, comma separated


def _recent(epoch) -> Optional[datetime]:
    """A node's "last heard" clock value, when it is plausible (the last 30
    days, not in the future): a node's clock can be unset or far off."""
    try:
        t = datetime.fromtimestamp(int(epoch))
    except (TypeError, ValueError, OverflowError, OSError):
        return None
    age = (datetime.now() - t).total_seconds()
    return t if -300 <= age <= 30 * 86400 else None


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


def _hw_name(value) -> Optional[str]:
    """Meshtastic's hardware model ("HELTEC_V3", or its number from an old
    library) as text, e.g. "Heltec V3"."""
    if value in (None, "", 0, "UNSET"):
        return None
    text = str(value).replace("_", " ").strip()[:32]
    if text.isdigit():
        return f"model {text}"
    words = [w if (any(c.isdigit() for c in w) or len(w) <= 2) else w.capitalize() for w in text.split()]
    return " ".join(words) or None


def _telemetry_values(telemetry) -> dict:
    """Meshtastic Telemetry (device and environment metrics) as the
    meshnodes.TELEMETRY_FIELDS a node row keeps."""
    if not isinstance(telemetry, dict):
        return {}
    dev, env = telemetry.get("deviceMetrics") or {}, telemetry.get("environmentMetrics") or {}
    pairs = (("battery", dev.get("batteryLevel")), ("voltage", dev.get("voltage")),
             ("ch_util", dev.get("channelUtilization")), ("air_util", dev.get("airUtilTx")),
             ("uptime", dev.get("uptimeSeconds")), ("temp", env.get("temperature")),
             ("humidity", env.get("relativeHumidity")))
    bounds = {"battery": (0, 101), "voltage": (0.5, 30), "ch_util": (0, 100), "air_util": (0, 100),
              "uptime": (0, 10 ** 9), "temp": (-60, 90), "humidity": (0, 100)}
    out = {}
    for k, v in pairs:
        if isinstance(v, (int, float)) and not isinstance(v, bool) and bounds[k][0] <= v <= bounds[k][1]:
            out[k] = v
    if out.get("temp") == 0 and out.get("humidity") in (None, 0):
        out.pop("temp")   # an empty environment message
    return out


def lorasniff_role(node_type) -> str:
    from .lorasniff import MESHCORE_ROLES
    return MESHCORE_ROLES.get(node_type, "") if isinstance(node_type, int) else ""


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
        pub.subscribe(self._on_packet, "meshtastic.receive")
        pub.subscribe(self._on_lost, "meshtastic.connection.lost")
        self._learn_nodes()
        logger.info(f"Mesh log: Meshtastic connected ({self.where}), public channels: {self.public or 'none'}")

    async def send(self, channel: str, text: str) -> str:
        """A reply on a public channel through the operator's own node."""
        idx = next((i for i, n in self.public.items() if n == channel), None)
        if idx is None:
            idx = min(self.public) if self.public else None
        if idx is None or self.iface is None:
            raise RuntimeError("the node has no public channel to send on")
        await asyncio.to_thread(self.iface.sendText, text, channelIndex=idx)
        return f"Meshtastic node ({self.where}), channel {self.public.get(idx)}"

    async def ask(self, node: str, what: str) -> dict:
        """Mesh 2: ask one node for its route (traceroute), position or
        telemetry through the own node. One request, answered by the node."""
        try:
            from meshtastic.protobuf import mesh_pb2, portnums_pb2, telemetry_pb2
        except ImportError:  # older library layout
            from meshtastic import mesh_pb2, portnums_pb2, telemetry_pb2
        if self.iface is None:
            raise RuntimeError("the Meshtastic node is not connected")
        dest = int(node.lstrip("!"), 16)
        loop = asyncio.get_running_loop()
        fut = loop.create_future()

        def done(p):
            loop.call_soon_threadsafe(lambda: fut.done() or fut.set_result(p))

        if what == "trace":
            data, port = mesh_pb2.RouteDiscovery(), portnums_pb2.PortNum.TRACEROUTE_APP
        elif what == "position":
            data, port = mesh_pb2.Position(), portnums_pb2.PortNum.POSITION_APP
        elif what == "telemetry":
            data = telemetry_pb2.Telemetry()
            data.device_metrics.CopyFrom(telemetry_pb2.DeviceMetrics())
            port = portnums_pb2.PortNum.TELEMETRY_APP
        else:
            raise ValueError(what)
        ch = min(self.public) if self.public else 0
        await asyncio.to_thread(self.iface.sendData, data, destinationId=dest, portNum=port, wantResponse=True,
                                onResponse=done, channelIndex=ch, hopLimit=3)
        try:
            p = await asyncio.wait_for(fut, 90)
        except asyncio.TimeoutError:
            raise RuntimeError("no answer within 90 s")
        dec = p.get("decoded") or {}
        if dec.get("portnum") == "ROUTING_APP":
            err = (dec.get("routing") or {}).get("errorReason") or "no answer"
            raise RuntimeError(f"the mesh answered: {err}")
        if what == "trace":
            rd = mesh_pb2.RouteDiscovery()
            rd.ParseFromString(dec.get("payload") or b"")

            def hops(ids, snrs, a, b):
                ends = [a] + [f"!{x:08x}" for x in ids] + [b]
                return [{"node": n, "snr": (snrs[i - 1] / 4 if 0 < i <= len(snrs) and snrs[i - 1] != -128 else None)}
                        for i, n in enumerate(ends)]
            me, them = f"!{int(p.get('to') or 0):08x}", f"!{int(p.get('from') or 0):08x}"
            return {"kind": "trace", "towards": hops(rd.route, list(rd.snr_towards), me, them),
                    "back": hops(rd.route_back, list(rd.snr_back), them, me) if len(rd.snr_back) else []}
        if what == "position":
            pos = dec.get("position") or {}
            return {"kind": "position", "values": {k: pos.get(k) for k in ("latitude", "longitude", "altitude", "satsInView")
                                                   if pos.get(k) is not None}}
        values = _telemetry_values(dec.get("telemetry"))
        if values:
            from . import meshnodes
            meshnodes.BOOK.set_telemetry(NETWORK_MESHTASTIC, node, values)
        return {"kind": "telemetry", "values": values}

    async def start(self) -> None:
        await asyncio.to_thread(self._connect)

    def _on_lost(self, interface=None, **_):
        if interface is None or interface is self.iface:
            self.lost = True

    def _my_num(self) -> Optional[int]:
        try:
            return int(self.iface.myInfo.my_node_num)
        except Exception:
            return None

    def _learn_nodes(self) -> None:
        """The node's own node database: names, roles, positions and when each
        was last heard, for the node list and the day ring (meshnodes.py)."""
        from . import meshnodes
        mine = self._my_num()
        for nid, n in list((self.iface.nodes or {}).items()):
            try:
                if n.get("num") == mine:
                    continue
                user, pos = n.get("user") or {}, n.get("position") or {}
                info = {"network": NETWORK_MESHTASTIC, "node": str(user.get("id") or nid),
                        "name": _clean(user.get("longName"))[:40] or None, "short_name": _clean(user.get("shortName"))[:8] or None,
                        "role": meshnodes.MESHTASTIC_ROLE_NAMES.get(str(user.get("role") or "CLIENT"), "client"),
                        "hops": n.get("hopsAway") if isinstance(n.get("hopsAway"), int) else None,
                        "hw": _hw_name(user.get("hwModel"))}
                if isinstance(pos.get("latitude"), (int, float)) and isinstance(pos.get("longitude"), (int, float)):
                    from .lorasniff import _place
                    place = _place(pos["latitude"], pos["longitude"])
                    if place:
                        info["lat"], info["lon"] = place
                self.loop.call_soon_threadsafe(meshnodes.BOOK.learn, info, _recent(n.get("lastHeard")))
                metrics = _telemetry_values({"deviceMetrics": n.get("deviceMetrics") or {}})
                if metrics:
                    self.loop.call_soon_threadsafe(meshnodes.BOOK.set_telemetry, NETWORK_MESHTASTIC, info["node"], metrics)
            except Exception as e:
                logger.debug(f"Mesh nodes: Meshtastic node skipped: {e}")

    def _on_packet(self, packet=None, interface=None, **_):
        """Every packet the node hears: who sent it, for the node list and
        the day ring. Nothing is stored from direct messages but the sender."""
        if interface is not self.iface or not packet:
            return
        if packet.get("viaMqtt"):
            from . import meshnodes
            meshnodes.BOOK.mqtt_skipped += 1   # came over the internet, not the air
            return
        try:
            from . import meshnodes
            sender = packet.get("from")
            if not isinstance(sender, int) or sender in (0, 0xFFFFFFFF) or sender == self._my_num():
                return
            hops = None
            if packet.get("hopStart") is not None and packet.get("hopLimit") is not None:
                hops = int(packet["hopStart"]) - int(packet["hopLimit"])
                hops = hops if 0 <= hops < 8 else None
            info: dict = {"network": NETWORK_MESHTASTIC, "node": f"!{sender:08x}", "packet": (sender, packet.get("id")), "hops": hops}
            decoded = packet.get("decoded") or {}
            port = decoded.get("portnum")
            if port == "NODEINFO_APP":
                user = decoded.get("user") or {}
                info.update({"name": _clean(user.get("longName"))[:40] or None, "short_name": _clean(user.get("shortName"))[:8] or None,
                             "role": meshnodes.MESHTASTIC_ROLE_NAMES.get(str(user.get("role") or "CLIENT"), "client"),
                             "hw": _hw_name(user.get("hwModel"))})
            elif port == "POSITION_APP":
                pos = decoded.get("position") or {}
                if isinstance(pos.get("latitude"), (int, float)) and isinstance(pos.get("longitude"), (int, float)):
                    from .lorasniff import _place
                    place = _place(pos["latitude"], pos["longitude"])
                    if place:
                        info["lat"], info["lon"] = place
            rssi, snr = packet.get("rxRssi"), packet.get("rxSnr")
            node = info["node"]
            telemetry = _telemetry_values(decoded.get("telemetry")) if port == "TELEMETRY_APP" else {}
            neighbours = []
            if port == "NEIGHBORINFO_APP":
                for nb in ((decoded.get("neighborinfo") or {}).get("neighbors") or [])[:32]:
                    if isinstance(nb.get("nodeId"), int) and nb["nodeId"] not in (0, 0xFFFFFFFF):
                        neighbours.append((f"!{nb['nodeId']:08x}", nb.get("snr")))
            relay = packet.get("relayNode")

            def note():
                try:
                    from . import meshpackets
                    meshpackets.LOG.add_meshtastic(packet, "Meshtastic node")
                except Exception as e:
                    logger.debug(f"Mesh 2 packets: {e}")
                book = meshnodes.BOOK
                book.count_packet(NETWORK_MESHTASTIC, rssi=rssi, snr=snr)
                book.note(info, rssi, snr)
                if hops == 0:
                    book.link(NETWORK_MESHTASTIC, node, meshnodes.ME, snr=snr)
                elif hops and isinstance(relay, int) and 0 < relay < 256:
                    # The relay is named by the last byte of its number only:
                    # a link only when one known node fits.
                    fits = [k[1] for k in book.nodes if k[0] == NETWORK_MESHTASTIC and k[1][-2:] == f"{relay:02x}"]
                    if len(fits) == 1 and fits[0] != node:
                        book.link(NETWORK_MESHTASTIC, fits[0], meshnodes.ME, snr=snr)
                for other, nb_snr in neighbours:
                    book.link(NETWORK_MESHTASTIC, node, other, snr=nb_snr)
                if telemetry:
                    book.set_telemetry(NETWORK_MESHTASTIC, node, telemetry)
            self.loop.call_soon_threadsafe(note)
        except Exception as e:
            logger.debug(f"Mesh nodes: Meshtastic packet skipped: {e}")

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
            if (packet.get("decoded") or {}).get("emoji"):   # a reaction (tapback) to another message
                text = f"{text} (reaction)"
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
            pub.unsubscribe(self._on_packet, "meshtastic.receive")
            pub.unsubscribe(self._on_lost, "meshtastic.connection.lost")
        except Exception:
            pass
        if self.iface is not None:
            iface, self.iface = self.iface, None
            await asyncio.to_thread(iface.close)


class MeshCoreSource:
    def __init__(self, kind: str, where: str, port: int, queue: "asyncio.Queue[MeshMessage]",
                 hashtags=(), private=()):
        self.kind, self.where, self.port, self.queue = kind, where, port, queue
        self.hashtags, self.private = tuple(hashtags), tuple(private)
        self.mc = None
        self.public: dict[int, str] = {}
        self._contacts_task: Optional[asyncio.Task] = None
        self.rx_packets = 0
        # Mesh 2 routes: the RX log copy of a public message has its path,
        # the message event does not; (sender, text) -> path, for a moment.
        self._decoder = None
        self._paths: dict[tuple[str, str], str] = {}

    async def _on_rx_log(self, event) -> None:
        """Every packet the node hears (the companion firmware's RX log): a
        signed advert names its node, the rest only counts as traffic."""
        from . import lorasniff, meshnodes
        p = event.payload or {}
        try:
            raw = bytes.fromhex(str(p.get("payload") or ""))
        except ValueError:
            return
        if not raw:
            return
        self.rx_packets += 1
        meshnodes.BOOK.count_packet(NETWORK_MESHCORE, rssi=p.get("rssi"), snr=p.get("snr"))
        try:
            from . import meshpackets
            meshpackets.LOG.add_raw(NETWORK_MESHCORE, raw, p.get("rssi"), p.get("snr"), "MeshCore node",
                                    mc_channels=self._decoder.channels if self._decoder is not None else None)
        except Exception as e:
            logger.debug(f"Mesh 2 packets: {e}")
        try:
            advert = lorasniff.meshcore_advert(raw)
            meshnodes.BOOK.note(advert, p.get("rssi"), p.get("snr"))
            flood = lorasniff.meshcore_flood_path(raw)
            if flood is not None:
                sender = advert["node"] if advert else None
                meshnodes.BOOK.path_links(NETWORK_MESHCORE, ["#" + h for h in flood], sender, snr=p.get("snr"))
                if self._decoder is not None and not advert:
                    msg = self._decoder.decode(raw, p.get("rssi"), p.get("snr"))
                    if msg is not None:
                        self._paths[(msg.sender_name or "", msg.text)] = ",".join(flood)
                        while len(self._paths) > 200:
                            self._paths.pop(next(iter(self._paths)))
                        if msg.channel not in self.public.values():
                            # A private channel or #hashtag set up here but
                            # not on the node: read from the RX log instead.
                            msg.path = self._paths.pop((msg.sender_name or "", msg.text), None)
                            self.queue.put_nowait(msg)
        except Exception as e:
            logger.debug(f"Mesh nodes: MeshCore packet skipped: {e}")

    async def _contacts_loop(self) -> None:
        """The node's contact list every 10 minutes: companions, repeaters,
        room servers and sensors it has heard adverts from."""
        from meshcore import EventType
        from . import lorasniff, meshnodes
        while self.mc is not None:
            try:
                ev = await self.mc.commands.get_contacts()
                if ev is not None and ev.type == EventType.CONTACTS:
                    for key, c in (ev.payload or {}).items():
                        key = str(c.get("public_key") or key)
                        if len(key) < 16:
                            continue
                        info = {"network": NETWORK_MESHCORE, "node": key[:16], "public_key": key,
                                "name": _clean(c.get("adv_name"))[:32] or None,
                                "role": lorasniff.MESHCORE_ROLES.get(c.get("type"), "")}
                        plen = c.get("out_path_len")
                        if isinstance(plen, int) and 0 <= plen < 64:
                            info["hops"] = plen
                        lat, lon = c.get("adv_lat"), c.get("adv_lon")
                        if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
                            place = lorasniff._place(lat, lon)
                            if place:
                                info["lat"], info["lon"] = place
                        meshnodes.BOOK.learn(info, _recent(c.get("last_advert")))
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.debug(f"Mesh nodes: MeshCore contacts: {e}")
            await asyncio.sleep(600)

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
            secret = bytes((ev.payload or {}).get("channel_secret") or b"")
            if name and (meshcore_channel_is_public(name, secret)
                         or any(secret == key for _, key in self.private)):
                self.public[idx] = name
        from .lorasniff import MeshCoreDecoder
        tags = [n for n in self.public.values() if n.startswith("#")]
        self._decoder = MeshCoreDecoder(tags + [t for t in self.hashtags if t not in tags], self.private)
        self.mc.subscribe(EventType.CHANNEL_MSG_RECV, self._on_channel_msg)
        self.mc.subscribe(EventType.RX_LOG_DATA, self._on_rx_log)
        await self.mc.start_auto_message_fetching()
        self._contacts_task = asyncio.create_task(self._contacts_loop())
        logger.info(f"Mesh log: MeshCore connected ({self.where}), channels: {self.public or 'none'}")

    async def send(self, channel: str, text: str) -> str:
        idx = next((i for i, n in self.public.items() if n == channel), None)
        if idx is None:
            idx = min(self.public) if self.public else None
        if idx is None or self.mc is None:
            raise RuntimeError("the node has no public channel to send on")
        await self.mc.commands.send_chan_msg(idx, text)
        return f"MeshCore node ({self.where}), channel {self.public.get(idx)}"

    @property
    def node_name(self) -> Optional[str]:
        return ((self.mc.self_info or {}).get("name") if self.mc is not None else None) or None

    async def set_name(self, name: str) -> None:
        """The node's own name (a setting on the node, nothing is sent; the
        mesh learns it from the node's next advert)."""
        from meshcore import EventType
        ev = await self.mc.commands.set_name(name)
        if ev is None or ev.type == EventType.ERROR:
            raise RuntimeError("the node did not take the name")
        await self.mc.commands.send_appstart()   # refreshes self_info

    async def advert(self, flood: bool = True) -> str:
        """One advert from the node: its name and key, so others list it."""
        from meshcore import EventType
        ev = await self.mc.commands.send_advert(flood=flood)
        if ev is None or ev.type == EventType.ERROR:
            raise RuntimeError("the node did not send the advert")
        return f"MeshCore node ({self.where})"

    async def ask(self, public_key: str, what: str, role: str = "") -> dict:
        """Mesh 2: ask one MeshCore node through the own companion node:
        status (repeaters and room servers; a guest login with no password
        first when it does not answer), telemetry, or a trace there and back
        along the known path, with the SNR at each hop."""
        import random
        from meshcore import EventType
        if self.mc is None:
            raise RuntimeError("the MeshCore node is not connected")
        contact = self.mc.get_contact_by_key_prefix((public_key or "")[:12]) if public_key else None
        if contact is None:
            raise RuntimeError("not in your MeshCore node's contacts yet (it adds a node when it hears its advert)")
        if what == "status":
            res = await self.mc.commands.req_status_sync(contact, min_timeout=8)
            if res is None and role in ("repeater", "room server"):
                await self.mc.commands.send_login_sync(contact, "", min_timeout=8)
                res = await self.mc.commands.req_status_sync(contact, min_timeout=8)
            if res is None and role in ("repeater", "room server"):
                # wadamesh beta_109: a repeater with no guest access never
                # answers; a trace needs no login, so try that instead.
                try:
                    tr = await self.ask(public_key, "trace", role)
                except Exception:
                    raise RuntimeError("no answer to status (it may need a login with a password), "
                                       "and no answer to a trace either")
                tr["note"] = ("No status answer: the node may refuse guest logins. "
                              "Traced it instead, which needs no login.")
                return tr
            if res is None:
                raise RuntimeError("no answer (it may need a login with a password)")
            return {"kind": "status", "values": {k: v for k, v in res.items()
                                                 if isinstance(v, (int, float)) and not isinstance(v, bool)}}
        if what == "telemetry":
            lpp = await self.mc.commands.req_telemetry_sync(contact, min_timeout=8)
            if lpp is None:
                raise RuntimeError("no answer")
            vals = []
            for x in lpp if isinstance(lpp, list) else []:
                if isinstance(x, dict):
                    v = x.get("value")
                    vals.append({"type": str(x.get("type") or "")[:30],
                                 "value": v if isinstance(v, (int, float, str)) else str(v)[:80]})
            return {"kind": "telemetry", "lpp": vals}
        if what == "trace":
            plen = contact.get("out_path_len")
            out_path = str(contact.get("out_path") or "")
            way = [out_path[i:i + 2] for i in range(0, 2 * plen, 2)] if isinstance(plen, int) and 0 < plen < 64 else []
            path = way + [public_key[:2]] + list(reversed(way))
            tag = random.randint(1, 0xFFFFFFFF)
            ev = await self.mc.commands.send_trace(path=",".join(path), tag=tag)
            if ev is None or ev.type == EventType.ERROR:
                raise RuntimeError("the node did not send the trace")
            wait = min(max((ev.payload or {}).get("suggested_timeout", 10000) / 800, 10), 60)
            res = await self.mc.dispatcher.wait_for_event(EventType.TRACE_DATA, attribute_filters={"tag": tag}, timeout=wait)
            if res is None:
                raise RuntimeError("no answer" + ("" if way else " (no known path: it may not be a direct neighbour)"))
            return {"kind": "trace", "plan": path, "path": [{"hash": h.get("hash"), "snr": h.get("snr")}
                                                            for h in (res.payload or {}).get("path") or []]}
        raise ValueError(what)

    async def discover(self, wait_s: float = 12.0) -> list[dict]:
        """Mesh 2: who hears me (OnAir's MeshCore discover idea). The node
        sends one zero-hop discover request; every neighbour that hears it
        answers with its key, its type and how well it heard us."""
        import random
        from meshcore import EventType
        if self.mc is None:
            raise RuntimeError("the MeshCore node is not connected")
        tag = random.randint(1, 0xFFFFFFFF)
        want = tag.to_bytes(4, "little").hex()
        found: dict[str, dict] = {}

        async def on_reply(event):
            p = event.payload or {}
            if str(p.get("tag")) != want or not p.get("pubkey"):
                return
            found[p["pubkey"]] = {"public_key": p["pubkey"], "role": lorasniff_role(p.get("node_type")),
                                  "snr_there": p.get("SNR_in"), "snr_here": p.get("SNR"), "rssi_here": p.get("RSSI")}

        sub = self.mc.subscribe(EventType.DISCOVER_RESPONSE, on_reply)
        try:
            # all node types: companions, repeaters, room servers, sensors
            ev = await self.mc.commands.send_node_discover_req(0x1E, prefix_only=False, tag=tag)
            if ev is None or ev.type == EventType.ERROR:
                raise RuntimeError("the node did not send the discover request (firmware too old?)")
            await asyncio.sleep(wait_s)
        finally:
            try:
                self.mc.unsubscribe(sub)
            except Exception:
                pass
        return list(found.values())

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
        sender = _clean(name) or None
        self.queue.put_nowait(MeshMessage(
            network=NETWORK_MESHCORE, channel=self.public[idx], channel_idx=idx, text=body,
            sender_name=sender, rssi=p.get("RSSI"), snr=p.get("SNR"),
            hops=path_len if isinstance(path_len, int) and 0 <= path_len < 64 else None,
            path=self._paths.pop((sender or "", body), None),
        ))

    @property
    def alive(self) -> bool:
        return self.mc is not None and bool(getattr(self.mc, "is_connected", True))

    async def stop(self) -> None:
        if self._contacts_task is not None:
            self._contacts_task.cancel()
            self._contacts_task = None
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


class SnifferSource:
    """A receive-only LoRa sniffer (bluewatch-lora firmware) on USB serial or
    TCP: JSON lines with raw packets, decrypted here with public keys only
    (lorasniff.py)."""

    def __init__(self, kind: str, where: str, port: int, queue: "asyncio.Queue[MeshMessage]", hashtags=(),
                 mt_private=(), mc_private=()):
        from . import lorasniff
        self.kind, self.where, self.port, self.queue = kind, where, port, queue
        self.mt = lorasniff.MeshtasticDecoder(private=mt_private)
        self.mc = lorasniff.MeshCoreDecoder(hashtags, mc_private)
        self.mt_private, self.mc_private = tuple(mt_private), tuple(mc_private)
        from . import lorawan
        self.lorawan = lorawan.OperatorWatch()
        self.net: Optional[str] = None
        self.freq: Optional[float] = None
        self.packets = 0
        self.fw: Optional[str] = None
        self.tx_result: Optional[dict] = None
        self.public: dict[int, str] = {}
        self._task: Optional[asyncio.Task] = None
        self._serial = None
        self._writer = None
        self.lost = False

    async def start(self) -> None:
        loop = asyncio.get_running_loop()
        lines: asyncio.Queue = asyncio.Queue(maxsize=2000)
        if self.kind == "tcp":
            reader, self._writer = await asyncio.open_connection(self.where, self.port)

            async def pump():
                while True:
                    raw = await reader.readline()
                    if not raw:
                        raise ConnectionError("closed")
                    await lines.put(raw)
        else:
            import serial  # pyserial, installed with meshtastic/meshcore
            self._serial = await asyncio.to_thread(serial.Serial, self.where, 115200, timeout=1)

            async def pump():
                while True:
                    raw = await asyncio.to_thread(self._serial.readline)
                    if raw:
                        await lines.put(raw)

        async def run():
            reader_task = asyncio.create_task(pump())
            try:
                while not reader_task.done():
                    try:
                        raw = await asyncio.wait_for(lines.get(), timeout=1)
                    except asyncio.TimeoutError:
                        continue
                    self.handle_line(raw)
                reader_task.result()
            except Exception as e:
                logger.info(f"Mesh log: sniffer {self.where}: {e}")
            finally:
                reader_task.cancel()
                self.lost = True

        self._task = loop.create_task(run())
        if self._writer is not None:
            self._writer.write(b"info\n")
        elif self._serial is not None:
            await asyncio.to_thread(self._serial.write, b"info\n")
        self.public = {0: "Meshtastic default-key channels", 1: "MeshCore Public and #hashtags"}
        if mt_private := [n for n, _ in self.mt_private]:
            self.public[2] = "Meshtastic " + ", ".join(mt_private)
        if mc_private := [n for n, _ in self.mc_private]:
            self.public[3] = "MeshCore " + ", ".join(mc_private)

    def handle_line(self, raw: bytes) -> None:
        import json
        try:
            msg = json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            return
        if not isinstance(msg, dict):
            return
        if msg.get("t") == "hello":
            self.net, self.freq = msg.get("net"), msg.get("freq")
            self.fw = msg.get("fw")
            return
        if msg.get("t") == "tx":
            self.tx_result = msg
            return
        if msg.get("t") != "pkt":
            return
        try:
            data = bytes.fromhex(str(msg.get("hex", "")))
        except ValueError:
            return
        self.packets += 1
        net = msg.get("net") or self.net
        rssi, snr = msg.get("rssi"), msg.get("snr")
        out = None
        if net == "aprs":
            from .lorasniff import decode_lora_aprs
            out = decode_lora_aprs(data, rssi, snr)
            if out is not None:
                try:
                    self.queue.put_nowait(out)
                except asyncio.QueueFull:
                    pass
            return
        if net == "lorawan":
            # LoRaWAN operators (lorawan.py): queued like a message, stored as a device.
            out = self.lorawan.feed(data, rssi)
            if out is not None:
                try:
                    self.queue.put_nowait(out)
                except asyncio.QueueFull:
                    pass
            return
        # The node list (meshnodes.py): only when the firmware says which
        # network the packet is from, so a packet is never read as the wrong one.
        try:
            from . import lorasniff, meshnodes
            if net in (NETWORK_MESHTASTIC, NETWORK_MESHCORE):
                meshnodes.BOOK.count_packet(net, rssi=rssi, snr=snr)
                from . import meshpackets
                meshpackets.LOG.add_raw(net, data, rssi, snr, self.where, channels=self.mt.channels,
                                        mc_channels=self.mc.channels)
            if net == NETWORK_MESHTASTIC:
                meshnodes.BOOK.note(self.mt.node(data), rssi, snr)
            elif net == NETWORK_MESHCORE:
                advert = lorasniff.meshcore_advert(data)
                meshnodes.BOOK.note(advert, rssi, snr)
                flood = lorasniff.meshcore_flood_path(data)
                if flood is not None:
                    meshnodes.BOOK.path_links(NETWORK_MESHCORE, ["#" + h for h in flood],
                                              advert["node"] if advert else None, snr=snr)
        except Exception as e:   # a bad packet must never stop the reader
            logger.debug(f"Mesh nodes: {e}")
        if net != NETWORK_MESHCORE:
            out = self.mt.decode(data, rssi, snr)
        if out is None and net != NETWORK_MESHTASTIC:
            out = self.mc.decode(data, rssi, snr)
            if out is not None:
                try:
                    flood = lorasniff.meshcore_flood_path(data)
                    out.path = ",".join(flood) if flood else None
                except Exception:
                    pass
        if out is not None:
            try:
                self.queue.put_nowait(out)
            except asyncio.QueueFull:
                pass

    async def write(self, line: str) -> None:
        data = (line.strip() + "\n").encode()
        if self._writer is not None:
            self._writer.write(data)
            await self._writer.drain()
        elif self._serial is not None:
            await asyncio.to_thread(self._serial.write, data)

    async def configure(self, commands: list[str]) -> bool:
        """Radio presets ("def ...") go over USB serial only."""
        if self._serial is None:
            return False
        for c in commands:
            await self.write(c)
            await asyncio.sleep(0.2)
        return True

    async def send_packet(self, net: str, packet: bytes, tx_key: str = "") -> str:
        """One mesh packet through the board's LoRa chip (firmware 0.3+)."""
        self.tx_result = None
        if self._serial is not None:
            await self.write(f"tx {net} {packet.hex()}")
        elif tx_key:
            await self.write(f"tx {tx_key} {net} {packet.hex()}")
        else:
            raise RuntimeError("this listener is on TCP and has no tx key set (Config > Mesh)")
        for _ in range(50):
            await asyncio.sleep(0.1)
            if self.tx_result is not None:
                break
        r = self.tx_result
        if r is None:
            raise RuntimeError("no answer from the LoRa board (firmware 0.3 or newer is needed to send)")
        if not r.get("ok"):
            raise RuntimeError(f"the LoRa board refused: {r.get('msg') or 'radio error'}")
        return f"LoRa board {self.where} ({r.get('airtime_ms')} ms on air)"

    def describe(self) -> str:
        where = f"{self.net} {self.freq} MHz" if self.net else "waiting for hello"
        return f"connected, listening on {where}, {self.packets} packets heard"

    @property
    def alive(self) -> bool:
        return self._task is not None and not self.lost

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
        if self._writer is not None:
            self._writer.close()
        if self._serial is not None:
            try:
                await asyncio.to_thread(self._serial.close)
            except Exception:
                pass


# Connection state per source ("meshtastic", "meshcore", "sniffer <target>"),
# shown on the /mesh page.
STATUS: dict[str, str] = {NETWORK_MESHTASTIC: "off", NETWORK_MESHCORE: "off"}
MANAGER: Optional["MeshLogManager"] = None
SNIFFER_TCP_PORT = 5050
DEDUP_SECONDS = 600


class MeshLogManager:
    """Keeps one source per configured node or sniffer running to match the
    saved settings, and hands every message to `store`. The same message
    heard by a node and a sniffer is stored once."""

    def __init__(self, get_targets: Callable[[], Awaitable[dict]],
                 store: Callable[[MeshMessage], Awaitable[None]],
                 on_lorawan: Optional[Callable[[object], Awaitable[None]]] = None,
                 on_repeat: Optional[Callable[[int], Awaitable[None]]] = None):
        self._get_targets = get_targets
        self._store = store
        self._on_repeat = on_repeat
        self._on_lorawan = on_lorawan
        self._configured: dict[str, tuple] = {}
        global MANAGER
        MANAGER = self
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._sources: dict[str, object] = {}
        self._targets: dict[str, str] = {}
        self._retry_at: dict[str, float] = {}
        # Message board: every message stored in the last DEDUP_SECONDS, by
        # (network, sender, text) -> (time, stored row id). A copy heard again
        # (a repeater, a second listener, our own reply coming back) is
        # counted on the stored row instead of being stored twice.
        self._recent: dict[tuple, tuple[float, Optional[int]]] = {}
        self._hashtags: tuple = ()
        self._private: tuple = ()   # (network, name, key bytes), from the settings
        self.status = STATUS

    def _make(self, key: str, kind: str, where: str, port: int, loop):
        if key == NETWORK_MESHTASTIC:
            return MeshtasticSource(kind, where, port, self._queue, loop)
        def mine(net):
            return [(n, k) for x, n, k in self._private if x == net]
        if key == NETWORK_MESHCORE:
            return MeshCoreSource(kind, where, port, self._queue, self._hashtags, mine(NETWORK_MESHCORE))
        return SnifferSource(kind, where, port, self._queue, self._hashtags,
                             mine(NETWORK_MESHTASTIC), mine(NETWORK_MESHCORE))

    async def _ensure(self, key: str, target: str) -> None:
        loop = asyncio.get_running_loop()
        src = self._sources.get(key)
        if src is not None and (self._targets.get(key) != target or not src.alive):
            await src.stop()
            self._sources.pop(key, None)
            src = None
            if self._targets.get(key) == target:
                self.status[key] = "connection lost, retrying"
                self._retry_at[key] = loop.time() + RETRY_SECONDS
        self._targets[key] = target
        if src is not None:
            if isinstance(src, SnifferSource):
                self.status[key] = src.describe()
            return
        default_port = {NETWORK_MESHTASTIC: MESHTASTIC_TCP_PORT, NETWORK_MESHCORE: MESHCORE_TCP_PORT}.get(key, SNIFFER_TCP_PORT)
        parsed = parse_target(target, default_port)
        if parsed is None:
            self.status[key] = "off" if not target.strip() else "invalid address"
            return
        if loop.time() < self._retry_at.get(key, 0):
            return
        kind, where, port = parsed
        src = None
        try:
            src = self._make(key, kind, where, port, loop)
            await asyncio.wait_for(src.start(), timeout=60)
        except ImportError as e:
            pkg = {NETWORK_MESHTASTIC: "meshtastic", NETWORK_MESHCORE: "meshcore"}.get(key, getattr(e, "name", None) or "pyserial")
            self.status[key] = f"needs the {pkg} package (pip install {pkg})"
            self._retry_at[key] = loop.time() + 600
            return
        except Exception as e:
            self.status[key] = f"cannot connect: {e or type(e).__name__}"
            self._retry_at[key] = loop.time() + RETRY_SECONDS
            if src is not None:
                try:
                    await src.stop()
                except Exception:
                    pass
            logger.info(f"Mesh log: {key} at {target}: {self.status[key]}")
            return
        self._sources[key] = src
        if isinstance(src, SnifferSource):
            self.status[key] = src.describe()
        else:
            self.refresh_status(key)

    def refresh_status(self, key: str) -> None:
        src = self._sources.get(key)
        if src is None or isinstance(src, SnifferSource):
            return
        names = ", ".join(src.public.values()) or "none found"
        me = getattr(src, "node_name", None)
        self.status[key] = f"connected{' as ' + me if me else ''}, channels: {names}"

    def _seen(self, msg: MeshMessage) -> Optional[tuple]:
        """The board entry for a message already stored, else None."""
        now = msg.received_at.timestamp()
        for k in [k for k, (t, _) in self._recent.items() if now - t > DEDUP_SECONDS]:
            del self._recent[k]
        for sender in {msg.sender_id, msg.sender_name} - {None, ""}:
            entry = self._recent.get((msg.network, sender, msg.text))
            if entry:
                return entry
        return None

    def _remember(self, msg: MeshMessage, row_id: Optional[int], *senders: Optional[str]) -> None:
        t = msg.received_at.timestamp()
        for sender in set(senders or (msg.sender_id or msg.sender_name,)) - {None, ""}:
            self._recent[(msg.network, sender, msg.text)] = (t, row_id)

    def _duplicate(self, msg: MeshMessage) -> bool:
        if self._seen(msg):
            return True
        self._remember(msg, None)
        return False

    def note_sent(self, msg: MeshMessage, row_id: Optional[int], node_name: str) -> None:
        """Our own reply, stored by the web server: when a repeater sends it
        back, it counts as a repeat (proof it went out), not a new message."""
        self._remember(msg, row_id, msg.sender_id, node_name)

    async def configure_sniffers(self, commands: list[str]) -> int:
        n = 0
        for key, src in self._sources.items():
            if key.startswith("sniffer ") and getattr(src, "alive", False):
                if await src.configure(commands):
                    n += 1
        return n

    def own_position(self) -> Optional[tuple[float, float, str]]:
        """Where the operator's own node says it is: the MeshCore companion's
        advert position, else the Meshtastic node's position. (lat, lon, source)."""
        from .lorasniff import _place
        mc = self._sources.get(NETWORK_MESHCORE)
        info = getattr(getattr(mc, "mc", None), "self_info", None) or {}
        lat, lon = info.get("adv_lat"), info.get("adv_lon")
        if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
            place = _place(lat, lon)
            if place:
                return place[0], place[1], "MeshCore node"
        mt = self._sources.get(NETWORK_MESHTASTIC)
        iface = getattr(mt, "iface", None)
        try:
            me = (iface.nodesByNum or {}).get(iface.myInfo.my_node_num) or {}
            pos = me.get("position") or {}
            if isinstance(pos.get("latitude"), (int, float)) and isinstance(pos.get("longitude"), (int, float)):
                place = _place(pos["latitude"], pos["longitude"])
                if place:
                    return place[0], place[1], "Meshtastic node"
        except Exception:
            pass
        return None

    def meshcore_node(self) -> Optional["MeshCoreSource"]:
        node = self._sources.get(NETWORK_MESHCORE)
        return node if isinstance(node, MeshCoreSource) and node.alive else None

    async def send(self, network: str, channel: str, text: str, cfg: dict) -> str:
        """Send a reply, first through the operator's own LoRa board or node,
        and only then through a HackRF. Returns how it went out."""
        from . import meshtx
        errors = []
        node_name = (cfg.get("node_name") or "BlueWatch").strip()[:30]
        sniffers = [s for k, s in self._sources.items() if k.startswith("sniffer ") and getattr(s, "alive", False)]
        for src in sniffers:
            try:
                if network == NETWORK_MESHTASTIC:
                    pkt = meshtx.meshtastic_text(int(cfg["node_id"]), channel or cfg.get("meshtastic_channel") or "LongFast", text)
                else:
                    secret = MESHCORE_PUBLIC_KEY
                    if channel and channel.startswith("#"):
                        from .lorasniff import meshcore_hashtag_secret
                        secret = meshcore_hashtag_secret(channel)
                    pkt = meshtx.meshcore_group_text(node_name, text, secret=secret)
                return await src.send_packet(network, pkt, cfg.get("tx_key") or "")
            except Exception as e:
                errors.append(str(e))
        node = self._sources.get(network)
        if node is not None and getattr(node, "alive", False):
            try:
                return await node.send(channel, text)
            except Exception as e:
                errors.append(str(e))
        from . import sdr
        if any(v.get("kind") == "hackrf" for v in sdr.STATUS.values()):
            errors.append("sending through the HackRF needs its LoRa modulator, which is not built yet")
        raise RuntimeError("; ".join(errors) or "no LoRa board, node or HackRF connected to send with")

    async def ask(self, network: str, node: str, what: str, role: str = "", public_key: str = "") -> dict:
        """Mesh 2: one question to one node through the own node."""
        src = self._sources.get(network)
        if src is None or not getattr(src, "alive", False):
            raise RuntimeError(f"needs your own {'Meshtastic' if network == NETWORK_MESHTASTIC else 'MeshCore'} node "
                               "connected (Node connection on the Mesh page)")
        if network == NETWORK_MESHCORE:
            return await src.ask(public_key or node, what, role)
        return await src.ask(node, what)

    async def discover(self) -> list[dict]:
        src = self._sources.get(NETWORK_MESHCORE)
        if src is None or not getattr(src, "alive", False):
            raise RuntimeError("needs your own MeshCore node connected (Node connection on the Mesh page)")
        return await src.discover()

    async def _drain(self) -> None:
        while True:
            msg = await self._queue.get()
            if not isinstance(msg, MeshMessage):
                if self._on_lorawan is not None:
                    try:
                        await self._on_lorawan(msg)
                    except Exception as e:
                        logger.warning(f"Mesh log: could not store LoRaWAN operator: {e}")
                continue
            entry = self._seen(msg)
            if entry:
                if entry[1] is not None and self._on_repeat is not None:
                    try:
                        await self._on_repeat(entry[1])
                    except Exception as e:
                        logger.debug(f"Mesh log: repeat count: {e}")
                continue
            self._remember(msg, None)
            try:
                row_id = await self._store(msg)
                self._remember(msg, row_id if isinstance(row_id, int) else None)
            except Exception as e:
                logger.warning(f"Mesh log: could not store message: {e}")

    async def run(self, running: Callable[[], bool]) -> None:
        drain = asyncio.create_task(self._drain())
        try:
            while running():
                try:
                    t = await self._get_targets()
                    hashtags = tuple(t.get("hashtags") or ())
                    from .lorasniff import private_channels
                    private = tuple((net, n, k) for net in (NETWORK_MESHTASTIC, NETWORK_MESHCORE)
                                    for n, k in private_channels(t.get("private"), net))
                    if hashtags != self._hashtags or private != self._private:
                        # New channel keys: sniffers and the MeshCore node
                        # restart with them.
                        self._hashtags, self._private = hashtags, private
                        for key in [k for k in self._sources if k.startswith("sniffer ") or k == NETWORK_MESHCORE]:
                            await self._sources.pop(key).stop()
                    await self._ensure(NETWORK_MESHTASTIC, t.get("meshtastic") or "")
                    await self._ensure(NETWORK_MESHCORE, t.get("meshcore") or "")
                    wanted = {"sniffer " + s: s for s in (t.get("sniffers") or []) if s.strip()}
                    for key in [k for k in list(self._sources) if k.startswith("sniffer ") and k not in wanted]:
                        await self._sources.pop(key).stop()
                    for key in [k for k in list(self.status) if k.startswith("sniffer ") and k not in wanted]:
                        del self.status[key]
                    for key, target in wanted.items():
                        await self._ensure(key, target)
                    # Push the Mesh config's radio presets to each LoRa board
                    # once (again after a change or a reconnect).
                    cmds = tuple(t.get("radio_commands") or ())
                    for key, src in self._sources.items():
                        if key.startswith("sniffer ") and getattr(src, "alive", False) and cmds \
                                and self._configured.get(key) != (id(src), cmds):
                            if await src.configure(list(cmds)):
                                self._configured[key] = (id(src), cmds)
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
