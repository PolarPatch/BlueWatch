"""Software-defined radios: find them, give each one a job, keep them receive-only.

BlueWatch can drive several SDRs at once, each with its own role:

- ``rtl433``     rtl_433 on the frequencies set in Config (the classic setup)
- ``rtl433-868`` rtl_433 parked on 868 MHz (meters, alarms, Z-Wave), so the
                 other radio does not have to hop between 433 and 868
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
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

RX_ONLY_TOOLS = frozenset({"rtl_433", "hackrf_info"})
# Tools that can transmit. Never started, whatever a setting says.
TX_CAPABLE_TOOLS = frozenset({"hackrf_transfer", "hackrf_cpldjtag", "hackrf_spiflash", "rtl_tcp", "osmocom_siggen"})

ROLES = ("rtl433", "rtl433-868", "off")
ROLE_LABELS = {
    "rtl433": "rtl_433 (frequencies from Config)",
    "rtl433-868": "rtl_433 on 868 MHz",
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
        # A HackRF listens on 868 MHz (meters, alarms, LoRaWAN-band sensors).
        if self.kind == "hackrf":
            return "rtl433-868"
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
    a HackRF 868 MHz. A HackRF can also run the Config frequencies."""
    out = []
    first_rtl = True
    for dev in devices:
        role = (roles or {}).get(dev.key)
        if role not in ROLES:       # also an old saved "sweep"
            role = dev.default_role(first_rtl)
        if dev.kind == "rtl":
            first_rtl = False
        out.append((dev, role))
    return out


# Live state for /api/sdr: device key -> {"role", "state", "error", ...}
STATUS: dict[str, dict] = {}


def load_roles(text: Optional[str]) -> dict:
    try:
        roles = json.loads(text or "{}")
        return roles if isinstance(roles, dict) else {}
    except ValueError:
        return {}
