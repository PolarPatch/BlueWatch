"""Software-defined radios: find them, give each one a job, keep them receive-only.

BlueWatch can drive several SDRs at once, each with its own role:

- ``rtl433``     rtl_433 on the frequencies set in Config (the classic setup)
- ``rtl433-868`` rtl_433 parked on 868 MHz (meters, alarms, Z-Wave), so the
                 other radio does not have to hop between 433 and 868
- ``sweep``      HackRF only: hackrf_sweep over selected bands from 420 MHz to
                 6 GHz; noise floor per band (jamming), and wide carriers on
                 5.8 GHz that look like analog FPV drone video
- ``off``

RTL-SDR dongles are opened by rtl_433 directly; a HackRF through SoapySDR
(``driver=hackrf``), which the Debian rtl_433 package supports.

**Receive only, by construction.** Every SDR process BlueWatch starts goes
through ``rx_command()``, which only accepts the receive tools listed in
``RX_ONLY_TOOLS``. ``hackrf_transfer`` (the HackRF tool that can transmit) is
not one of them, and there is no other code path that starts a process for
an SDR. Replies on Meshtastic/MeshCore, if they ever come, go through the
operator's own mesh node, never through an SDR.
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import shutil
import statistics
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

RX_ONLY_TOOLS = frozenset({"rtl_433", "hackrf_sweep", "hackrf_info"})
# Tools that can transmit. Never started, whatever a setting says.
TX_CAPABLE_TOOLS = frozenset({"hackrf_transfer", "hackrf_cpldjtag", "hackrf_spiflash", "rtl_tcp", "osmocom_siggen"})

ROLES = ("rtl433", "rtl433-868", "sweep", "off")
ROLE_LABELS = {
    "rtl433": "rtl_433 (frequencies from Config)",
    "rtl433-868": "rtl_433 on 868 MHz",
    "sweep": "Wideband sweep (HackRF)",
    "off": "Off",
}
FREQS_868 = ["868.3M", "868.95M"]

# USB vendor:product -> kind
USB_IDS = {
    ("0bda", "2838"): "rtl", ("0bda", "2832"): "rtl",
    ("1d50", "6089"): "hackrf", ("1d50", "604b"): "hackrf", ("1d50", "cc15"): "hackrf",
}


class TransmitRefused(RuntimeError):
    pass


def rx_command(argv: list[str]) -> list[str]:
    """The only way an SDR process is built. Refuses anything that is not a
    known receive-only tool."""
    if not argv:
        raise TransmitRefused("empty command")
    tool = os.path.basename(argv[0])
    if tool in TX_CAPABLE_TOOLS or tool not in RX_ONLY_TOOLS:
        raise TransmitRefused(f"{tool} is not a receive-only SDR tool; BlueWatch never transmits")
    return argv


@dataclass
class SdrDevice:
    kind: str                 # "rtl" or "hackrf"
    serial: Optional[str]
    index: int                # position among devices of the same kind (librtlsdr's -d index)
    product: str = ""
    port: str = ""            # USB port path in sysfs, e.g. "1-1.2"
    shared_serial: bool = False   # another radio of this kind has the same serial
    busdev: tuple = (0, 0)    # (bus, address): the order librtlsdr lists radios in

    @property
    def key(self) -> str:
        # Most RTL-SDR dongles leave the factory with serial 00000001. Two
        # of them are told apart by the USB port they sit in, so each keeps
        # its job as long as it stays in that port.
        if self.shared_serial and self.port:
            return f"{self.kind}:usb-{self.port}"
        return f"{self.kind}:{self.serial or self.index}"

    def default_role(self, first_rtl: bool) -> str:
        if self.kind == "hackrf":
            return "sweep"
        return "rtl433" if first_rtl else "rtl433-868"

    def rtl433_device_arg(self) -> str:
        if self.kind == "hackrf":
            return "driver=hackrf" + (f",serial={self.serial}" if self.serial else "")
        # A shared serial cannot pick one radio; the index does (the order
        # librtlsdr lists them in, see discover()).
        return f":{self.serial}" if self.serial and not self.shared_serial else str(self.index)

    def as_dict(self) -> dict:
        return {"key": self.key, "kind": self.kind, "serial": self.serial, "index": self.index,
                "product": self.product, "port": self.port, "shared_serial": self.shared_serial,
                "label": ("HackRF One" if self.kind == "hackrf" else "RTL-SDR")}


def discover(sys_root: str = "/sys/bus/usb/devices") -> list[SdrDevice]:
    """SDRs plugged in over USB (Linux sysfs; nothing found elsewhere)."""
    found: list[SdrDevice] = []
    root = Path(sys_root)
    if not root.is_dir():
        return found
    for d in sorted(root.iterdir()):
        try:
            vid = (d / "idVendor").read_text().strip().lower()
            pid = (d / "idProduct").read_text().strip().lower()
        except OSError:
            continue
        kind = USB_IDS.get((vid, pid))
        if not kind:
            continue
        try:
            serial = (d / "serial").read_text().strip() or None
        except OSError:
            serial = None
        try:
            product = (d / "product").read_text().strip()
        except OSError:
            product = ""
        try:
            busdev = (int((d / "busnum").read_text()), int((d / "devnum").read_text()))
        except (OSError, ValueError):
            busdev = (0, 0)
        found.append(SdrDevice(kind, serial, 0, product, port=d.name, busdev=busdev))
    # librtlsdr numbers radios in the order libusb lists them: by bus, then
    # by the address the device got when plugged in.
    for kind in {f.kind for f in found}:
        same = sorted((f for f in found if f.kind == kind), key=lambda f: f.busdev)
        serials = [f.serial for f in same]
        for i, f in enumerate(same):
            f.index = i
            f.shared_serial = bool(f.serial) and serials.count(f.serial) > 1
    return found


# ---------------------------------------------------------------- serial

# rtl_eeprom writes the serial into the dongle's own EEPROM (a setting, not a
# transmission). Used once per dongle so two radios can be told apart.
EEPROM_TOOL = "rtl_eeprom"
HOLD_UNTIL = 0.0      # monotonic time: rtl_433 stays stopped until then (serial change)
RTL_OPEN = 0          # rtl_433 processes running, kept by the daemon


def free_serial(devices: list[SdrDevice]) -> str:
    """The lowest 8-digit serial no plugged-in radio uses."""
    used = {d.serial for d in devices if d.serial}
    n = 2
    while f"{n:08d}" in used:
        n += 1
    return f"{n:08d}"


def eeprom_command(index: int, serial: str) -> list[str]:
    if not (serial.isalnum() and 1 <= len(serial) <= 8):
        raise ValueError("serial must be 1-8 letters or digits")
    return [EEPROM_TOOL, "-d", str(int(index)), "-s", serial]


async def write_serial(dev: SdrDevice, serial: str) -> tuple[bool, str]:
    """Give one RTL-SDR a new serial. rtl_433 is paused while it runs (the
    daemon's SDR loop honours HOLD_UNTIL); the radio must be unplugged and
    plugged in again before the new serial shows."""
    global HOLD_UNTIL
    if dev.kind != "rtl":
        return False, "Only RTL-SDR dongles keep their serial in an EEPROM BlueWatch can set."
    if not shutil.which(EEPROM_TOOL):
        return False, "rtl_eeprom is not installed (Debian/Raspberry Pi OS: the rtl-sdr package)."
    HOLD_UNTIL = time.monotonic() + 120
    try:
        for _ in range(60):          # wait for the daemon to close the radios
            if RTL_OPEN == 0:
                break
            await asyncio.sleep(0.5)
        else:
            return False, "rtl_433 did not stop in time; nothing was written."
        await asyncio.sleep(1.0)
        proc = await asyncio.create_subprocess_exec(
            *eeprom_command(dev.index, serial), stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        out, _ = await asyncio.wait_for(proc.communicate(b"y\n"), timeout=30)
        text = out.decode(errors="replace")
        if proc.returncode != 0 or "error" in text.lower():
            return False, "rtl_eeprom failed: " + text.strip()[-300:]
        return True, f"Serial {serial} written. Unplug the radio and plug it in again, then pick its job."
    finally:
        HOLD_UNTIL = time.monotonic() + 2


def plan(devices: list[SdrDevice], roles: dict) -> list[tuple[SdrDevice, str]]:
    """(device, role) for every plugged-in SDR, from the saved roles or the
    defaults: the first RTL-SDR runs rtl_433 as before, a second one 868 MHz,
    a HackRF the sweep. A HackRF can also run either rtl_433 role."""
    out = []
    first_rtl = True
    for dev in devices:
        role = (roles or {}).get(dev.key)
        if role not in ROLES or (role == "sweep" and dev.kind != "hackrf"):
            role = dev.default_role(first_rtl)
        if dev.kind == "rtl":
            first_rtl = False
        out.append((dev, role))
    return out


# ---------------------------------------------------------------- sweep

# Bands the sweep watches, in MHz. hackrf_sweep tunes in 20 MHz steps, so
# each range is widened to whole 20 MHz blocks when the command is built.
SWEEP_BANDS = [
    ("433", "433 MHz ISM (remotes, sensors)", 433.05, 434.79),
    ("868", "868 MHz SRD (alarms, meters, LoRa)", 863.0, 870.0),
    ("1090", "1090 MHz (aircraft ADS-B)", 1088.0, 1092.0),
    ("gps", "GPS L1 (1575 MHz)", 1573.4, 1577.4),
    ("2400", "2.4 GHz (Wi-Fi, Bluetooth, drone control)", 2400.0, 2483.5),
    ("5800", "5.8 GHz (Wi-Fi, analog FPV drone video)", 5645.0, 5945.0),
]
SWEEP_BIN_HZ = 250_000
# Analog FPV video: an FM carrier about 15-20 MHz wide, far over the floor.
FPV_MIN_WIDTH_MHZ = 8.0
FPV_OVER_FLOOR_DB = 12.0
FPV_RANGE = (5645.0, 5945.0)


def sweep_command(serial: Optional[str]) -> list[str]:
    argv = ["hackrf_sweep", "-w", str(SWEEP_BIN_HZ), "-l", "32", "-g", "20"]
    if serial:
        argv += ["-d", serial]
    seen = set()
    for _, _, lo, hi in SWEEP_BANDS:
        a, b = int(lo // 20) * 20, int(-(-hi // 20)) * 20
        if (a, b) not in seen:
            seen.add((a, b))
            argv += ["-f", f"{a}:{b}"]
    return rx_command(argv)


def parse_sweep_line(line: str) -> Optional[tuple[float, float, list[float]]]:
    """One hackrf_sweep CSV row: (low MHz, bin width MHz, [dB per bin])."""
    parts = [p.strip() for p in line.split(",")]
    if len(parts) < 7:
        return None
    try:
        lo = float(parts[2]) / 1e6
        width = float(parts[4]) / 1e6
        dbs = [float(x) for x in parts[6:] if x]
    except ValueError:
        return None
    return lo, width, dbs


@dataclass
class BandLevel:
    key: str
    label: str
    lo: float
    hi: float
    floor: Optional[float] = None
    peak: Optional[float] = None
    history: deque = field(default_factory=lambda: deque(maxlen=720))   # floor every ~5 s, one hour
    over_since: Optional[float] = None
    alerted: bool = False

    @property
    def baseline(self) -> Optional[float]:
        return statistics.median(self.history) if len(self.history) >= 60 else None


class SweepMonitor:
    """Noise floor and peak per band from hackrf_sweep rows; a jamming event
    when a band's floor sits `threshold_db` over its usual level for
    `min_seconds`; FPV hits for wide carriers on 5.8 GHz."""

    def __init__(self, threshold_db: float = 10.0, min_seconds: float = 120.0) -> None:
        self.bands = {k: BandLevel(k, label, lo, hi) for k, label, lo, hi in SWEEP_BANDS}
        self.threshold_db = threshold_db
        self.min_seconds = min_seconds
        # Per band, per frequency bin: [sum of dB, readings, max dB] over the
        # current 5 s window. Bins are folded in as rows arrive, so a window
        # costs one entry per bin, not one per reading.
        self._acc: dict[str, dict[float, list]] = {k: {} for k in self.bands}
        self._ranges = [(b.lo, b.hi, self._acc[k]) for k, b in self.bands.items()]
        self._last_close = 0.0
        self.fpv: list[dict] = []          # recent FPV-like carriers
        self.events: list[dict] = []       # jamming events not yet handed out
        self.rows = 0

    def feed(self, line: str, now: Optional[float] = None) -> None:
        now = time.time() if now is None else now
        parsed = parse_sweep_line(line)
        if parsed is None:
            return
        lo, width, dbs = parsed
        self.rows += 1
        n = len(dbs)
        if width <= 0 or not n:
            return
        top = lo + n * width
        for b_lo, b_hi, acc in self._ranges:
            if b_hi < lo or b_lo > top:
                continue          # a row (5 MHz) touches at most one or two bands
            i0 = max(0, math.ceil((b_lo - lo) / width - 0.5))     # first bin centre >= band start
            i1 = min(n, math.floor((b_hi - lo) / width - 0.5) + 1)  # past the last centre <= band end
            for i in range(i0, i1):
                f = round(lo + (i + 0.5) * width, 4)
                db = dbs[i]
                a = acc.get(f)
                if a is None:
                    acc[f] = [db, 1, db]
                else:
                    a[0] += db
                    a[1] += 1
                    if db > a[2]:
                        a[2] = db
        if now - self._last_close >= 5:
            self._close(now)

    def _close(self, now: float) -> None:
        self._last_close = now
        for k, b in self.bands.items():
            acc = self._acc[k]
            if not acc:
                continue
            means = {f: a[0] / a[1] for f, a in acc.items()}
            peak = max(a[2] for a in acc.values())
            acc.clear()
            levels = sorted(means.values())
            b.floor = round(levels[len(levels) // 4], 1)      # 25th percentile: the floor, not the traffic
            b.peak = round(peak, 1)
            base = b.baseline
            b.history.append(b.floor)
            if base is not None and b.floor - base >= self.threshold_db:
                b.over_since = b.over_since or now
                if not b.alerted and now - b.over_since >= self.min_seconds:
                    b.alerted = True
                    self.events.append({"band": k, "label": b.label, "floor": b.floor,
                                        "usual": round(base, 1), "delta": round(b.floor - base, 1)})
            else:
                b.over_since, b.alerted = None, False
            if k == "5800":
                # The window's average per bin: a steady FPV carrier stays,
                # short Wi-Fi bursts average away.
                self._find_fpv(sorted(means.items()), b.floor, now)

    def _find_fpv(self, bins: list[tuple[float, float]], floor: float, now: float) -> None:
        run: list[float] = []
        best = None
        for f, db in bins + [(1e9, -999.0)]:
            if db >= floor + FPV_OVER_FLOOR_DB and FPV_RANGE[0] <= f <= FPV_RANGE[1]:
                run.append(f)
                continue
            if run and run[-1] - run[0] >= FPV_MIN_WIDTH_MHZ:
                best = (run[0] + run[-1]) / 2, run[-1] - run[0]
            run = []
        if best:
            self.fpv.append({"center_mhz": round(best[0], 1), "width_mhz": round(best[1], 1), "at": now})
            self.fpv = self.fpv[-20:]

    def take_events(self) -> list[dict]:
        out, self.events = self.events, []
        return out

    def take_fpv(self) -> list[dict]:
        out, self.fpv = self.fpv, []
        return out

    def snapshot(self) -> list[dict]:
        return [{"band": b.key, "label": b.label, "floor": b.floor, "peak": b.peak,
                 "usual": round(b.baseline, 1) if b.baseline is not None else None,
                 "jammed": b.alerted} for b in self.bands.values()]


class SweepRunner:
    """hackrf_sweep as a child process feeding a SweepMonitor."""

    def __init__(self, device: SdrDevice) -> None:
        self.device = device
        self.monitor = SweepMonitor()
        self._proc: Optional[asyncio.subprocess.Process] = None
        self._task: Optional[asyncio.Task] = None
        self.error: Optional[str] = None

    async def start(self) -> bool:
        if not shutil.which("hackrf_sweep"):
            self.error = "hackrf_sweep not installed (apt install hackrf)"
            return False
        argv = sweep_command(self.device.serial)
        self._proc = await asyncio.create_subprocess_exec(*argv, stdout=asyncio.subprocess.PIPE,
                                                          stderr=asyncio.subprocess.PIPE)
        await asyncio.sleep(2)
        if self._proc.returncode is not None:
            self.error = (await self._proc.stderr.read()).decode(errors="replace").strip()[-200:] or "hackrf_sweep exited"
            self._proc = None
            return False
        self._task = asyncio.create_task(self._read())
        asyncio.create_task(self._drain_stderr())
        logger.info(f"HackRF sweep started ({self.device.key})")
        return True

    async def _read(self) -> None:
        try:
            async for raw in self._proc.stdout:
                self.monitor.feed(raw.decode(errors="replace"))
        except Exception as e:
            self.error = str(e)

    async def _drain_stderr(self) -> None:
        try:
            async for _ in self._proc.stderr:
                pass
        except Exception:
            pass

    @property
    def alive(self) -> bool:
        return self._proc is not None and self._proc.returncode is None

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
        if self._proc and self._proc.returncode is None:
            self._proc.terminate()
            try:
                await asyncio.wait_for(self._proc.wait(), timeout=5)
            except asyncio.TimeoutError:
                self._proc.kill()
        self._proc = None


# Live state for /api/sdr: device key -> {"role", "state", "error", ...}
STATUS: dict[str, dict] = {}
SWEEPS: dict[str, "SweepRunner"] = {}


def load_roles(text: Optional[str]) -> dict:
    try:
        roles = json.loads(text or "{}")
        return roles if isinstance(roles, dict) else {}
    except ValueError:
        return {}
