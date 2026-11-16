"""Bluetooth scanning module using bleak (BLE) and hcitool (classic)."""

import asyncio
import logging
import os
import platform
import re
import subprocess
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

import aiohttp
from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

try:
    from mac_vendor_lookup import AsyncMacLookup, MacLookup, BaseMacLookup
    HAS_MAC_LOOKUP = True
except ImportError:
    HAS_MAC_LOOKUP = False

# Online API for vendor lookup fallback
MACVENDORS_API_URL = "https://api.macvendors.com/"

# maclookup.app's CSV aggregates IEEE's MA-L (24-bit), MA-M (28-bit), MA-S
# (36-bit) and IAB allocations in one file -- meaningfully broader coverage
# than the MA-L-only OUI list mac_vendor_lookup pulls from IEEE directly
# (roughly a third of maclookup.app's ~58k rows are MA-M/MA-S/IAB entries
# that would otherwise show up as an unidentifiable vendor).
MACLOOKUP_CSV_URL = "https://maclookup.app/downloads/csv-database/get-db"

from . import livesignal
from .classifier import is_macos_uuid
from .config import SCAN_DURATION, BLUETOOTH_ADAPTER, CLASSIC_BLUETOOTH_ADAPTER, DATA_DIR

logger = logging.getLogger(__name__)

# Configure mac-vendor-lookup to use BLUEWATCH_DATA_DIR for caching
if HAS_MAC_LOOKUP:
    BaseMacLookup.cache_path = str(DATA_DIR / "mac-vendors.txt")


# Bluetooth device class codes for classification
# See: https://www.bluetooth.com/specifications/assigned-numbers/baseband/
BT_CLASS_MAJOR = {
    0x01: "computer",
    0x02: "phone",
    0x03: "network",  # LAN/Network Access Point
    0x04: "audio",    # Audio/Video
    0x05: "peripheral",  # Keyboard, mouse, etc.
    0x06: "imaging",  # Printer, scanner, camera
    0x07: "wearable",
    0x08: "toy",
    0x09: "health",
}

BT_CLASS_MINOR_AUDIO = {
    0x01: "headset",
    0x02: "handsfree",
    0x04: "microphone",
    0x05: "speaker",
    0x06: "headphones",
    0x07: "portable_audio",
    0x08: "car_audio",
}

BT_CLASS_MINOR_PHONE = {
    0x01: "cellular",
    0x02: "cordless",
    0x03: "smartphone",
}


@dataclass
class BluetoothAdapter:
    """Represents a Bluetooth adapter."""
    name: str  # e.g., "hci0"
    address: str  # MAC address
    alias: str  # Friendly name


@dataclass
class ScannedDevice:
    """A device found during a scan."""
    mac: str
    name: Optional[str]
    rssi: int
    vendor: Optional[str] = None
    service_uuids: list[str] = None  # BLE service UUIDs for fingerprinting
    bt_type: str = "ble"  # "ble" or "classic"
    device_class: Optional[int] = None  # Classic Bluetooth device class
    manufacturer_data: dict = None  # company_id (int) -> raw payload bytes
    service_data: dict = None  # service UUID (str) -> raw payload bytes -- e.g. Fast Pair's 3-byte Model ID under 0xFE2C
    appearance: Optional[int] = None  # GAP Appearance (AD type 0x19) -- a standardized Bluetooth SIG device-category code

    def __post_init__(self):
        if self.service_uuids is None:
            self.service_uuids = []
        if self.manufacturer_data is None:
            self.manufacturer_data = {}
        if self.service_data is None:
            self.service_data = {}


def _extract_appearance(adv_data) -> Optional[int]:
    """Pull the GAP Appearance value (a standardized Bluetooth SIG 16-bit
    device-category code, e.g. "Watch" or "Heart Rate Sensor") out of
    bleak's AdvertisementData. bleak doesn't parse this into a normal
    field -- on the BlueZ backend it's only reachable via the raw D-Bus
    properties dict in `platform_data` (BlueZ's Device1.Appearance
    property), and only present at all if the peripheral chose to
    include AD type 0x19 in its advertisement. Source: noticing
    blesploit's device_type_meta manifest uses exactly this field for a
    generic vendor-independent device-type guess, which BlueWatch wasn't
    using at all."""
    try:
        _, props = adv_data.platform_data
        appearance = props.get("Appearance")
        return int(appearance) if appearance is not None else None
    except (AttributeError, TypeError, ValueError):
        return None


def parse_device_class(device_class: int) -> tuple[str, Optional[str]]:
    """Parse Bluetooth device class into major and minor categories."""
    if device_class is None:
        return "unknown", None

    # Major device class is bits 8-12
    major = (device_class >> 8) & 0x1F
    # Minor device class is bits 2-7
    minor = (device_class >> 2) & 0x3F

    major_type = BT_CLASS_MAJOR.get(major, "unknown")

    minor_type = None
    if major == 0x04:  # Audio
        minor_type = BT_CLASS_MINOR_AUDIO.get(minor)
    elif major == 0x02:  # Phone
        minor_type = BT_CLASS_MINOR_PHONE.get(minor)

    return major_type, minor_type


def list_adapters() -> list[BluetoothAdapter]:
    """List available Bluetooth adapters."""
    adapters = []
    try:
        # Use bluetoothctl to list adapters
        result = subprocess.run(
            ["bluetoothctl", "list"],
            capture_output=True,
            text=True,
            timeout=5
        )
        idx = 0
        for line in result.stdout.strip().split("\n"):
            if line.startswith("Controller"):
                parts = line.split()
                if len(parts) >= 3:
                    address = parts[1]
                    alias = " ".join(parts[2:])
                    # Assume hci naming convention
                    hci_name = f"hci{idx}"
                    idx += 1
                    adapters.append(BluetoothAdapter(
                        name=hci_name,
                        address=address,
                        alias=alias
                    ))
    except FileNotFoundError:
        logger.warning("bluetoothctl not found - install bluez-utils")
    except Exception as e:
        logger.warning(f"Could not list adapters: {e}")
    return adapters


VENDOR_DB_MAX_AGE_DAYS = 7
VENDOR_DB_UPDATE_TIMEOUT = 30

_PROCESS_START = time.monotonic()
_MIN_UPTIME_FOR_EXIT = 180  # 3 min — prevents crash loops after failed recovery
_BACKOFF_SLEEP = 300  # 5 min sleep if restart didn't help
# 30 scan cycles at SCAN_INTERVAL=10s ≈ 5 min -- see check_zero_ble_streak().
_ZERO_BLE_STREAK_LIMIT = 30
# After this many zero-device cycles in a row (~30 s) the Bluetooth controller
# itself is power-cycled once (see reset_controller_and_restart_scan()) --
# far earlier than the 5 min full recovery above. At most once per cooldown.
_ZERO_BLE_RESET_AT = 3
_CONTROLLER_RESET_COOLDOWN = 600
# A continuous Bleak scanner retains the last advertisement for every address
# it has seen. Only publish recent entries so departed devices are not written
# repeatedly with frozen RSSI and an advancing last-seen timestamp.
_BLE_SNAPSHOT_MAX_AGE = 30.0
# The classic (BR/EDR) inquiry needs the shared adapter exclusively, so each
# one stops and restarts the continuous LE scan. On small UART controllers
# (e.g. Raspberry Pi 3) doing that every cycle (60-80 times an hour) wedged
# the controller ("command tx timeout", "Frame reassembly failed"), so it is
# now done at most every this many seconds (0 = every cycle, the old way).
try:
    _CLASSIC_MIN_INTERVAL = int(os.environ.get("BLUEWATCH_CLASSIC_INTERVAL", "600"))
except ValueError:
    _CLASSIC_MIN_INTERVAL = 600

# /soft, not /state -- both are writable but only /soft reliably toggles
# the radio in practice (confirmed repeatedly live: this exact adapter
# has gone soft-blocked and needed recovery several times, and /soft is
# the file that's actually worked every time; /state's write appears
# accepted but doesn't reliably clear the block).
RFKILL_SYSFS = "/sys/class/rfkill/rfkill0/soft"


class BluetoothScanner:
    """Bluetooth LE and classic scanner."""

    def __init__(
        self,
        adapter: Optional[str] = None,
        classic_adapter: Optional[str] = None,
    ):
        self.adapter = adapter or BLUETOOTH_ADAPTER
        self.classic_adapter = classic_adapter or CLASSIC_BLUETOOTH_ADAPTER or self.adapter
        self._use_dual_adapter = (
            self.classic_adapter is not None
            and self.adapter is not None
            and self.classic_adapter != self.adapter
        )
        self._mac_lookup: Optional[AsyncMacLookup] = None
        self._vendor_cache: dict[str, Optional[str]] = {}
        self._vendors_updated = False
        self._vendor_update_task: Optional[asyncio.Task] = None
        self._ble_stuck = False
        self._recovery_cooldown_until = 0.0  # monotonic time; see _recover_and_exit()
        self._consecutive_zero_ble = 0
        self._last_controller_reset = 0.0  # monotonic time
        self._last_classic_scan = 0.0  # monotonic time
        # maclookup.app CSV: prefix (no colons, uppercase hex, variable
        # length -- 6/7/9 hex chars for MA-L/MA-M/MA-S) -> vendor name.
        self._maclookup_table: dict[str, str] = {}
        self._maclookup_loaded = False
        self._maclookup_update_task: Optional[asyncio.Task] = None

        # Continuous BLE scanning: a single long-lived BleakScanner with a
        # detection callback, instead of repeatedly stopping/restarting a
        # timed discover() every cycle. Avoids the stop/restart overhead
        # and the gap where advertisements go unseen between cycles.
        # Paused (stopped) on demand for Scan Unit or a classic BT inquiry,
        # since only one adapter operation can run at a time.
        self._continuous_ble_scanner: Optional[BleakScanner] = None
        self._live_ble: dict[str, dict] = {}  # address -> {"device", "adv", "seen_at"}
        self._ble_adapter_lock = asyncio.Lock()  # serializes start/stop transitions only

    def _is_vendor_db_fresh(self) -> bool:
        """Check if the cached vendor DB exists and is less than 7 days old."""
        cache_path = BaseMacLookup.cache_path if HAS_MAC_LOOKUP else None
        if not cache_path or not os.path.exists(cache_path):
            return False
        age_days = (time.time() - os.path.getmtime(cache_path)) / 86400
        return age_days < VENDOR_DB_MAX_AGE_DAYS

    def _start_vendor_db_update(self) -> None:
        """Kick off a background vendor DB update (never blocks scanning)."""
        if self._vendors_updated or not HAS_MAC_LOOKUP:
            return
        if self._vendor_update_task and not self._vendor_update_task.done():
            return

        if self._is_vendor_db_fresh():
            logger.info("MAC vendor database is up to date (cached)")
            self._vendors_updated = True
            return

        self._vendor_update_task = asyncio.create_task(self._update_vendor_db())

    async def _update_vendor_db(self) -> None:
        """Download vendor database in the background with a timeout."""
        try:
            logger.info("Updating MAC vendor database...")

            def update_sync():
                mac_lookup = MacLookup()
                mac_lookup.update_vendors()

            await asyncio.wait_for(
                asyncio.to_thread(update_sync),
                timeout=VENDOR_DB_UPDATE_TIMEOUT,
            )
            self._vendors_updated = True
            logger.info("MAC vendor database updated")
        except asyncio.TimeoutError:
            logger.warning(
                f"MAC vendor database update timed out ({VENDOR_DB_UPDATE_TIMEOUT}s), "
                "using cached/bundled data"
            )
            self._vendors_updated = True
        except Exception as e:
            logger.warning(f"Could not update vendor database: {e}")
            self._vendors_updated = True

    def _maclookup_cache_path(self) -> str:
        return str(DATA_DIR / "mac-vendors-maclookup.csv")

    def _is_maclookup_db_fresh(self) -> bool:
        path = self._maclookup_cache_path()
        if not os.path.exists(path):
            return False
        age_days = (time.time() - os.path.getmtime(path)) / 86400
        return age_days < VENDOR_DB_MAX_AGE_DAYS

    def _start_maclookup_db_update(self) -> None:
        """Kick off a background download/refresh of the maclookup.app CSV
        (never blocks scanning). Loads the existing cached copy into memory
        immediately regardless, so a stale-but-present file is still used
        while a fresh one downloads in the background."""
        if self._maclookup_table == {} and os.path.exists(self._maclookup_cache_path()):
            try:
                self._load_maclookup_csv()
            except Exception as e:
                logger.warning(f"Could not load cached maclookup.app CSV: {e}")

        if self._maclookup_loaded:
            return
        if self._maclookup_update_task and not self._maclookup_update_task.done():
            return
        if self._is_maclookup_db_fresh():
            logger.info("maclookup.app vendor database is up to date (cached)")
            self._maclookup_loaded = True
            return

        self._maclookup_update_task = asyncio.create_task(self._update_maclookup_db())

    def _load_maclookup_csv(self) -> None:
        """Parse the cached CSV into self._maclookup_table. Synchronous --
        only ever called from a background thread or at startup against an
        already-downloaded file, never on the hot scan path."""
        import csv as csv_module
        table: dict[str, str] = {}
        with open(self._maclookup_cache_path(), newline="", encoding="utf-8") as f:
            reader = csv_module.reader(f)
            next(reader, None)  # header: Mac Prefix,Vendor Name,Private,Block Type,Last Update
            for row in reader:
                if len(row) < 2:
                    continue
                prefix = row[0].replace(":", "").replace("-", "").upper().strip()
                vendor = row[1].strip()
                if prefix and vendor:
                    table[prefix] = vendor
        self._maclookup_table = table
        logger.info(f"maclookup.app vendor table loaded: {len(table)} prefixes")

    async def _update_maclookup_db(self) -> None:
        """Download the maclookup.app CSV in the background with a timeout."""
        try:
            logger.info("Downloading maclookup.app vendor database...")
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    MACLOOKUP_CSV_URL,
                    timeout=aiohttp.ClientTimeout(total=VENDOR_DB_UPDATE_TIMEOUT),
                ) as response:
                    if response.status == 200:
                        data = await response.read()
                        with open(self._maclookup_cache_path(), "wb") as f:
                            f.write(data)
                        await asyncio.to_thread(self._load_maclookup_csv)
                        logger.info("maclookup.app vendor database updated")
                    else:
                        logger.warning(f"maclookup.app download failed: HTTP {response.status}")
        except asyncio.TimeoutError:
            logger.warning(f"maclookup.app download timed out ({VENDOR_DB_UPDATE_TIMEOUT}s)")
        except Exception as e:
            logger.warning(f"Could not update maclookup.app vendor database: {e}")
        finally:
            self._maclookup_loaded = True

    def _lookup_maclookup(self, mac: str) -> Optional[str]:
        """Longest-prefix-match against the maclookup.app table (checks the
        9-hex-char MA-S prefix first, then 7-char MA-M, then 6-char MA-L)."""
        if not self._maclookup_table:
            return None
        hex_only = mac.replace(":", "").replace("-", "").upper()
        for length in (9, 7, 6):
            vendor = self._maclookup_table.get(hex_only[:length])
            if vendor:
                return vendor
        return None

    def _is_randomized_mac(self, mac: str) -> bool:
        """Check if MAC address is locally administered (randomized).

        The second-least-significant bit of the first byte indicates
        locally administered addresses (randomized for privacy).

        Returns False for macOS UUID-format addresses since the
        bit-checking logic is not applicable to UUIDs.
        """
        if is_macos_uuid(mac):
            return False
        try:
            first_byte = int(mac.split(":")[0], 16)
            return bool(first_byte & 0x02)  # Check bit 1
        except (ValueError, IndexError):
            return False

    async def _get_vendor(self, mac: str) -> Optional[str]:
        """Look up vendor from MAC address OUI."""
        # macOS UUIDs have no OUI - skip vendor lookup
        if is_macos_uuid(mac):
            return None

        # Skip randomized MACs - they won't have vendors
        if self._is_randomized_mac(mac):
            return None

        # Check cache first - only return if we have a successful lookup
        if mac in self._vendor_cache and self._vendor_cache[mac] is not None:
            return self._vendor_cache[mac]

        vendor = None

        # Try the maclookup.app table first -- broader coverage (MA-L +
        # MA-M + MA-S + IAB) than the MA-L-only IEEE list below, and purely
        # local once cached (no network round-trip per lookup).
        self._start_maclookup_db_update()
        vendor = self._lookup_maclookup(mac)

        # Try local database first
        if vendor is None and HAS_MAC_LOOKUP:
            try:
                if self._mac_lookup is None:
                    self._start_vendor_db_update()
                    self._mac_lookup = AsyncMacLookup()

                vendor = await self._mac_lookup.lookup(mac)
            except Exception:
                pass  # Fall through to online API

        # Fallback to online API if local lookup failed
        if vendor is None:
            vendor = await self._get_vendor_online(mac)

        if vendor:
            self._vendor_cache[mac] = vendor

        return vendor

    async def _get_vendor_online(self, mac: str) -> Optional[str]:
        """Look up vendor using MACVendors.com API.

        Only sends the OUI (first 3 bytes) to protect privacy.
        """
        # Extract OUI (first 3 bytes / 6 hex chars) for privacy
        oui = mac[:8]  # e.g., "AA:BB:CC"

        # Rate limit: 1 request per second
        if hasattr(self, '_last_api_call'):
            elapsed = asyncio.get_event_loop().time() - self._last_api_call
            if elapsed < 1.0:
                await asyncio.sleep(1.0 - elapsed)

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{MACVENDORS_API_URL}{oui}",
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    self._last_api_call = asyncio.get_event_loop().time()
                    if response.status == 200:
                        vendor = await response.text()
                        return vendor.strip() if vendor else None
                    elif response.status == 404:
                        return None  # OUI not found in database
                    elif response.status == 429:
                        logger.debug("Vendor API rate limited")
                        return None
                    else:
                        return None
        except asyncio.TimeoutError:
            logger.debug(f"Vendor API timeout for {oui}")
            return None
        except Exception as e:
            logger.debug(f"Vendor API error for {oui}: {e}")
            return None

    def _rfkill_toggle(self) -> bool:
        """Toggle Bluetooth via sysfs rfkill (no binary/fork needed).

        Writing to sysfs is a simple file write — works even when FDs
        are nearly exhausted, unlike subprocess.run which needs to fork.
        """
        try:
            with open(RFKILL_SYSFS, "w") as f:
                f.write("1")  # soft-block
            time.sleep(2)
            with open(RFKILL_SYSFS, "w") as f:
                f.write("0")  # unblock
            time.sleep(3)
            logger.info("Bluetooth adapter reset via sysfs rfkill")
            return True
        except Exception as e:
            logger.error(f"sysfs rfkill toggle failed: {e}")
            return False

    def _recover_and_exit(self) -> None:
        """Reset Bluetooth adapter and exit for a clean restart.

        Why exit? Each failed BleakScanner.discover() leaks D-Bus file
        descriptors that can't be reclaimed without a new process.
        rfkill clears BlueZ state; exit clears leaked FDs.

        Crash-loop prevention: if uptime < 3 min, the previous restart
        didn't help — back off 5 min instead of exiting again. This
        method runs inline in the async scan loop (called synchronously
        from scan_ble(), not awaited), so the backoff can't be a blocking
        time.sleep() -- that would freeze the *entire* event loop for 5
        minutes: the web server, every other scan path (classic, ESP32),
        and the systemd watchdog ping alike. Confirmed live: it did
        exactly that, and the watchdog correctly killed the wedged
        process once it stopped responding. Recorded as a cooldown
        deadline instead -- scan_ble() checks it up front and returns
        early (no-op) without blocking anything else.
        """
        uptime = time.monotonic() - _PROCESS_START

        if uptime < _MIN_UPTIME_FOR_EXIT:
            logger.warning(
                f"BLE stuck right after start (uptime {uptime:.0f}s). "
                f"Backing off {_BACKOFF_SLEEP}s before retrying."
            )
            self._ble_stuck = False
            self._recovery_cooldown_until = time.monotonic() + _BACKOFF_SLEEP
            return

        logger.critical(
            "BLE adapter stuck (InProgress). "
            "Toggling rfkill and exiting for fresh D-Bus connections."
        )
        self._reset_hci_controller()
        self._rfkill_toggle()
        os._exit(0)

    def check_zero_ble_streak(self, ble_count: int) -> bool:
        """Catches the OTHER way the adapter goes bad -- unlike
        _recover_and_exit() above (triggered by a loud bleak exception,
        e.g. org.bluez.Error.InProgress), this is for the silent failure
        mode confirmed live more than once: the continuous scanner keeps
        reporting scan cycles as "successful" with zero BLE devices,
        no exception at all, because BlueZ's discovery session is
        wedged (seen after a competing discovery-session owner collided
        with it, or after rfkill soft-blocked the radio outside
        BlueWatch's own control). A real neighborhood is never
        genuinely BLE-silent for _ZERO_BLE_STREAK_LIMIT scan cycles in a
        row -- phones, earbuds, watches, IoT gear are constantly
        advertising somewhere in range -- so a streak that long is
        treated as a hang, not as "it's just quiet," and recovered the
        same way a loud stuck-adapter exception is."""
        if ble_count > 0:
            self._consecutive_zero_ble = 0
            return False
        self._consecutive_zero_ble += 1
        if self._consecutive_zero_ble >= _ZERO_BLE_STREAK_LIMIT:
            logger.critical(
                f"BLE scan has returned 0 devices for "
                f"{self._consecutive_zero_ble} consecutive cycles -- "
                f"treating as a silent hang, not real silence."
            )
            self._consecutive_zero_ble = 0
            self._recover_and_exit()
        # Returns True when the caller should power-cycle the controller
        # (await reset_controller_and_restart_scan()): a short streak of
        # empty cycles, at most once per cooldown.
        return (
            self._consecutive_zero_ble == _ZERO_BLE_RESET_AT
            and time.monotonic() - self._last_controller_reset >= _CONTROLLER_RESET_COOLDOWN
        )

    def _reset_hci_controller(self) -> None:
        """Power-cycle the Bluetooth controller (hciconfig down/up), Linux
        only. Clears a wedged controller that a BlueZ restart or rfkill
        toggle does not (kernel log: "command 0x200c tx timeout")."""
        if platform.system() != "Linux":
            return
        name = self.adapter or "hci0"
        for action in ("down", "up"):
            try:
                result = subprocess.run(
                    ["hciconfig", name, action], capture_output=True, text=True, timeout=10
                )
            except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as e:
                logger.warning(f"Could not power-cycle Bluetooth controller {name}: {e}")
                return
            if result.returncode != 0:
                logger.warning(f"hciconfig {name} {action} failed: {result.stderr.strip()}")
                return
            time.sleep(1)

    async def reset_controller_and_restart_scan(self) -> None:
        """Power-cycle the controller and start the continuous LE scan again
        (a power cycle drops BlueZ's discovery session)."""
        self._last_controller_reset = time.monotonic()
        logger.warning(
            "BLE scan returned 0 devices repeatedly -- power-cycling the Bluetooth controller"
        )
        try:
            await asyncio.wait_for(self.stop_continuous_ble(), timeout=15)
        except Exception as e:
            logger.debug(f"Stopping continuous scan before reset failed: {e}")
        self._continuous_ble_scanner = None
        await asyncio.to_thread(self._reset_hci_controller)
        await asyncio.sleep(2)
        await self.start_continuous_ble()

    def _on_ble_detection(self, device: BLEDevice, adv_data: AdvertisementData) -> None:
        """Detection callback for the continuous scanner -- just records
        the latest advertisement seen for this address. Kept cheap and
        synchronous since bleak calls this directly from its D-Bus
        message-handling path."""
        now = time.monotonic()
        self._live_ble[device.address] = {
            "device": device,
            "adv": adv_data,
            "seen_at": now,
        }
        livesignal.LIVE.note(device.address, adv_data.rssi, "ble", now)

    def get_live_rssi(self, mac: str) -> Optional[dict]:
        """Instant read of a device's latest advertisement, straight from
        the continuous scanner's in-memory callback state -- no waiting
        for the next SCAN_INTERVAL snapshot-to-DB cycle. The radio is
        already listening to every advertiser continuously regardless of
        SCAN_INTERVAL (that only governs how often accumulated results
        get written to SQLite); this is what lets the Device Details
        live-signal panel show genuinely current data instead of
        occasionally up to SCAN_INTERVAL seconds stale. Returns None if
        continuous scanning isn't active or nothing's been heard from
        this MAC since the scanner started."""
        entry = self._live_ble.get(mac)
        if entry is None:
            return None
        return {
            "rssi": entry["adv"].rssi,
            "seconds_ago": max(0.0, time.monotonic() - entry["seen_at"]),
        }

    async def start_continuous_ble(self) -> None:
        """Start (or resume) continuous BLE scanning: a single long-lived
        scan instead of repeated stop/restart cycles. Safe to call when
        already running (no-op)."""
        async with self._ble_adapter_lock:
            if self._continuous_ble_scanner is not None:
                return
            kwargs = {"detection_callback": self._on_ble_detection}
            if self.adapter:
                kwargs["adapter"] = self.adapter
            scanner = BleakScanner(**kwargs)
            self._live_ble.clear()
            try:
                await scanner.start()
            except Exception as e:
                logger.error(f"Failed to start continuous BLE scan: {e}")
                return
            self._continuous_ble_scanner = scanner
            logger.info("Continuous BLE scan started")

    async def stop_continuous_ble(self) -> None:
        """Stop continuous BLE scanning -- e.g. to free the adapter for a
        Scan Unit poll or a classic BT inquiry, which can't run
        concurrently with it on a single-adapter host. Safe to call when
        already stopped (no-op)."""
        async with self._ble_adapter_lock:
            if self._continuous_ble_scanner is None:
                return
            scanner = self._continuous_ble_scanner
            self._continuous_ble_scanner = None
            try:
                await scanner.stop()
            except Exception as e:
                logger.debug(f"Error stopping continuous BLE scan: {e}")

    async def _snapshot_ble_devices(self) -> list[ScannedDevice]:
        """Convert recently received advertisements to scanned devices."""
        devices: list[ScannedDevice] = []
        now = time.monotonic()
        for address, entry in list(self._live_ble.items()):
            if now - entry["seen_at"] > _BLE_SNAPSHOT_MAX_AGE:
                self._live_ble.pop(address, None)
                continue
            device = entry["device"]
            adv_data = entry["adv"]
            mac = device.address
            vendor = await self._get_vendor(mac)
            service_uuids = list(adv_data.service_uuids) if adv_data.service_uuids else []
            manufacturer_data = dict(adv_data.manufacturer_data) if adv_data.manufacturer_data else {}
            service_data = dict(adv_data.service_data) if adv_data.service_data else {}
            devices.append(ScannedDevice(
                mac=mac,
                name=device.name or adv_data.local_name,
                rssi=adv_data.rssi,
                vendor=vendor,
                service_uuids=service_uuids,
                bt_type="ble",
                manufacturer_data=manufacturer_data,
                service_data=service_data,
                appearance=_extract_appearance(adv_data),
            ))
        return devices

    async def scan_ble(self, duration: float = SCAN_DURATION) -> list[ScannedDevice]:
        """Perform a Bluetooth LE scan.

        If continuous scanning is active, returns a snapshot of what it's
        accumulated instead of running a separate timed discover() -- the
        continuous scanner is already doing the listening."""
        if self._continuous_ble_scanner is not None:
            return await self._snapshot_ble_devices()

        devices: list[ScannedDevice] = []

        if time.monotonic() < self._recovery_cooldown_until:
            return devices

        if self._ble_stuck:
            self._recover_and_exit()
            return devices

        try:
            kwargs = {
                "timeout": duration,
                "return_adv": True,
            }
            if self.adapter:
                kwargs["adapter"] = self.adapter

            # Wrap in wait_for as a hard deadline — bleak's timeout parameter
            # only controls the scan window duration, not the underlying D-Bus
            # call which can block indefinitely if the adapter is busy.
            discovered = await asyncio.wait_for(
                BleakScanner.discover(**kwargs),
                timeout=duration + 10,
            )

            for device, adv_data in discovered.values():
                mac = device.address
                vendor = await self._get_vendor(mac)

                service_uuids = list(adv_data.service_uuids) if adv_data.service_uuids else []
                manufacturer_data = dict(adv_data.manufacturer_data) if adv_data.manufacturer_data else {}
                service_data = dict(adv_data.service_data) if adv_data.service_data else {}

                devices.append(ScannedDevice(
                    mac=mac,
                    name=device.name or adv_data.local_name,
                    rssi=adv_data.rssi,
                    vendor=vendor,
                    service_uuids=service_uuids,
                    bt_type="ble",
                    manufacturer_data=manufacturer_data,
                    service_data=service_data,
                    appearance=_extract_appearance(adv_data),
                ))

            logger.debug(f"BLE scan: found {len(devices)} devices")

        except asyncio.TimeoutError:
            logger.warning("BLE scan timed out (adapter may be busy)")
        except Exception as e:
            logger.error(f"BLE scan error: {e}")
            if "InProgress" in str(e):
                self._ble_stuck = True

        return devices

    async def scan_classic(self, duration: int = 8) -> list[ScannedDevice]:
        """Perform a classic Bluetooth inquiry scan using hcitool.

        Duration is in 1.28 second units (8 = ~10 seconds).
        """
        devices: list[ScannedDevice] = []

        try:
            # Use hcitool for classic Bluetooth inquiry
            adapter_arg = ["-i", self.classic_adapter] if self.classic_adapter else []

            # Run inquiry scan
            proc = await asyncio.create_subprocess_exec(
                "hcitool", *adapter_arg, "inq", "--length", str(duration),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(),
                timeout=duration * 1.28 + 5  # Wait for scan + buffer
            )

            if proc.returncode != 0:
                error_msg = stderr.decode().strip() if stderr else "Unknown error"
                # Don't log error if it's just "Device not configured" - adapter might not support inquiry
                if "not configured" not in error_msg.lower():
                    logger.debug(f"Classic scan unavailable: {error_msg}")
                return devices

            # Parse hcitool output
            # Format: "	XX:XX:XX:XX:XX:XX	clock offset: 0x1234	class: 0x123456"
            output = stdout.decode()
            for line in output.strip().split("\n"):
                if not line.strip() or line.startswith("Inquiring"):
                    continue

                # Parse MAC address and device class
                match = re.search(
                    r'([0-9A-Fa-f:]{17})\s+clock offset:.*class:\s*0x([0-9A-Fa-f]+)',
                    line
                )
                if match:
                    mac = match.group(1).upper()
                    device_class = int(match.group(2), 16)

                    # Try to get device name (separate call)
                    name = await self._get_classic_device_name(mac, adapter_arg)
                    vendor = await self._get_vendor(mac)

                    devices.append(ScannedDevice(
                        mac=mac,
                        name=name,
                        rssi=-60,  # hcitool doesn't provide RSSI, use placeholder
                        vendor=vendor,
                        service_uuids=[],
                        bt_type="classic",
                        device_class=device_class,
                    ))

            logger.debug(f"Classic scan: found {len(devices)} devices")

        except asyncio.TimeoutError:
            logger.debug("Classic scan timed out")
        except FileNotFoundError:
            logger.debug("hcitool not found - classic Bluetooth scanning unavailable")
        except Exception as e:
            logger.debug(f"Classic scan error: {e}")

        return devices

    async def _get_classic_device_name(
        self, mac: str, adapter_arg: list[str]
    ) -> Optional[str]:
        """Get the friendly name of a classic Bluetooth device."""
        try:
            proc = await asyncio.create_subprocess_exec(
                "hcitool", *adapter_arg, "name", mac,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=5)
            name = stdout.decode().strip()
            return name if name else None
        except Exception:
            return None

    async def scan(self, duration: float = SCAN_DURATION) -> list[ScannedDevice]:
        """Perform both BLE and classic Bluetooth scans.

        When a dedicated classic adapter is configured, scans run concurrently
        since they use separate hardware with no contention. Otherwise, scans
        run sequentially (BLE first, then classic) to avoid locking the shared
        adapter in INQUIRY mode which blocks BLE discovery via D-Bus.

        See: https://github.com/dannymcc/bluehood/issues/30
        """
        ble_devices: list[ScannedDevice] = []
        classic_devices: list[ScannedDevice] = []

        if self._use_dual_adapter:
            # Separate adapters — safe to run concurrently
            ble_task = asyncio.create_task(self.scan_ble(duration))
            classic_task = asyncio.create_task(self.scan_classic())

            results = await asyncio.gather(
                ble_task, classic_task, return_exceptions=True
            )

            if isinstance(results[0], Exception):
                logger.error(f"BLE scan failed: {results[0]}")
            else:
                ble_devices = results[0]

            if isinstance(results[1], Exception):
                logger.debug(f"Classic scan failed: {results[1]}")
            else:
                classic_devices = results[1]
        else:
            # Same adapter — run sequentially to avoid contention. With
            # continuous BLE scanning active, scan_ble() here is just a
            # cheap snapshot (no adapter I/O), but scan_classic()'s hcitool
            # inquiry does need exclusive access, so continuous scanning
            # is paused around it and resumed straight after.
            try:
                ble_devices = await self.scan_ble(duration)
            except Exception as e:
                logger.error(f"BLE scan failed: {e}")

            # Classic inquiry pauses the LE scan, so it only runs every
            # _CLASSIC_MIN_INTERVAL seconds (see the constant's comment).
            classic_due = (
                _CLASSIC_MIN_INTERVAL <= 0
                or time.monotonic() - self._last_classic_scan >= _CLASSIC_MIN_INTERVAL
            )
            if classic_due:
                self._last_classic_scan = time.monotonic()
                was_continuous = self._continuous_ble_scanner is not None
                if was_continuous:
                    await self.stop_continuous_ble()
                try:
                    classic_devices = await self.scan_classic()
                except Exception as e:
                    logger.debug(f"Classic scan failed: {e}")
                finally:
                    if was_continuous:
                        await self.start_continuous_ble()

        # Merge results, preferring BLE data if device seen in both
        seen_macs = set()
        devices = []

        for device in ble_devices:
            seen_macs.add(device.mac.upper())
            devices.append(device)

        for device in classic_devices:
            if device.mac.upper() not in seen_macs:
                devices.append(device)

        logger.info(f"Scan complete: {len(ble_devices)} BLE + {len(classic_devices)} classic = {len(devices)} unique devices")

        return devices

    async def scan_continuous(
        self,
        callback: Callable[[ScannedDevice], None],
        interval: float = 10.0
    ) -> None:
        """Continuously scan and call callback for each device found."""
        while True:
            devices = await self.scan()
            for device in devices:
                callback(device)
            await asyncio.sleep(interval)
