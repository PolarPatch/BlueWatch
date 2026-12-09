"""BlueWatch daemon - continuous Bluetooth scanning service."""

import argparse
import asyncio
import json
import logging
import os
import platform
import signal
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import aiohttp

from . import active_scan, crowd, db, ears, livesignal, meshlog, meshnodes, rfactivity, rfband, rfstations, timefmt, wifi, wifi_sniffer, wigle, __version__
from .classifier import CLASSIFIER_VERSION, is_randomized_mac
from .config import DATA_DIR, SCAN_INTERVAL, SOCKET_PATH, METRICS_PORT, WEB_PORT, WIFI_IFACE, WIFI_PCAP
from .scanner import BluetoothScanner, ScannedDevice, list_adapters
from .esp32_scanner import ESP32Scanner
from .mdns import MdnsScanner
from .rtl433 import Rtl433Scanner
from . import archive
from .web import WebServer
from .webapp.server import _device_to_json
from .notifications import NotificationManager

# How often what remote ears have posted is written to the database.
EARS_FLUSH_SECONDS = 10

def _sd_notify(message: str) -> None:
    """Send a message to systemd over the $NOTIFY_SOCKET datagram socket
    (sd_notify, e.g. "WATCHDOG=1") -- a no-op outside systemd (no env
    var set) or on any error, so this is always safe to call. Talks to
    the socket directly rather than pulling in the `sdnotify` package,
    since the protocol is a single UDP-style datagram write."""
    addr = os.environ.get("NOTIFY_SOCKET")
    if not addr:
        return
    if addr.startswith("@"):
        addr = "\0" + addr[1:]
    try:
        import socket
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        try:
            sock.connect(addr)
            sock.sendall(message.encode())
        finally:
            sock.close()
    except OSError:
        pass


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


class BlueWatchDaemon:
    """Main daemon process for Bluetooth scanning."""

    def __init__(self, adapter: Optional[str] = None, classic_adapter: Optional[str] = None, web_port: Optional[int] = None, metrics_port: Optional[int] = None,
                 wifi_iface: Optional[str] = None, wifi_pcap: Optional[str] = None):
        self.scanner = BluetoothScanner(adapter=adapter, classic_adapter=classic_adapter)
        self.running = False
        self.clients: list[asyncio.StreamWriter] = []
        self._server: asyncio.Server | None = None
        self._web_port = web_port
        self._web_server: WebServer | None = None
        self._notifications = NotificationManager()
        self._metrics = None
        self._metrics_port = metrics_port
        self._http_session: aiohttp.ClientSession | None = None
        self._start_time = time.monotonic()
        self._esp32_scanner: ESP32Scanner | None = None
        self._esp32_config: tuple[bool, str] | None = None
        self._last_scan_cycle = time.monotonic()
        self._wifi_iface = wifi_iface or WIFI_IFACE
        self._wifi_pcap = wifi_pcap or WIFI_PCAP

    async def start(self) -> None:
        """Start the daemon."""
        logger.info("Starting bluewatch daemon...")

        if self.scanner._use_dual_adapter:
            logger.info(f"Dual-adapter mode: BLE on {self.scanner.adapter}, classic on {self.scanner.classic_adapter}")
        else:
            adapter = self.scanner.adapter or "auto"
            logger.info(f"Single-adapter mode: {adapter} (BLE and classic scans run sequentially)")

        # Keep systemd's watchdog fed while starting up. On a Pi 3 after a
        # cold boot, init_db()'s integrity check on a ~200 MB database can
        # take longer than WatchdogSec, so systemd killed the daemon before
        # the regular watchdog loop had started (seen 2026-10-09).
        startup_watchdog = asyncio.create_task(self._startup_watchdog_loop())

        # Initialize database
        await db.init_db()
        logger.info(f"Database initialized at {db.DB_PATH}")

        from .classifier import set_custom_types
        custom_types = await db.get_custom_types()
        set_custom_types([(t["key"], t["icon"], t["label"]) for t in custom_types])

        # Initialize notifications
        await self._notifications.start()

        # Setup signal handlers
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, lambda: asyncio.create_task(self.stop()))

        # Start socket server for TUI communication
        await self._start_socket_server()

        # Start web server if port specified. A port saved in Config >
        # Operations overrides the --port CLI default -- lets the port be
        # changed from the web UI itself without editing the systemd unit,
        # though it only takes effect on the next restart (can't rebind the
        # listening socket the page you're editing is served from).
        if self._web_port:
            settings = await db.get_settings()
            effective_port = settings.web_port or self._web_port
            self._web_server = WebServer(port=effective_port, notifications=self._notifications, adapter=self.scanner.adapter, scanner=self.scanner)
            await self._web_server.start()
            logger.info(f"Web dashboard available at http://0.0.0.0:{effective_port}")

        # Start Prometheus metrics exporter (requires `pip install bluewatch[metrics]`)
        if self._metrics_port:
            try:
                from .prometheus import MetricsExporter
                self._metrics = MetricsExporter(port=self._metrics_port, version=__version__)
                self._metrics.start()
            except ImportError:
                logger.error("prometheus-client not installed. Install with: pip install bluewatch[metrics]")
                self._metrics = None

        # Start scanning and background loops
        self.running = True
        self._http_session = aiohttp.ClientSession()
        asyncio.create_task(self._absence_check_loop())
        startup_watchdog.cancel()
        self._last_scan_cycle = time.monotonic()
        asyncio.create_task(self._systemd_watchdog_loop())
        if self._metrics:
            asyncio.create_task(self._metrics_update_loop())
        asyncio.create_task(self._heartbeat_loop())
        asyncio.create_task(self._storage_prune_loop())
        await self.scanner.start_continuous_ble()
        asyncio.create_task(self._ble_continuous_manager())
        asyncio.create_task(self._esp32_scanner_manager())
        asyncio.create_task(self._esp32_ingest_loop())
        asyncio.create_task(self._ears_ingest_loop())
        asyncio.create_task(self._mdns_ingest_loop())
        asyncio.create_task(self._rtl433_ingest_loop())
        asyncio.create_task(self._sites_loop())
        asyncio.create_task(self._crowd_loop())
        asyncio.create_task(self._mesh_log_loop())
        if self._wifi_iface or self._wifi_pcap:
            asyncio.create_task(self._wifi_loop())
        asyncio.create_task(self._stats_overview_loop())
        asyncio.create_task(self._auto_type_backfill_loop())
        asyncio.create_task(self._hourly_seen_backfill_loop())
        asyncio.create_task(self._auto_export_loop())
        asyncio.create_task(self._type_alert_loop())
        await self._scan_loop()

    async def _ble_continuous_manager(self) -> None:
        """Keeps continuous BLE scanning paused for as long as a Scan
        Unit poll is active, resuming it as soon as the poll clears --
        checked frequently so the pause/resume reacts quickly rather
        than waiting for the next scan-loop cycle boundary."""
        paused_for_scan_unit = False
        while self.running:
            want_paused = active_scan.SCAN_IN_PROGRESS.is_set()
            if want_paused and not paused_for_scan_unit:
                await self.scanner.stop_continuous_ble()
                paused_for_scan_unit = True
            elif not want_paused and paused_for_scan_unit:
                await self.scanner.start_continuous_ble()
                paused_for_scan_unit = False
            await asyncio.sleep(0.5)

    async def _startup_watchdog_loop(self) -> None:
        """Ping the watchdog unconditionally until start() hands over to
        _systemd_watchdog_loop. Slow startup is not a hang."""
        while True:
            _sd_notify("WATCHDOG=1")
            await asyncio.sleep(15)

    async def _systemd_watchdog_loop(self) -> None:
        """Pings systemd's watchdog (WatchdogSec in bluewatch.service)
        only while _scan_loop is actually still cycling -- if the BLE
        stack wedges on a D-Bus call that never raises or times out (so
        neither an exception nor a process exit ever happens), this
        simply stops pinging, and systemd kills and restarts the unit
        once WatchdogSec elapses instead of leaving a hung process
        serving a stale dashboard indefinitely. A no-op if the service
        isn't running under systemd (NOTIFY_SOCKET unset) or has no
        WatchdogSec configured."""
        interval = 15
        while self.running:
            # A busy Pi 3 can take well over a minute for one scan cycle, so the
            # limit is generous: a real hang is still caught within ~3 minutes.
            if time.monotonic() - self._last_scan_cycle < interval * 8:
                _sd_notify("WATCHDOG=1")
            await asyncio.sleep(interval)

    async def _esp32_scanner_manager(self) -> None:
        """Starts, stops, or reconfigures the optional ESP32-S3 second BLE
        radio to match the operator's Config setting -- checked
        periodically so a toggle or host-address change in /config takes
        effect without a daemon restart."""
        while self.running:
            try:
                enabled, host = await db.get_esp32_scanner_settings()
                current = (enabled, host)
                if current != self._esp32_config:
                    if self._esp32_scanner is not None:
                        await self._esp32_scanner.stop()
                        self._esp32_scanner = None
                        active_scan.set_esp32_scanner(None)
                    if enabled:
                        self._esp32_scanner = ESP32Scanner(host=host, vendor_lookup=self.scanner._get_vendor)
                        self._esp32_scanner.start()
                        active_scan.set_esp32_scanner(self._esp32_scanner)
                    self._esp32_config = current
            except Exception as e:
                logger.warning(f"ESP32 scanner manager error: {e}")
            await asyncio.sleep(5)

    async def _esp32_ingest_loop(self) -> None:
        """Upserts whatever the ESP32 second radio has heard, on its own
        cadence -- deliberately NOT gated by active_scan.SCAN_IN_PROGRESS
        like _scan_loop is. That gate exists so the built-in adapter is
        freed up for an operator-triggered Scan Unit poll (BlueZ only
        allows one connect/discover at a time on it); the ESP32 is a
        separate USB radio that never contends for it, so pausing this
        loop too would just silently drop everything it heard for as
        long as the poll takes with no benefit."""
        while self.running:
            try:
                if self._esp32_scanner is not None and self._esp32_scanner.connected:
                    devices = await self._esp32_scanner.snapshot()
                    await self._ingest_scanned(devices)
            except Exception as e:
                logger.error(f"ESP32 ingest error: {e}")
            await asyncio.sleep(SCAN_INTERVAL)

    async def _ingest_scanned(self, devices) -> dict:
        """Upsert devices heard by a second radio (ESP32 node, remote ears)
        through the same path as the built-in scanner: database, live SSE
        push, notifications and the WiGLE vendor fallback. Returns
        {mac: (device, is_new)}."""
        wigle_candidates = []
        stored: dict = {}
        for device in devices:
            vendor = device.vendor
            if vendor is None:
                try:
                    vendor = await self.scanner._get_vendor(device.mac)
                except Exception:
                    vendor = None
            db_device, is_new = await db.upsert_device(
                mac=device.mac,
                vendor=vendor,
                friendly_name=device.name,
                rssi=device.rssi,
                service_uuids=device.service_uuids,
                bt_type=device.bt_type,
                device_class=device.device_class,
                manufacturer_data=device.manufacturer_data,
                service_data=device.service_data,
                appearance=device.appearance,
            )
            if self._web_server is not None:
                try:
                    await self._web_server.broadcast_sighting(_device_to_json(db_device))
                except Exception as e:
                    logger.debug(f"Live-event broadcast failed: {e}")
            await self._notifications.on_device_seen(db_device, is_new)
            stored[db_device.mac] = (db_device, is_new)
            if not db_device.vendor and not is_randomized_mac(db_device.mac):
                wigle_candidates.append(db_device.mac)
        await self._try_wigle_lookups(wigle_candidates)
        if devices:
            await self._notify_clients({"event": "scan_complete", "count": len(devices)})
        return stored

    async def _sites_loop(self) -> None:
        """Sites (sites.py): poll the other BlueWatch sites listed in Config."""
        from . import sites

        async def get_sites():
            return sites.load_sites(await db.get_raw_setting("sites"))

        await sites.poll_loop(get_sites, lambda: self.running)

    async def _perimeter(self, device, ear_id: int, is_new: bool) -> None:
        """Perimeter watch (perimeter.py): which zone heard the device, and
        an alert when something comes in from the edge."""
        from . import perimeter
        if not perimeter.WATCH.active or device is None or device.ignored:
            return
        events = perimeter.WATCH.heard(device.mac, ear_id, is_new=is_new,
                                       known=bool(device.group_id is not None or device.watched),
                                       label=device.friendly_name or device.vendor or "")
        for ev in events:
            await self._notifications.on_perimeter(ev)

    async def _mesh_log_loop(self) -> None:
        """Mesh log (meshlog.py): reads public-channel messages from the
        operator's own Meshtastic/MeshCore node when one is set on the Mesh
        page, and prunes old ones once an hour. Set BLUEWATCH_MESHLOG=0 to
        turn it off completely."""
        if os.environ.get("BLUEWATCH_MESHLOG", "1") == "0":
            logger.info("Mesh log disabled by BLUEWATCH_MESHLOG=0")
            return

        async def targets():
            t = await db.get_mesh_settings()
            t["radio_commands"] = await db._mesh_radio_commands()
            try:   # airtime per packet for the Mesh 2 health numbers
                from . import meshpackets, meshtx
                meshpackets.LOG.radio = meshtx.radio_settings(await db.get_mesh_config())
            except Exception:
                pass
            return t

        async def prune():
            while self.running:
                try:
                    keep = (await db.get_mesh_settings())["keep_days"]
                    removed = await db.prune_mesh_messages(keep)
                    if removed:
                        logger.info(f"Mesh log: removed {removed} old messages")
                    if await db.prune_mesh_nodes(keep):
                        meshnodes.BOOK.nodes.clear()
                        meshnodes.BOOK.load(await db.get_mesh_nodes())
                except Exception as e:
                    logger.debug(f"Mesh log prune: {e}")
                await asyncio.sleep(3600)

        async def save_nodes():
            # Node list (meshnodes.py): changed rows to the database every 30 s.
            while True:
                await asyncio.sleep(30)
                try:
                    await db.save_mesh_nodes(meshnodes.BOOK.take_dirty())
                    await db.save_mesh_activity(*meshnodes.BOOK.take_activity())
                    await db.save_mesh_links(meshnodes.BOOK.take_links())
                    await db.save_mesh_telemetry(meshnodes.BOOK.take_telemetry())
                    await db.save_mesh_positions(meshnodes.BOOK.take_positions())
                except Exception as e:
                    logger.debug(f"Mesh nodes save: {e}")
                try:
                    events = meshnodes.BOOK.take_events()
                    if events:
                        wanted = {k: (await db.get_raw_setting(f"mesh_alert_{k}")) == "1" for k in ("new", "back")}
                        for kind_, row in events:
                            if wanted.get(kind_):
                                await self._notifications.on_mesh_node(kind_, row)
                except Exception as e:
                    logger.debug(f"Mesh node alerts: {e}")

        try:
            meshnodes.BOOK.load(await db.get_mesh_nodes())
            meshnodes.BOOK.load_links(await db.get_mesh_links())
        except Exception as e:
            logger.debug(f"Mesh nodes load: {e}")
        async def store(msg):
            row_id = await db.add_mesh_message(msg)
            try:
                if (await db.get_raw_setting("mesh_alert_msg")) == "1":
                    asyncio.create_task(self._notifications.on_mesh_message(msg))   # never hold up the log
            except Exception as e:
                logger.debug(f"Mesh message alert: {e}")
            return row_id

        pruner = asyncio.create_task(prune())
        saver = asyncio.create_task(save_nodes())
        try:
            await meshlog.MeshLogManager(targets, store, self._store_lorawan_hit,
                                         on_repeat=db.count_mesh_repeat).run(lambda: self.running)
        finally:
            pruner.cancel()
            saver.cancel()
            try:
                await db.save_mesh_nodes(meshnodes.BOOK.take_dirty())
                await db.save_mesh_activity(*meshnodes.BOOK.take_activity())
                await db.save_mesh_links(meshnodes.BOOK.take_links())
                await db.save_mesh_telemetry(meshnodes.BOOK.take_telemetry())
                await db.save_mesh_positions(meshnodes.BOOK.take_positions())
            except Exception:
                pass

    async def _crowd_loop(self) -> None:
        """Fills crowd_buckets with each finished bucket, for every bucket
        length the Crowd page offers (crowd.py). On a fresh install it first
        works back through the sightings still on disk (up to a week), a
        batch at a time, so the page has history at once without loading a
        Pi 3."""
        await asyncio.sleep(30)
        while self.running:
            behind = False
            for minutes in crowd.BUCKET_CHOICES:
                step = timedelta(minutes=minutes)

                def floor(t: datetime) -> datetime:
                    return t.replace(minute=t.minute - t.minute % minutes, second=0, microsecond=0)

                try:
                    now = datetime.now()
                    current = floor(now)
                    last = await db.get_last_crowd_bucket(minutes)
                    if last:
                        start = datetime.fromisoformat(last) + step
                    else:
                        oldest = await db.get_oldest_sighting_time()
                        start = floor(max(oldest, now - timedelta(days=7))) if oldest else current
                    start = max(start, floor(now - timedelta(days=7)))
                    done = 0
                    while start < current and done < 60 and self.running:
                        rows = await db.get_crowd_rows(start, start + step)
                        await db.save_crowd_bucket(minutes, start, crowd.estimate(rows))
                        start += step
                        done += 1
                        await asyncio.sleep(0.05)
                    behind = behind or start < current
                except Exception as e:
                    logger.warning(f"Crowd count ({minutes} min) failed: {e}")
            await asyncio.sleep(2 if behind else 20)

    WIFI_FLUSH_SECONDS = 5

    async def _wifi_loop(self) -> None:
        """Wi-Fi ears (wifi_sniffer.py): only matches are stored, as devices
        with bt_type "wifi"; attacks that are not a device become alerts.
        Restarts the capture after an error, the way the other radios do."""
        status = wifi_sniffer.STATUS
        status.update(enabled=True, source=self._wifi_pcap or self._wifi_iface)
        trusted = self._load_trusted_networks()
        watch = wifi.WifiWatch(trusted=trusted)
        last_trusted_sync = 0.0
        while self.running:
            pending: dict[str, wifi.Hit] = {}
            last_flush = time.monotonic()
            try:
                status.update(state="starting", error=None)
                if self._wifi_pcap:
                    source = wifi_sniffer.frames_from_pcap(self._wifi_pcap)
                else:
                    source = wifi_sniffer.frames_from_iface(self._wifi_iface, wifi_sniffer.channels_from_env())
                async for item in source:
                    ts, frame = item if self._wifi_pcap else (time.monotonic(), item)
                    status["state"] = "listening"
                    if time.monotonic() - last_trusted_sync >= 60:
                        last_trusted_sync = time.monotonic()
                        await self._sync_trusted_networks(trusted)
                        try:
                            from .watchnames import compile_names
                            watch.watch_names = compile_names((await db.get_settings()).watch_names)
                        except Exception as e:
                            logger.debug(f"Wi-Fi: watch names: {e}")
                    hit, event = watch.feed(frame, ts)
                    if hit is not None:
                        pending[hit.mac] = hit
                        livesignal.LIVE.note(hit.mac, hit.rssi, "wifi")
                    if event is not None:
                        wifi_sniffer.note_event(event)
                        await self._notifications.on_wifi_event(event)
                    status.update(frames=watch.frames, beacons=watch.beacons, deauths=watch.deauths)
                    if pending and time.monotonic() - last_flush >= self.WIFI_FLUSH_SECONDS:
                        await self._store_wifi_hits(pending)
                        pending, last_flush = {}, time.monotonic()
                await self._store_wifi_hits(pending)
                if self._wifi_pcap:
                    status["state"] = "replay finished"
                    logger.info(f"Wi-Fi: replay of {self._wifi_pcap} finished ({watch.frames} frames)")
                    return
            except asyncio.CancelledError:
                raise
            except Exception as e:
                status.update(state="error", error=str(e))
                logger.warning(f"Wi-Fi: {e}; retrying in 60s")
                if self._wifi_pcap:
                    return
            await asyncio.sleep(60)

    TRUSTED_NETWORKS_PATH = DATA_DIR / "trusted_networks.json"

    def _load_trusted_networks(self) -> "wifi.TrustedNetworks":
        try:
            book = json.loads(self.TRUSTED_NETWORKS_PATH.read_text())
        except (OSError, ValueError):
            book = {}
        return wifi.TrustedNetworks(book)

    async def _sync_trusted_networks(self, trusted: "wifi.TrustedNetworks") -> None:
        """Follow the trusted names in settings and save what was learned."""
        try:
            settings = await db.get_settings()
            trusted.sync((settings.trusted_ssids or "").splitlines(), settings.trusted_learn_days, time.time())
            wifi_sniffer.STATUS["trusted"] = trusted.status(time.time())
            if trusted.dirty:
                tmp = self.TRUSTED_NETWORKS_PATH.with_suffix(".tmp")
                tmp.write_text(json.dumps(trusted.book))
                tmp.replace(self.TRUSTED_NETWORKS_PATH)
                trusted.dirty = False
        except Exception as e:
            logger.debug(f"Trusted networks sync failed: {e}")

    async def _store_lorawan_hit(self, hit) -> None:
        """A LoRaWAN operator heard by a LoRa sniffer (lorawan.py): one device
        per operator, keyed by its NetID, radio "lora"."""
        from . import lorawan
        db_device, is_new = await db.upsert_device(
            mac=hit.key, vendor=hit.state.get("operator"), friendly_name=hit.name, rssi=hit.rssi,
            service_uuids=[lorawan.TAG], bt_type="lora", rf_state=hit.state,
        )
        if self._web_server is not None:
            try:
                await self._web_server.broadcast_sighting(_device_to_json(db_device))
            except Exception as e:
                logger.debug(f"Live-event broadcast failed: {e}")
        await self._notifications.on_device_seen(db_device, is_new)

    async def _store_wifi_hits(self, hits: dict) -> None:
        for hit in hits.values():
            try:
                vendor = await self.scanner._get_vendor(hit.mac)
            except Exception:
                vendor = None
            db_device, is_new = await db.upsert_device(
                mac=hit.mac, vendor=vendor, friendly_name=hit.name, rssi=hit.rssi,
                service_uuids=hit.tags, bt_type="wifi", service_data=hit.service_data,
                rf_state=hit.state,
            )
            wifi_sniffer.STATUS["hits"] += 1
            if self._web_server is not None:
                try:
                    await self._web_server.broadcast_sighting(_device_to_json(db_device))
                except Exception as e:
                    logger.debug(f"Live-event broadcast failed: {e}")
            await self._notifications.on_device_seen(db_device, is_new)

    async def _ears_ingest_loop(self) -> None:
        """Drains what remote ears (ears.py) have posted since the last pass.
        Runs every EARS_FLUSH_SECONDS rather than SCAN_INTERVAL so a device
        walking from room to room shows up promptly, and only ever writes
        what was actually heard since the previous pass -- nothing is
        replayed from a cache, so a device that has left stops being seen."""
        last_prune = 0.0
        last_zones = 0.0
        learned, learned_at = "", 0.0
        while self.running:
            await asyncio.sleep(EARS_FLUSH_SECONDS)
            try:
                devices, rows = ears.HUB.drain()
                if devices:
                    # An ear's signal says how close the device is to that
                    # ear, not to BlueWatch: it goes to ear_heard ("Heard
                    # by") only, so radar, zones, RSSI charts and Crowd keep
                    # measuring from BlueWatch's own radio.
                    for device in devices:
                        device.rssi = None
                    stored = await self._ingest_scanned(devices)
                    for mac, ear_id, *_ in rows:
                        dev, is_new = stored.get(mac, (None, False))
                        await self._perimeter(dev, ear_id, is_new)
                await db.record_ear_heard(rows)
                if time.monotonic() - last_zones > 60:
                    last_zones = time.monotonic()
                    from . import perimeter
                    quiet = await db.get_raw_setting("perimeter_quiet") or "auto"
                    if quiet == "auto":
                        if time.monotonic() - learned_at > 6 * 3600 or not learned:
                            learned = perimeter.learn_quiet(await db.get_hourly_profile())
                            learned_at = time.monotonic()
                        quiet = learned
                    perimeter.WATCH.set_zones(await db.list_ears(), await db.get_raw_setting("perimeter_main_zone"), quiet)
                if time.monotonic() - last_prune > 6 * 3600:
                    last_prune = time.monotonic()
                    await db.prune_ear_heard()
            except Exception as e:
                logger.error(f"Remote ears ingest error: {e}")

    async def _auto_type_backfill_loop(self) -> None:
        """One-time background job: store the automatic type for devices that
        have none yet (so the Hide classified filter and the type counts see
        it). Small batches with pauses so scanning and the web UI keep up on a
        Raspberry Pi; ends when nothing is left."""
        await asyncio.sleep(20)
        try:
            # New classification rules: recompute the stored automatic types in
            # place (small batches, types are never blanked while it runs).
            if await db.get_raw_setting("classifier_version") != str(CLASSIFIER_VERSION):
                logger.info("Classification rules changed: recomputing automatic types in the background")
                after, changed = 0, 0
                while self.running:
                    after, n, c = await db.recompute_auto_types(after, limit=200)
                    changed += c
                    if n == 0:
                        break
                    await asyncio.sleep(1)
                else:
                    return
                await db.set_setting("classifier_version", str(CLASSIFIER_VERSION))
                logger.info(f"Recomputed automatic types, {changed} devices changed")
        except Exception as e:
            logger.warning(f"Could not recompute automatic types: {e}")
        done = 0
        while self.running:
            try:
                n = await db.backfill_auto_types(limit=200)
            except Exception as e:
                logger.warning(f"Auto-type backfill failed: {e}")
                return
            if n == 0:
                break
            done += n
            await asyncio.sleep(2)
        if done:
            logger.info(f"Stored the automatic type for {done} devices")

    async def _hourly_seen_backfill_loop(self) -> None:
        """One-time background job: fill the hourly rollup from existing
        sightings, a few days at a time so writes are never blocked long."""
        if await db.hourly_seen_ready():
            return
        await asyncio.sleep(45)
        while self.running:
            try:
                if await db.backfill_hourly_seen(max_days=2):
                    logger.info("Hourly rollup filled from existing sightings")
                    await db.get_stats_overview(force=True)
                    return
            except Exception as e:
                logger.warning(f"Hourly rollup backfill failed: {e}")
                return
            await asyncio.sleep(3)

    async def _auto_export_loop(self) -> None:
        """Once a day (at night), when enabled in Config > Export: write
        observations older than N days to CSV files and remove them from the
        database. See archive.py."""
        await asyncio.sleep(120)
        while self.running:
            try:
                if await db.get_raw_setting("auto_export_enabled", "0") == "1":
                    days = max(1, int(await db.get_raw_setting("auto_export_days", "14")))
                    last = await db.get_raw_setting("auto_export_last_run")
                    hours_since = 999.0
                    if last:
                        hours_since = (datetime.now() - datetime.fromisoformat(last)).total_seconds() / 3600
                    if hours_since >= 20 and datetime.now().hour >= 3:
                        result = await archive.run_export(days)
                        if result.get("ok") and result.get("days"):
                            logger.info(
                                f"Automatic export: {result['rows']} sightings from "
                                f"{result['days']} day(s) written to CSV and removed"
                            )
            except Exception as e:
                logger.warning(f"Automatic export loop error: {e}")
            await asyncio.sleep(1800)

    async def _type_alert_loop(self) -> None:
        """Turns sightings of alert-type devices (drone, Flipper, camera ...) into
        sticky dashboard alerts that stay until dismissed."""
        await asyncio.sleep(15)
        ticks = 0
        while self.running:
            try:
                if ticks % 12 == 0:
                    db.EXCLUDE.load(await db.get_raw_setting("exclude_list"))
                settings = await db.get_settings()
                types = tuple(settings.type_alert_types)
                if settings.drone_alert_enabled and "drone" not in types:
                    types += ("drone",)
                await db.record_type_alerts(types, settings.watched_return_minutes,
                                            min_confidence=settings.min_alert_confidence)
                ticks += 1
                if ticks % 720 == 0:  # about hourly
                    await db.cleanup_type_alerts()
            except Exception as e:
                logger.warning(f"Type alert update failed: {e}")
            await asyncio.sleep(5)

    async def _stats_overview_loop(self) -> None:
        """Keeps the statistics graphs' data fresh in the background (the query
        takes seconds on a Raspberry Pi), so the page never waits for it."""
        await asyncio.sleep(30)  # let startup settle first
        while self.running:
            try:
                await db.get_stats_overview(force=True)
            except Exception as e:
                logger.warning(f"Statistics refresh failed: {e}")
            await asyncio.sleep(300)

    # How often devices announcing themselves on the LAN (mDNS) are re-checked.
    _MDNS_INTERVAL = 60

    async def _mdns_ingest_loop(self) -> None:
        """Adds devices found on the local network via mDNS (printers, TVs,
        speakers, computers ...) alongside the Bluetooth ones. They have no
        Bluetooth address, so they are keyed by their mDNS hostname. Not
        gated by active_scan.SCAN_IN_PROGRESS: it only uses the network,
        never the Bluetooth adapter. Set BLUEWATCH_MDNS=0 to turn it off."""
        if os.environ.get("BLUEWATCH_MDNS", "1") == "0":
            logger.info("LAN (mDNS) discovery disabled by BLUEWATCH_MDNS=0")
            return
        scanner = MdnsScanner()
        if not await scanner.start():
            return
        logger.info("LAN (mDNS) discovery started")
        try:
            while self.running:
                try:
                    for device in await scanner.scan():
                        db_device, is_new = await db.upsert_device(
                            mac=device.key,
                            friendly_name=device.label,
                            service_uuids=device.services,
                            bt_type="lan",
                        )
                        if self._web_server is not None:
                            try:
                                await self._web_server.broadcast_sighting(_device_to_json(db_device))
                            except Exception as e:
                                logger.debug(f"Live-event broadcast failed: {e}")
                        await self._notifications.on_device_seen(db_device, is_new)
                except Exception as e:
                    logger.error(f"mDNS ingest error: {e}")
                await asyncio.sleep(self._MDNS_INTERVAL)
        finally:
            await scanner.stop()

    _RTL433_INTERVAL = 5

    # Pure protocol plumbing, not a sensor reading -- left out of the stored
    # rf_state snapshot so what's shown is temperature/humidity/battery/
    # channel/etc, not rtl_433's own bookkeeping fields.
    _RTL433_METADATA_KEYS = frozenset({"time", "model", "id", "mic", "protocol"})

    async def _rtl433_ingest_loop(self) -> None:
        """Adds devices found on 433/868 MHz via rtl_433 and an RTL-SDR
        dongle (TPMS, weather stations, remotes, doorbells...) alongside
        the Bluetooth and LAN ones -- receive only, entirely optional
        hardware. Started/stopped/restarted to match the operator's Config
        setting (checked periodically), same idea as the ESP32 scanner
        manager. If no RTL-SDR/rtl_433 is present, starting is a no-op that
        logs one line and retries later rather than erroring. Set
        BLUEWATCH_RTL433=0 to force it off regardless of the Config setting."""
        if os.environ.get("BLUEWATCH_RTL433", "1") == "0":
            logger.info("Sub-GHz (rtl_433) discovery disabled by BLUEWATCH_RTL433=0")
            return
        from . import sdr
        # One rtl_433 per SDR with an rtl_433 role (sdr.py). Keyed by the
        # SDR's key; "default" when no SDR can be listed (not Linux), which
        # keeps the old single-dongle setup.
        scanners: dict[str, tuple[tuple, Rtl433Scanner]] = {}
        retry_at: dict[str, float] = {}
        try:
            rfband.BAND.load_history(
                await db.get_rf_band_history(datetime.now() - timedelta(hours=rfband.HISTORY_HOURS)), datetime.now())
        except Exception as e:
            logger.debug(f"Band monitor history not loaded: {e}")
        try:
            n = await db.backfill_rf_readings()
            if n:
                logger.info(f"Weather stations: {n} readings taken over from the RF log")
        except Exception as e:
            logger.debug(f"Weather-station backfill: {e}")
        try:
            n = await db.backfill_rf_hits()
            if n:
                logger.info(f"RF day ring: {n} entries taken over from the RF log")
        except Exception as e:
            logger.debug(f"RF day ring backfill: {e}")
        last_band_settings = 0.0
        last_plan = 0.0
        while self.running:
            if time.monotonic() - last_band_settings >= 60:
                last_band_settings = time.monotonic()
                try:
                    settings = await db.get_settings()
                    rfband.BAND.threshold_db = settings.rf_jam_threshold_db
                    rfband.BAND.min_minutes = settings.rf_jam_minutes
                except Exception as e:
                    logger.debug(f"Band monitor settings: {e}")
            if time.monotonic() - last_plan >= 30 or (sdr.HOLD_UNTIL > time.monotonic() and scanners):
                last_plan = time.monotonic()
                try:
                    enabled, frequencies = await db.get_rtl433_settings()
                    meters = await db.get_rtl433_meters()
                    roles = sdr.load_roles(await db.get_raw_setting("sdr_roles"))
                except Exception as e:
                    logger.warning(f"Could not read rtl_433 settings: {e}")
                    enabled, frequencies, meters, roles = True, None, "off", {}
                freq_list = [f.strip() for f in frequencies.split(",") if f.strip()] if frequencies else None
                devices = sdr.discover()
                wanted_rtl: dict[str, tuple] = {}
                if not devices:
                    if enabled:
                        wanted_rtl["default"] = (None, tuple(freq_list or ()), meters, True)
                else:
                    band_taken = False
                    for dev, role in sdr.plan(devices, roles):
                        sdr.STATUS[dev.key] = {**dev.as_dict(), "role": role, **{k: v for k, v in sdr.STATUS.get(dev.key, {}).items() if k in ("state", "error")}}
                        if role == "rtl433" and enabled:
                            wanted_rtl[dev.key] = (dev.rtl433_device_arg(), tuple(freq_list or ()), meters, not band_taken)
                            band_taken = True
                        elif role == "rtl433-868":
                            wanted_rtl[dev.key] = (dev.rtl433_device_arg(), tuple(sdr.FREQS_868), "off", not band_taken)
                            band_taken = True
                        else:
                            sdr.STATUS[dev.key]["state"] = "off"
                    for key in [k for k in sdr.STATUS if k not in {d.key for d in devices}]:
                        del sdr.STATUS[key]
                if time.monotonic() < sdr.HOLD_UNTIL:
                    wanted_rtl = {}      # a radio's serial is being written (sdr.write_serial)
                for key in [k for k in scanners if scanners[k][0] != wanted_rtl.get(k)]:
                    await scanners.pop(key)[1].stop()
                sdr.RTL_OPEN = len(scanners)
                for key, conf in wanted_rtl.items():
                    if key in scanners or time.monotonic() < retry_at.get(key, 0):
                        continue
                    dev_arg, freqs, mtr, band = conf
                    scanner = Rtl433Scanner(device_arg=dev_arg, band_monitor=band, name="" if key == "default" else key)
                    if await scanner.start(frequencies=list(freqs) or None, meters=mtr):
                        scanners[key] = (conf, scanner)
                        sdr.RTL_OPEN = len(scanners)
                        sdr.STATUS.setdefault(key, {}).update(state="running", error=None)
                    else:
                        retry_at[key] = time.monotonic() + 120
                        sdr.STATUS.setdefault(key, {}).update(state="not started", error="rtl_433 could not open the radio")

            for key, (_, scanner) in list(scanners.items()):
                try:
                    for device in await scanner.scan():
                        await self._store_rtl433_device(device)
                except Exception as e:
                    logger.error(f"rtl_433 ingest error ({key}): {e}")
            await self._store_band_monitor()
            await asyncio.sleep(self._RTL433_INTERVAL if scanners else 30)
        for _, scanner in scanners.values():
            await scanner.stop()

    async def _store_rtl433_device(self, device) -> None:
        livesignal.LIVE.note(device.key, device.rssi, "rf")
        try:
            await db.log_rf_event(model=device.model, device_key=device.key, rssi=device.rssi, raw=device.raw)
        except Exception as e:
            logger.debug(f"rf_log insert failed: {e}")
        if device.key:
            cat = rfactivity.category(device.model, device.raw)
            try:
                await db.save_rf_hit(device.key, cat, rfactivity.info(cat, device.raw))
            except Exception as e:
                logger.debug(f"RF day ring entry not saved: {e}")
        values = rfstations.stored_values(device.raw)
        if device.key and rfstations.is_station(device.model, values):
            try:
                await db.save_rf_reading(device.key, values, device.rssi)
            except Exception as e:
                logger.debug(f"Weather-station reading not saved: {e}")
        rf_state = {k: v for k, v in device.raw.items() if k not in self._RTL433_METADATA_KEYS} or None
        db_device, is_new = await db.upsert_device(
            mac=device.key,
            friendly_name=device.label,
            rssi=int(device.rssi) if device.rssi is not None else None,
            bt_type="rf",
            rf_state=rf_state,
        )
        if self._web_server is not None:
            try:
                await self._web_server.broadcast_sighting(_device_to_json(db_device))
            except Exception as e:
                logger.debug(f"Live-event broadcast failed: {e}")
        await self._notifications.on_device_seen(db_device, is_new)

    async def _store_band_monitor(self) -> None:
        """Store finished band-monitor buckets and jamming periods, and
        alert when one opens."""
        try:
            await db.save_rf_band_rows(rfband.BAND.take_rows())
            for event in rfband.BAND.take_events():
                data = event.as_dict()
                await db.save_rf_band_event(data)
                if event.ended is None and not event.alerted:
                    event.alerted = True
                    logger.warning(f"Band monitor: {data['freq']} MHz noise floor {data['delta']:+.1f} dB over normal")
                    await self._notifications.on_rf_jam(data)
        except Exception as e:
            logger.debug(f"Band monitor store failed: {e}")

    async def stop(self) -> None:
        """Stop the daemon."""
        logger.info("Stopping bluewatch daemon...")
        self.running = False

        # Close all client connections
        for writer in self.clients:
            writer.close()
            await writer.wait_closed()

        # Close socket server
        if self._server:
            self._server.close()
            await self._server.wait_closed()

        # Stop web server
        if self._web_server:
            await self._web_server.stop()

        # Stop notifications
        await self._notifications.stop()

        # Stop continuous BLE scanning
        await self.scanner.stop_continuous_ble()

        # Stop the optional ESP32 second scanner, if running
        if self._esp32_scanner is not None:
            await self._esp32_scanner.stop()
            self._esp32_scanner = None
            active_scan.set_esp32_scanner(None)

        # Close HTTP session
        if self._http_session:
            await self._http_session.close()

        # Remove socket file
        if SOCKET_PATH.exists():
            SOCKET_PATH.unlink()

        logger.info("Daemon stopped")

    async def _start_socket_server(self) -> None:
        """Start Unix socket server for TUI clients."""
        # Remove stale socket
        if SOCKET_PATH.exists():
            SOCKET_PATH.unlink()

        self._server = await asyncio.start_unix_server(
            self._handle_client,
            path=str(SOCKET_PATH)
        )
        # Make socket accessible
        os.chmod(SOCKET_PATH, 0o666)
        logger.info(f"Socket server listening at {SOCKET_PATH}")

    async def _handle_client(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter
    ) -> None:
        """Handle a TUI client connection."""
        self.clients.append(writer)
        logger.info("TUI client connected")

        try:
            while self.running:
                data = await reader.readline()
                if not data:
                    break

                try:
                    request = json.loads(data.decode())
                    response = await self._handle_request(request)
                    writer.write(json.dumps(timefmt.stamp(response)).encode() + b"\n")
                    await writer.drain()
                except json.JSONDecodeError:
                    logger.warning("Invalid JSON from client")
                except Exception as e:
                    logger.error(f"Error handling request: {e}")

        except asyncio.CancelledError:
            pass
        finally:
            self.clients.remove(writer)
            writer.close()
            await writer.wait_closed()
            logger.info("TUI client disconnected")

    async def _handle_request(self, request: dict) -> dict:
        """Handle a request from a TUI client."""
        cmd = request.get("cmd")

        if cmd == "list":
            include_ignored = request.get("include_ignored", True)
            devices = await db.get_all_devices(include_ignored)

            # Auto-classify devices that don't have a type
            from .classifier import classify_device
            device_list = []
            for d in devices:
                device_type = d.device_type
                if not device_type:
                    device_type = classify_device(d.vendor, d.friendly_name, d.service_uuids, d.device_class, d.manufacturer_data, appearance=d.appearance, service_data=d.service_data, mac=d.mac)
                    # Store the auto-classified type
                    if device_type != "unknown":
                        await db.set_device_type(d.mac, device_type)

                device_list.append({
                    "mac": d.mac,
                    "vendor": d.vendor,
                    "friendly_name": d.friendly_name,
                    "device_type": device_type,
                    "ignored": d.ignored,
                    "first_seen": (d.first_seen.isoformat()) if d.first_seen else None,
                    "last_seen": (d.last_seen.isoformat()) if d.last_seen else None,
                    "total_sightings": d.total_sightings,
                })

            return {"status": "ok", "devices": device_list}

        elif cmd == "set_name":
            mac = request.get("mac")
            name = request.get("name")
            if mac and name is not None:
                await db.set_friendly_name(mac, name)
                return {"status": "ok"}
            return {"status": "error", "message": "Missing mac or name"}

        elif cmd == "set_ignored":
            mac = request.get("mac")
            ignored = request.get("ignored", False)
            if mac:
                await db.set_ignored(mac, ignored)
                return {"status": "ok"}
            return {"status": "error", "message": "Missing mac"}

        elif cmd == "set_device_type":
            mac = request.get("mac")
            device_type = request.get("device_type")
            if mac and device_type:
                await db.set_device_type(mac, device_type)
                return {"status": "ok"}
            return {"status": "error", "message": "Missing mac or device_type"}

        elif cmd == "get_device_types":
            from .classifier import get_all_types
            types = get_all_types()
            return {
                "status": "ok",
                "types": [{"id": t[0], "icon": t[1], "label": t[2]} for t in types]
            }

        elif cmd == "get_sightings":
            mac = request.get("mac")
            days = request.get("days", 30)
            if mac:
                sightings = await db.get_sightings(mac, days)
                return {
                    "status": "ok",
                    "sightings": [
                        {
                            "timestamp": s.timestamp.isoformat(),
                            "rssi": s.rssi,
                        }
                        for s in sightings
                    ]
                }
            return {"status": "error", "message": "Missing mac"}

        elif cmd == "get_hourly":
            mac = request.get("mac")
            days = request.get("days", 30)
            if mac:
                hourly = await db.get_hourly_distribution(mac, days)
                return {"status": "ok", "hourly": hourly}
            return {"status": "error", "message": "Missing mac"}

        elif cmd == "get_daily":
            mac = request.get("mac")
            days = request.get("days", 30)
            if mac:
                daily = await db.get_daily_distribution(mac, days)
                return {"status": "ok", "daily": daily}
            return {"status": "error", "message": "Missing mac"}

        elif cmd == "search":
            mac_filter = request.get("mac")
            start_time = request.get("start_time")
            end_time = request.get("end_time")

            # Parse datetime strings if provided
            from datetime import datetime
            start_dt = timefmt.from_client(start_time) if start_time else None
            end_dt = timefmt.from_client(end_time) if end_time else None

            results = await db.search_devices(mac_filter, start_dt, end_dt)
            return {
                "status": "ok",
                "results": results,
            }

        elif cmd == "status":
            return {
                "status": "ok",
                "running": self.running,
                "clients": len(self.clients),
            }

        elif cmd == "set_notes":
            mac = request.get("mac")
            notes = request.get("notes")
            if mac:
                await db.set_device_notes(mac, notes)
                return {"status": "ok"}
            return {"status": "error", "message": "Missing mac"}

        elif cmd == "get_dwell_time":
            mac = request.get("mac")
            days = request.get("days", 30)
            gap_minutes = request.get("gap_minutes", 15)
            if mac:
                dwell = await db.get_dwell_time(mac, days, gap_minutes)
                return {"status": "ok", "dwell_time": dwell}
            return {"status": "error", "message": "Missing mac"}

        elif cmd == "get_correlated_devices":
            mac = request.get("mac")
            days = request.get("days", 30)
            window_minutes = request.get("window_minutes", 5)
            gap_minutes = request.get("gap_minutes", 15)
            edge_minutes = request.get("edge_minutes")
            if mac:
                correlated = await db.get_correlated_devices(
                    mac, days, window_minutes, gap_minutes, edge_minutes
                )
                return {"status": "ok", "correlated_devices": correlated}
            return {"status": "error", "message": "Missing mac"}

        elif cmd == "get_rotation_candidates":
            mac = request.get("mac")
            days = request.get("days", 7)
            if mac:
                rotation = await db.get_rotation_candidates(mac, days)
                return {"status": "ok", **rotation}
            return {"status": "error", "message": "Missing mac"}

        elif cmd == "get_name_groups":
            include_ignored = request.get("include_ignored", False)
            min_devices = request.get("min_devices", 2)
            groups = await db.get_name_groups(
                min_devices=min_devices, include_ignored=include_ignored
            )
            return {"status": "ok", "name_groups": groups}

        elif cmd == "get_proximity_stats":
            mac = request.get("mac")
            days = request.get("days", 7)
            if mac:
                stats = await db.get_proximity_stats(mac, days)
                return {"status": "ok", "proximity_stats": stats}
            return {"status": "error", "message": "Missing mac"}

        else:
            return {"status": "error", "message": f"Unknown command: {cmd}"}

    async def _scan_loop(self) -> None:
        """Main scanning loop."""
        logger.info(f"Starting scan loop (interval: {SCAN_INTERVAL}s)")

        while self.running:
            # Proves the loop itself is still executing each cycle (paused
            # for a Scan Unit poll counts too) -- consumed by
            # _systemd_watchdog_loop() below to tell "the process exists"
            # apart from "the scan loop is actually alive", since a BLE
            # D-Bus call hanging forever wouldn't raise or exit and so
            # wouldn't trigger Restart=always on its own.
            self._last_scan_cycle = time.monotonic()
            try:
                # An operator-triggered Scan Unit poll gets priority over
                # the background sweep -- skip starting a new passive
                # cycle while one is active rather than competing with it
                # for the adapter (BlueZ only allows one connect/discover
                # at a time on a single-adapter host).
                if active_scan.SCAN_IN_PROGRESS.is_set():
                    await asyncio.sleep(1)
                    continue

                start_ts = time.monotonic()
                devices = await self.scanner.scan()
                duration = time.monotonic() - start_ts

                new_count = 0
                wigle_candidates = []
                for device in devices:
                    db_device, is_new = await db.upsert_device(
                        mac=device.mac,
                        vendor=device.vendor,
                        friendly_name=device.name,
                        rssi=device.rssi,
                        service_uuids=device.service_uuids,
                        bt_type=device.bt_type,
                        device_class=device.device_class,
                        manufacturer_data=device.manufacturer_data,
                        service_data=device.service_data,
                        appearance=device.appearance,
                    )
                    if is_new:
                        new_count += 1

                    # Push to any open dashboard immediately -- see
                    # WebServer.broadcast_sighting's comment. Best-effort:
                    # a bad payload or a dead SSE client must never break
                    # scanning itself.
                    if self._web_server is not None:
                        try:
                            await self._web_server.broadcast_sighting(_device_to_json(db_device))
                        except Exception as e:
                            logger.debug(f"Live-event broadcast failed: {e}")

                    # Trigger notification checks
                    await self._notifications.on_device_seen(db_device, is_new)
                    await self._perimeter(db_device, 0, is_new)

                    # A randomized MAC has no fixed vendor to find and a
                    # WiGLE record for it would belong to a past rotation,
                    # not this device -- only exact/fixed addresses qualify.
                    if not db_device.vendor and not is_randomized_mac(db_device.mac):
                        wigle_candidates.append(db_device.mac)

                await self._try_wigle_lookups(wigle_candidates)

                ble_count = sum(1 for d in devices if d.bt_type == "ble")
                if self.scanner.check_zero_ble_streak(ble_count):
                    await self.scanner.reset_controller_and_restart_scan()

                if self._metrics:
                    classic_count = sum(1 for d in devices if d.bt_type == "classic")
                    self._metrics.on_scan_complete(devices, ble_count, classic_count, duration, new_count)

                # Notify connected clients
                await self._notify_clients({
                    "event": "scan_complete",
                    "count": len(devices),
                })

            except Exception as e:
                logger.error(f"Scan error: {e}")
                if self._metrics:
                    self._metrics.on_scan_error("scan")

            await asyncio.sleep(SCAN_INTERVAL)

    # WiGLE's free tier has a very small daily query quota, so at most this
    # many *new* lookups are spent per scan cycle regardless of how many
    # vendor-less devices showed up in it -- the rest wait for a later cycle.
    _WIGLE_LOOKUPS_PER_CYCLE = 1

    async def _try_wigle_lookups(self, candidate_macs: list[str]) -> None:
        """Spend a small, fixed budget of WiGLE lookups on devices we still
        have no vendor for, skipping anything already checked before."""
        if not candidate_macs:
            return
        credentials = await db.get_wigle_credentials()
        if not credentials:
            return
        api_name, api_token = credentials

        spent = 0
        for mac in candidate_macs:
            if spent >= self._WIGLE_LOOKUPS_PER_CYCLE:
                break
            if await db.get_wigle_cache_entry(mac) is not None:
                continue  # already checked (found or not) -- never re-spend quota on it
            spent += 1
            vendor = await wigle.lookup_vendor(mac, api_name, api_token)
            await db.set_wigle_cache_entry(mac, vendor)
            if vendor:
                await db.set_device_vendor(mac, vendor)
                logger.info(f"WiGLE resolved vendor for {mac}: {vendor}")

    async def _metrics_update_loop(self) -> None:
        """Periodically update database-derived metrics."""
        while self.running:
            try:
                if self._metrics:
                    await self._metrics.update_db_metrics()
            except Exception as e:
                logger.warning(f"Metrics update error: {e}")
            await asyncio.sleep(60)

    async def _absence_check_loop(self) -> None:
        """Periodically check for absent watched devices."""
        while self.running:
            try:
                await self._notifications.check_absent_devices()
            except Exception as e:
                logger.error(f"Absence check error: {e}")
            await asyncio.sleep(60)  # Check every minute

    async def _heartbeat_loop(self) -> None:
        """Periodically POST a heartbeat to the configured URL."""
        while self.running:
            try:
                settings = await db.get_settings()
                url = settings.heartbeat_url
                interval = settings.heartbeat_interval
                if url:
                    device_count = len(await db.get_all_devices(include_ignored=True))
                    payload = {
                        "hostname": platform.node(),
                        "uptime_seconds": int(time.monotonic() - self._start_time),
                        "device_count": device_count,
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                        "version": __version__,
                    }
                    async with self._http_session.post(
                        url,
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=10),
                    ) as resp:
                        if resp.status >= 400:
                            logger.warning(f"Heartbeat returned HTTP {resp.status}")
                    await asyncio.sleep(interval)
                else:
                    await asyncio.sleep(60)  # Re-check for config changes
            except Exception as e:
                logger.warning(f"Heartbeat failed: {e}")
                await asyncio.sleep(60)

    async def _storage_prune_loop(self) -> None:
        """Periodically prune old sightings to free storage."""
        while self.running:
            try:
                settings = await db.get_settings()
                prune_days = settings.prune_days
                min_sightings = settings.prune_min_sightings
                retention_days = settings.device_retention_days
                if retention_days > 0 and await db.get_raw_setting("auto_export_enabled", "0") == "1":
                    # Never forget a device before its sightings are in the CSV.
                    export_days = int(await db.get_raw_setting("auto_export_days", "14") or 14)
                    retention_days = max(retention_days, export_days + 1)
                if retention_days > 0:
                    forgotten = await db.forget_inactive_devices(retention_days)
                    if forgotten:
                        logger.info(f"Forgot {forgotten} devices not seen for {retention_days} days")
                if prune_days > 0:
                    if min_sightings > 0:
                        # Remove whole stale devices (and their sightings) that
                        # were last seen >prune_days ago and seen <min_sightings times.
                        deleted = await db.prune_stale_devices(prune_days, min_sightings)
                        if deleted:
                            logger.info(
                                f"Pruned {deleted} stale devices "
                                f"(older than {prune_days} days, fewer than {min_sightings} sightings)"
                            )
                    elif await db.get_raw_setting("auto_export_enabled", "0") == "1":
                        # Automatic export (Config > Export) already removes old
                        # sightings, but only after writing them to CSV; plain
                        # deletion here would lose them.
                        pass
                    else:
                        # Age-only: trim old sighting rows, keep device records.
                        deleted = await db.cleanup_old_sightings(prune_days)
                        if deleted:
                            logger.info(f"Pruned {deleted} sightings older than {prune_days} days")
                if prune_days > 0 or retention_days > 0:
                    # Pruning frees pages inside the database file but doesn't
                    # shrink it; reclaim the disk space once enough has built up.
                    reclaimed = await db.vacuum_if_fragmented()
                    if reclaimed:
                        logger.info(f"Vacuumed database, reclaimed ~{reclaimed} MB on disk")
                    await asyncio.sleep(3600)  # Once per hour
                else:
                    await asyncio.sleep(300)  # Re-check for config changes
            except Exception as e:
                logger.warning(f"Storage prune error: {e}")
                await asyncio.sleep(300)

    async def _notify_clients(self, event: dict) -> None:
        """Send an event to all connected clients."""
        data = json.dumps(timefmt.stamp(event)).encode() + b"\n"
        for writer in self.clients:
            try:
                writer.write(data)
                await writer.drain()
            except Exception:
                pass  # Client might have disconnected


def main() -> None:
    """Entry point for bluewatch-daemon."""
    parser = argparse.ArgumentParser(
        description="BlueWatch Bluetooth neighborhood monitor daemon"
    )
    parser.add_argument(
        "-a", "--adapter",
        help="Bluetooth adapter for BLE scanning (e.g., hci0)"
    )
    parser.add_argument(
        "--classic-adapter",
        help="Separate adapter for classic Bluetooth scanning (e.g., hci1). "
             "When set to a different adapter, BLE and classic scans run concurrently."
    )
    parser.add_argument(
        "-l", "--list-adapters",
        action="store_true",
        help="List available Bluetooth adapters and exit"
    )
    parser.add_argument(
        "--no-web",
        action="store_true",
        help="Disable web dashboard"
    )
    parser.add_argument(
        "-p", "--port",
        type=int,
        default=WEB_PORT,
        help="Web dashboard port (default: 8080, env: BLUEWATCH_PORT)"
    )
    parser.add_argument(
        "--metrics-port",
        type=int,
        default=None,
        help="Prometheus metrics port (default: disabled, env: BLUEWATCH_METRICS_PORT)"
    )
    parser.add_argument(
        "--wifi-iface",
        help="Wi-Fi adapter to listen on in monitor mode, e.g. wlan1 (env: BLUEWATCH_WIFI_IFACE). "
             "Never the one this machine is online through."
    )
    parser.add_argument(
        "--wifi-pcap",
        help="Replay a radiotap pcap through the Wi-Fi recognition instead (env: BLUEWATCH_WIFI_PCAP)"
    )
    args = parser.parse_args()

    if args.list_adapters:
        adapters = list_adapters()
        if adapters:
            print("Available Bluetooth adapters:")
            for adapter in adapters:
                print(f"  {adapter.name}: {adapter.address} ({adapter.alias})")
        else:
            print("No Bluetooth adapters found")
        return

    web_port = None if args.no_web else args.port
    metrics_port = args.metrics_port or METRICS_PORT
    daemon = BlueWatchDaemon(adapter=args.adapter, classic_adapter=args.classic_adapter, web_port=web_port, metrics_port=metrics_port,
                             wifi_iface=args.wifi_iface, wifi_pcap=args.wifi_pcap)
    try:
        asyncio.run(daemon.start())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
