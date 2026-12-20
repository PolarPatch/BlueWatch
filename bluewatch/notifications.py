"""Notification system using ntfy.sh for push notifications."""

import asyncio
import logging
from collections import deque
from datetime import datetime, timedelta
from typing import Optional

import aiohttp

from . import advdecode, db
from .classifier import (
    TYPE_TRACKER, TYPE_DRONE, COMPANY_ID_APPLE, COMPANY_ID_MICROSOFT, COMPANY_ID_SAMSUNG,
    _walk_apple_tlvs, _short_uuid,
)
from .config import NTFY_SERVER
from .db import Device, Settings


# Type alerts wait for a second hit (see on_device_seen).
HIT_SPACING = 0.4      # seconds between the two hits, at least
HIT_WINDOW = 600       # seconds the first hit waits for the second
logger = logging.getLogger(__name__)

# Payloads that make a phone show a pairing popup -- what BLE spam tools
# (Flipper "BLE spam", ESP32 AppleJuice and similar) broadcast:
# Apple Proximity Pairing (0x07) and Nearby Action (0x0F), Microsoft Swift
# Pair (Beacon ID 0x03), Samsung EasySetup buds/watch popups, and Google
# Fast Pair (service 0xFE2C). Ordinary Apple traffic (Nearby Info 0x10,
# Find My 0x12, AirPlay 0x09, ...) is not a popup and is not counted.
_APPLE_POPUP_TYPES = frozenset({0x07, 0x0F})
_MS_SWIFT_PAIR_BEACON_ID = 0x03
_SAMSUNG_POPUP_PREFIXES = (
    bytes.fromhex("42098102141503210109"),  # EasySetup buds
    bytes.fromhex("010002000101ff000043"),  # EasySetup watch
)
_FAST_PAIR_SHORT_UUID = 0xFE2C


def _is_pairing_popup_advert(device: Device) -> bool:
    mfg = device.manufacturer_data or {}
    apple = mfg.get(COMPANY_ID_APPLE)
    if apple and any(t in _APPLE_POPUP_TYPES for t, _ in _walk_apple_tlvs(apple)):
        return True
    ms = mfg.get(COMPANY_ID_MICROSOFT)
    if ms and ms[:1] == bytes([_MS_SWIFT_PAIR_BEACON_ID]):
        return True
    samsung = mfg.get(COMPANY_ID_SAMSUNG)
    if samsung and samsung.startswith(_SAMSUNG_POPUP_PREFIXES):
        return True
    return any(_short_uuid(u) == _FAST_PAIR_SHORT_UUID for u in (device.service_data or {}))


def _popup_signature(device: Device) -> Optional[bytes]:
    """What product a pairing pop-up advert claims to be: the Apple message
    with its model bytes, the Fast Pair model ID, the Swift Pair or Samsung
    payload head. A real accessory keeps one; a spam tool walks a list."""
    mfg = device.manufacturer_data or {}
    apple = mfg.get(COMPANY_ID_APPLE)
    if apple:
        for t, body in _walk_apple_tlvs(apple):
            if t in _APPLE_POPUP_TYPES:
                return bytes([t]) + bytes(body[:3])
    for u, data in (device.service_data or {}).items():
        if _short_uuid(u) == _FAST_PAIR_SHORT_UUID and isinstance(data, (bytes, bytearray)) and len(data) == 3:
            return b"FP" + bytes(data)
    ms = mfg.get(COMPANY_ID_MICROSOFT)
    if ms and ms[:1] == bytes([_MS_SWIFT_PAIR_BEACON_ID]):
        return b"MS" + bytes(ms[:6])
    samsung = mfg.get(COMPANY_ID_SAMSUNG)
    if samsung and samsung.startswith(_SAMSUNG_POPUP_PREFIXES):
        return b"SS" + bytes(samsung[:8])
    return None


class PopupWalkWatch:
    """One address claiming to be several different products within a minute
    (AirPods, then Beats, then a Pixel Buds ...): what BLE spam tools do when
    they cycle through their lists from one address. Idea: All-Radio-Tools'
    BLE spam detector (signatures from Bluetooth-LE-Spam / Wall of Flippers)."""

    WINDOW_SECONDS = 60
    MIN_PRODUCTS = 4

    def __init__(self) -> None:
        self._seen: dict[str, dict[bytes, datetime]] = {}
        self._alerted: dict[str, datetime] = {}

    def seen(self, mac: str, signature: Optional[bytes], now: datetime) -> int:
        """Number of different products this address claimed lately, when that
        just crossed MIN_PRODUCTS; else 0."""
        if signature is None:
            return 0
        sigs = self._seen.setdefault(mac, {})
        sigs[signature] = now
        for k in [k for k, t in sigs.items() if (now - t).total_seconds() > self.WINDOW_SECONDS]:
            del sigs[k]
        if len(self._seen) > 5000:
            for m in list(self._seen)[:1000]:
                del self._seen[m]
        if len(sigs) >= self.MIN_PRODUCTS and (mac not in self._alerted or (now - self._alerted[mac]).total_seconds() > 900):
            self._alerted[mac] = now
            return len(sigs)
        return 0


class TagFloodWatch:
    """Spots a flood of fake trackers: a spam tool sends each fake AirTag or
    Google tag from a fresh address, then drops it. Real tags stay on one
    address for minutes and are heard on every scan pass.

    Evidence is a tracker address heard on a single scan pass and not again
    within FORGOTTEN_AFTER. A flood is ONE_SHOT_TRIP of those within
    WINDOW, or BURST_NEW new tracker addresses within a minute (floods too
    fast to go stale). It ends after QUIET_AFTER with no evidence. On the
    lab Pi a week of real traffic peaked at 9 one-shot trackers in 5
    minutes (a car full of Find My devices) and 14 new trackers a minute.
    Idea from SquachWatch-CYD (skizzophrenic, GPL-3.0, "SpamWatch"); own
    implementation, since BlueWatch scans in passes rather than per advert.
    """

    FORGOTTEN_AFTER = timedelta(seconds=60)
    WINDOW = timedelta(minutes=5)
    ONE_SHOT_TRIP = 15
    BURST_NEW = 40
    QUIET_AFTER = timedelta(minutes=5)
    MAX_TRACKED = 5000

    def __init__(self) -> None:
        self._sightings: dict[str, tuple[datetime, int]] = {}  # mac -> (last seen, passes)
        self._one_shots: deque[datetime] = deque()
        self._new: deque[datetime] = deque()
        self.last_evidence: Optional[datetime] = None
        self.active = False
        self.fakes = 0  # fake tags counted during the current flood

    def seen(self, mac: str, is_new: bool, now: datetime) -> bool:
        """Note a tracker sighting. True when this starts a flood."""
        # Re-inserting keeps the dict ordered by last sighting, oldest first,
        # so only the stale front has to be looked at.
        last = self._sightings.pop(mac, None)
        self._sightings[mac] = (now, last[1] + 1 if last else 1)
        # Addresses heard once and then gone count as fakes, dated when they
        # were given up on rather than when this sighting noticed it.
        while self._sightings:
            m, (t, passes) = next(iter(self._sightings.items()))
            if now - t <= self.FORGOTTEN_AFTER:
                break
            del self._sightings[m]
            if passes == 1:
                self._one_shots.append(t + self.FORGOTTEN_AFTER)
                self.last_evidence = t + self.FORGOTTEN_AFTER
                if self.active:
                    self.fakes += 1
        while len(self._sightings) > self.MAX_TRACKED:
            self._sightings.pop(next(iter(self._sightings)))
        if is_new:
            self._new.append(now)
        while self._new and now - self._new[0] > timedelta(minutes=1):
            self._new.popleft()
        while self._one_shots and now - self._one_shots[0] > self.WINDOW:
            self._one_shots.popleft()

        if self.active:
            if len(self._new) >= self.BURST_NEW:
                self.last_evidence = now
            elif not self.last_evidence or now - self.last_evidence > self.QUIET_AFTER:
                self.active = False
            return False
        if len(self._one_shots) >= self.ONE_SHOT_TRIP or len(self._new) >= self.BURST_NEW:
            self.active = True
            self.last_evidence = now
            self.fakes = max(len(self._one_shots), len(self._new))
            return True
        return False


class ApproachWatch:
    """A device's signal climbing fast: someone carrying it is coming closer.
    Idea from lukeswitz/AntiHunter's baseline "significant RSSI change"
    (AGPL, idea only); thresholds are BlueWatch's own."""

    WINDOW = timedelta(minutes=3)
    RISE_DB = 15
    LOUD_DBM = -70
    COOLDOWN = timedelta(minutes=30)

    def __init__(self) -> None:
        self._readings: dict[str, deque] = {}
        self._last_alert: dict[str, datetime] = {}

    def seen(self, mac: str, rssi: Optional[int], now: datetime) -> Optional[int]:
        """Note a reading. Returns the rise in dB when this is an approach."""
        if rssi is None:
            return None
        q = self._readings.setdefault(mac, deque())
        q.append((now, int(rssi)))
        while q and now - q[0][0] > self.WINDOW:
            q.popleft()
        low = min(r for _, r in q)
        rise = int(rssi) - low
        if rise < self.RISE_DB or int(rssi) < self.LOUD_DBM:
            return None
        last = self._last_alert.get(mac)
        if last and now - last < self.COOLDOWN:
            return None
        self._last_alert[mac] = now
        q.clear()
        return rise


# Minimum gap between two notifications of the same noisy kind.
NOISY_ALERT_COOLDOWN = timedelta(minutes=30)
MESH_MSG_PER_HOUR = 30   # channel message alerts

class DroneSwarmWatch:
    """Several new drones within a short window (Fieldwatch 1.2.0's swarm
    warning, without its distance filter: every drone counts)."""

    WINDOW_MINUTES = 10
    MIN_DRONES = 3

    def __init__(self) -> None:
        self._new: dict[str, datetime] = {}
        self.count = 0

    def seen(self, mac: str, now: datetime) -> bool:
        """Record a newly seen drone; True when the window holds MIN_DRONES."""
        self._new[mac] = now
        for m in [m for m, t in self._new.items() if (now - t).total_seconds() > self.WINDOW_MINUTES * 60]:
            del self._new[m]
        self.count = len(self._new)
        return self.count >= self.MIN_DRONES


def _drone_message(device: Device) -> str:
    """Name, address and what the drone says about itself (Remote ID)."""
    lines = [f"{device.friendly_name or device.vendor or 'Drone'} ({device.mac})"]
    state = {}
    for src in (getattr(device, "rf_state", None), getattr(device, "drone_state", None)):
        if isinstance(src, dict):
            state.update({k: v for k, v in src.items() if isinstance(v, (str, int, float))})
    lat, lon = state.get("latitude"), state.get("longitude")
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
        lines.append(f"Position {lat:.5f}, {lon:.5f}")
    if isinstance(state.get("altitude_m"), (int, float)):
        lines.append(f"Altitude {state['altitude_m']} m")
    ol, oo = state.get("operator_latitude"), state.get("operator_longitude")
    if isinstance(ol, (int, float)) and isinstance(oo, (int, float)):
        lines.append(f"Pilot {ol:.5f}, {oo:.5f}")
    for key, label in (("uas_id", "ID"), ("operator_id", "Operator")):
        if isinstance(state.get(key), str) and state[key]:
            lines.append(f"{label} {state[key]}")
    if isinstance(state.get("evidence"), str):
        lines.append(state["evidence"])
    return "\n".join(lines)


def ntfy_url(settings: Settings) -> str:
    """Where a notification is posted: the server saved in Config > Alerts,
    else BLUEWATCH_NTFY_SERVER, else ntfy.sh, plus the topic."""
    server = (settings.ntfy_server or NTFY_SERVER or "https://ntfy.sh").rstrip("/")
    return f"{server}/{settings.ntfy_topic}"


class NotificationManager:
    """Manages push notifications via ntfy.sh."""

    def __init__(self):
        self._settings: Optional[Settings] = None
        self._watched_last_seen: dict[str, datetime] = {}  # MAC -> last seen time
        # MAC -> when it was seen just before the current sighting. The Device
        # handed to on_device_seen() already carries the *updated* last_seen, so
        # the gap since the previous sighting can't be read from it.
        self._prev_seen: dict[str, datetime] = {}
        self._session: Optional[aiohttp.ClientSession] = None
        # BLE spam/flood detection: timestamps of recent pairing-popup-style
        # advertisements (Apple Continuity/Fast Pair/Swift Pair/Samsung),
        # system-wide -- not per-MAC, since a flood attack typically cycles
        # through many randomized source addresses rather than reusing one.
        # In-memory only (reset on restart, same as _prev_seen conceptually,
        # though that one reloads from DB) -- a burst is a live-moment signal,
        # nothing meaningful to persist about it across a restart.
        self._pairing_burst: deque[tuple[datetime, str]] = deque()
        self._ble_spam_flood_active = False  # true while over threshold, so we alert once per burst, not every sighting
        self._tag_flood = TagFloodWatch()
        self._first_hit: dict[str, datetime] = {}   # MAC -> first hit of a pending type alert
        self._approach = ApproachWatch()
        self._drone_swarm = DroneSwarmWatch()
        self._popup_walk = PopupWalkWatch()
        self._watch_names_text: Optional[str] = None
        self._watch_names: list = []
        # Tracker "FOLLOW" alert: MACs already alerted for this run, so a
        # lingering tracker notifies once rather than on every sighting
        # once past threshold. In-memory only -- see class docstring below
        # for the accepted tradeoff (may re-alert once after a restart).
        self._tracker_follow_alerted: set[str] = set()
        self._tracker_runs: dict[str, dict] = {}  # tag key -> continuous run (see _check_tracker_follow)
        # Rate limit for the noisy alert kinds (flood, tracker lingering):
        # key -> time of the last notification actually sent, and how many
        # were held back since then (reported in the next one that goes out).
        self._cooldown_last_sent: dict[str, datetime] = {}
        self._cooldown_suppressed: dict[str, int] = {}

    async def start(self) -> None:
        """Initialize the notification manager."""
        self._settings = await db.get_settings()
        self._session = aiohttp.ClientSession()

        self._prev_seen = await db.get_last_seen_map()

        # Load current state of watched devices
        watched = await db.get_watched_devices()
        for device in watched:
            if device.last_seen:
                self._watched_last_seen[device.mac] = device.last_seen

        logger.info(f"Notification manager started (enabled={self._settings.ntfy_enabled})")

    async def stop(self) -> None:
        """Cleanup the notification manager."""
        if self._session:
            await self._session.close()
            self._session = None
        logger.info("Notification manager stopped")

    async def reload_settings(self) -> None:
        """Reload settings from database."""
        self._settings = await db.get_settings()
        logger.info(f"Notification settings reloaded (enabled={self._settings.ntfy_enabled})")

    async def _send_notification(
        self,
        title: str,
        message: str,
        priority: int = 3,
        tags: Optional[list[str]] = None,
        cooldown_key: Optional[str] = None,
    ) -> bool:
        """Send a notification via ntfy (ntfy.sh or a self-hosted server).

        Priority levels: 1=min, 2=low, 3=default, 4=high, 5=urgent

        With a cooldown_key, at most one notification per key goes out per
        NOISY_ALERT_COOLDOWN; the rest are counted and mentioned in the next
        one, so a busy area can't flood the phone.
        """
        if not self._settings or not self._settings.ntfy_enabled:
            return False

        if cooldown_key:
            now = datetime.now()
            last = self._cooldown_last_sent.get(cooldown_key)
            if last and now - last < NOISY_ALERT_COOLDOWN:
                self._cooldown_suppressed[cooldown_key] = self._cooldown_suppressed.get(cooldown_key, 0) + 1
                logger.info(f"Notification held back (cooldown): {title}")
                return False
            held = self._cooldown_suppressed.pop(cooldown_key, 0)
            if held:
                message += f"\n(+{held} more like this in the last {int(NOISY_ALERT_COOLDOWN.total_seconds() // 60)} min, not sent)"
            self._cooldown_last_sent[cooldown_key] = now

        if not self._settings.ntfy_topic:
            logger.warning("Notifications enabled but no topic configured")
            return False

        if not self._session:
            self._session = aiohttp.ClientSession()

        url = ntfy_url(self._settings)

        headers = {
            "Title": title,
            "Priority": str(priority),
        }
        if self._settings.ntfy_token:
            headers["Authorization"] = f"Bearer {self._settings.ntfy_token}"
        if tags:
            headers["Tags"] = ",".join(tags)

        try:
            async with self._session.post(
                url,
                data=message,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                if response.status == 200:
                    logger.info(f"Notification sent: {title}")
                    return True
                else:
                    logger.warning(f"Notification failed: {response.status}")
                    return False
        except asyncio.TimeoutError:
            logger.warning("Notification timeout")
            return False
        except Exception as e:
            logger.error(f"Notification error: {e}")
            return False

    async def on_device_seen(self, device: Device, is_new: bool) -> None:
        """Handle a device being seen during a scan.

        This is called after every device sighting to check for notification triggers.

        Per-device notify_arrive overrides (set via the category/detail
        panel) take full precedence over the default behavior below --
        True fires an "Arrived" notification on genuine arrival events
        (first-ever sighting, or reappearing after an absence gap), False
        explicitly silences the device (skips the default new-device /
        watched-return logic entirely), and None (no override) falls
        through to the unchanged default behavior.
        """
        if not self._settings or not self._settings.ntfy_enabled:
            return
        if device.ignored and device.first_seen is None:
            return  # on the never-store list
        if db.notify_mode_active(device.notify_arrive, device.notify_arrive_expires_at) is False:
            return  # muted on Device Details: no alert of any kind for this one

        now = datetime.now()
        prev_seen = self._prev_seen.get(device.mac)
        self._prev_seen[device.mac] = now

        # Type-based alert (e.g. "a Flipper Zero is nearby") -- independent
        # of categorization/watch state below, since the security relevance
        # of a device *type* showing up doesn't go away once it's been
        # triaged into a category. Fires on first sighting, and again after
        # a return-worthy absence gap (measured from prev_seen, see above),
        # so it doesn't spam on every single advertisement of a device that's
        # continuously present.
        # The stored device_type column is only set by a manual override --
        # automatic classification is computed on the fly -- so use the same
        # computed type the dashboard shows, or a Flipper/drone/camera that
        # was never manually typed would never trigger this alert.
        from .classifier import CONFIDENCE_RANK, classify_device_detail, get_type_label
        auto_type, grade, _ = classify_device_detail(
            device.vendor,
            device.friendly_name,
            device.service_uuids,
            device.device_class,
            device.manufacturer_data,
            appearance=device.appearance,
            service_data=device.service_data,
            mac=device.mac,
        )
        device_type = device.device_type or auto_type
        # Too unsure for a type alert (Config > Alerts > minimum confidence).
        # Manual types and drones always count.
        # A confidence set by hand decides.
        manual = getattr(device, "manual_confidence", None)
        floor = CONFIDENCE_RANK.get(self._settings.min_alert_confidence, 1)
        if manual in CONFIDENCE_RANK:
            sure_enough = CONFIDENCE_RANK[manual] >= floor
        else:
            sure_enough = (bool(device.device_type) or device_type == TYPE_DRONE
                           or CONFIDENCE_RANK.get(grade or "high", 3) >= floor)
        # Fake-tracker flood: one alert for the flood, and no per-tag alerts
        # while it lasts.
        tag_flood = False
        if device_type == TYPE_TRACKER and self._settings.ble_spam_alert_enabled:
            if self._tag_flood.seen(device.mac, is_new, now):
                await self._send_notification(
                    title="⚠ Fake tracker flood",
                    message=f"About {self._tag_flood.fakes} tracker addresses that appear once and vanish "
                            "-- typical of a BLE spam tool faking AirTags or Google tags. "
                            "Single tracker alerts are paused until it has been quiet for 5 minutes.",
                    priority=4,
                    tags=["warning", "bluetooth"],
                    cooldown_key="tag_flood",
                )
            tag_flood = self._tag_flood.active

        type_alert_sent = False
        if device_type and device_type in self._settings.type_alert_types and not tag_flood and sure_enough:
            should_alert = is_new
            if not should_alert and prev_seen is not None:
                gap_minutes = (now - prev_seen).total_seconds() / 60
                should_alert = gap_minutes >= self._settings.watched_return_minutes
            # Two hits before a type alert: one advert can be a corrupted
            # packet or a passing spoof, so wait for the device to be heard
            # again (at least HIT_SPACING later, within HIT_WINDOW). Drones
            # and anything typed or graded by hand alert at once. Idea from
            # valleytechsolutions/Dragon-Detector (MIT); own code.
            at_once = device_type == TYPE_DRONE or bool(device.device_type) or manual in CONFIDENCE_RANK
            first_hit = self._first_hit.get(device.mac)
            if first_hit is not None and (now - first_hit).total_seconds() > HIT_WINDOW:
                del self._first_hit[device.mac]
                first_hit = None
            if should_alert and not at_once and first_hit is None:
                if len(self._first_hit) > 5000:
                    self._first_hit.clear()
                self._first_hit[device.mac] = now
                should_alert = False
            elif first_hit is not None and (now - first_hit).total_seconds() >= HIT_SPACING:
                del self._first_hit[device.mac]
                should_alert = True
            if should_alert:
                type_alert_sent = True
                type_label = get_type_label(device_type)
                name = device.friendly_name or device.vendor or device.mac
                await self._send_notification(
                    title=f"⚠ {type_label} detected nearby",
                    message=f"{name} ({device.mac})",
                    priority=5,
                    tags=["warning", "bluetooth"],
                )

        # Drones: any drone, whatever its signal, at first sighting and again
        # after an absence; plus one alert when several new ones show up
        # together (DroneSwarmWatch).
        if device_type == TYPE_DRONE and self._settings.drone_alert_enabled:
            should_alert = is_new or (prev_seen is not None and (now - prev_seen).total_seconds() / 60
                                      >= self._settings.watched_return_minutes)
            if should_alert and not type_alert_sent:
                type_alert_sent = True
                await self._send_notification(
                    title="⚠ Drone nearby",
                    message=_drone_message(device),
                    priority=5,
                    tags=["warning", "helicopter"],
                )
            if is_new and self._drone_swarm.seen(device.mac, now):
                await self._send_notification(
                    title="⚠ Several drones",
                    message=f"{self._drone_swarm.count} new drones in the last "
                            f"{DroneSwarmWatch.WINDOW_MINUTES} minutes.",
                    priority=5,
                    tags=["warning", "helicopter"],
                    cooldown_key="drone_swarm",
                )

        # Names the owner watches for, on Bluetooth names and Wi-Fi network
        # names alike (watchnames.py).
        if self._settings.watch_names and device.friendly_name:
            from .watchnames import compile_names, match as watch_match
            if self._watch_names_text != self._settings.watch_names:
                self._watch_names_text = self._settings.watch_names
                self._watch_names = compile_names(self._settings.watch_names)
            line = watch_match(device.friendly_name, self._watch_names)
            should_alert = is_new or (prev_seen is not None and (now - prev_seen).total_seconds() / 60
                                      >= self._settings.watched_return_minutes)
            if line and should_alert:
                radio = "Wi-Fi" if device.bt_type == "wifi" else "Bluetooth"
                await self._send_notification(
                    title=f"👁 {device.friendly_name}",
                    message=f"A name you watch for ({line}) on {radio}\n{device.mac}",
                    priority=4,
                    tags=["eyes", "bluetooth" if radio == "Bluetooth" else "signal_strength"],
                )

        # BLE advertisement-flood ("spam") detection -- independent of
        # categorization/watch state, same reasoning as the type alert
        # above. See _check_ble_spam_flood()'s own docstring.
        await self._check_ble_spam_flood(device, now)
        if self._settings.ble_spam_alert_enabled:
            n = self._popup_walk.seen(device.mac, _popup_signature(device), now)
            if n:
                await self._send_notification(
                    title="⚠ BLE spam tool",
                    message=f"One address ({device.mac}) claimed to be {n} different products within a minute. "
                            "Real accessories keep one identity; spam tools such as a Flipper Zero walk a list "
                            "to make pairing pop-ups appear on nearby phones.",
                    priority=4,
                    tags=["warning", "bluetooth"],
                    cooldown_key="popup_walk",
                )

        # Tracker persistence ("FOLLOW") alert -- also independent of
        # categorization, and deliberately checked even for a device the
        # operator has already silenced/grouped, since a planted tracker
        # lingering nearby is worth flagging regardless of triage state.
        if device_type == TYPE_TRACKER:
            await self._check_tracker_follow(device)

        arrive_override = db.notify_mode_active(device.notify_arrive, device.notify_arrive_expires_at)
        if arrive_override is not None:
            if arrive_override:
                gap_minutes = self._settings.watched_return_minutes
                is_arrival = is_new or (
                    prev_seen is not None
                    and (now - prev_seen).total_seconds() / 60 >= gap_minutes
                )
                if is_arrival:
                    name = device.friendly_name or device.vendor or device.mac
                    await self._send_notification(
                        title="Device Arrived",
                        message=f"{name} ({device.mac})",
                        priority=4,
                        tags=["house", "bluetooth"],
                    )
                    if is_new:
                        await db.mark_new_device_notified(device.mac)
            # arrive_override is False (explicitly silenced) or True-but-not-
            # an-arrival-event: either way, skip the default logic below.
            self._watched_last_seen[device.mac] = now
            return

        # No per-device override. Known/categorized devices (group_id set)
        # are silent by default -- that's the entire point of categorizing
        # them -- so the legacy new-device / watched-return behavior below
        # only applies to still-Unknown (uncategorized) devices.
        if device.group_id is not None:
            self._watched_last_seen[device.mac] = now
            return

        # Check for new device notification
        if self._settings.notify_new_device and not device.new_device_notified:
            threshold = self._settings.new_device_threshold_minutes
            name = device.friendly_name or device.vendor or device.mac

            if threshold == 0 and is_new:
                # Immediate mode: notify on first sighting
                await self._send_notification(
                    title="New Device Detected",
                    message=f"{name} ({device.mac})\nType: {device.device_type or 'Unknown'}",
                    priority=3,
                    tags=["new", "bluetooth"],
                )
                await db.mark_new_device_notified(device.mac)
                return
            elif threshold > 0 and not is_new and device.first_seen:
                # Deferred mode: notify once device has persisted long enough
                elapsed = (now - device.first_seen).total_seconds() / 60
                if elapsed >= threshold:
                    duration_str = self._format_duration(elapsed)
                    await self._send_notification(
                        title="Persistent Device Detected",
                        message=f"{name} ({device.mac})\nPresent for {duration_str}\nType: {device.device_type or 'Unknown'}",
                        priority=4,
                        tags=["warning", "bluetooth"],
                    )
                    await db.mark_new_device_notified(device.mac)
                    return

        # Check for watched device notifications
        if device.watched:
            prev_seen = self._watched_last_seen.get(device.mac)

            if prev_seen:
                minutes_absent = (now - prev_seen).total_seconds() / 60

                # Device returning after absence
                # (Skipped when the type alert above already announced this
                # same return, so a watched Flipper doesn't notify twice.)
                if (self._settings.notify_watched_return and
                        not type_alert_sent and
                        minutes_absent >= self._settings.watched_return_minutes):
                    name = device.friendly_name or device.vendor or device.mac
                    absence_str = self._format_duration(minutes_absent)
                    await self._send_notification(
                        title="Watched Device Returned",
                        message=f"{name} is back\nWas absent for {absence_str}",
                        priority=4,
                        tags=["loudspeaker", "bluetooth"],
                    )

            # Update last seen time
            self._watched_last_seen[device.mac] = now

            if self._settings.notify_watched_approach:
                rise = self._approach.seen(device.mac, await db.get_last_rssi(device.mac), now)
                if rise:
                    name = device.friendly_name or device.vendor or device.mac
                    await self._send_notification(
                        title="Watched Device Approaching",
                        message=f"{name}: signal up {rise} dB in the last few minutes",
                        priority=4,
                        tags=["walking", "bluetooth"],
                    )

    async def on_wifi_event(self, event) -> None:
        """A Wi-Fi attack that is not a device (wifi.Event: a deauth flood or
        an evil twin). WifiWatch already rate-limits each one."""
        if not self._settings or not self._settings.ntfy_enabled:
            return
        await self._send_notification(
            title=event.title,
            message=event.message,
            priority=4,
            tags=["warning", "wifi"],
            cooldown_key=f"wifi:{event.kind}:{event.key}",
        )

    async def on_perimeter(self, event) -> None:
        """Perimeter watch (perimeter.py): something coming in from the edge
        of the property, or an unknown device at the edge at night."""
        if not self._settings or not self._settings.ntfy_enabled:
            return
        await self._send_notification(title=event.title, message=event.message, priority=4,
                                      tags=["warning", "house"], cooldown_key=f"perimeter:{event.kind}:{event.mac}")

    async def on_mesh_node(self, kind: str, row: dict) -> None:
        """Mesh 2 alerts: a mesh node heard for the first time, or again after
        days away (meshnodes.BACK_AFTER_DAYS). Switched on on the Mesh 2 page."""
        if not self._settings or not self._settings.ntfy_enabled:
            return
        net = "MeshCore" if row.get("network") == "meshcore" else "Meshtastic"
        name = row.get("name") or row.get("short_name") or row.get("node") or "?"
        role = f" ({row['role']})" if row.get("role") else ""
        if kind == "back":
            title = f"Mesh node back: {name}"
            message = f"{net} node {name}{role} is heard again after {row.get('away_days', '?')} days away."
        else:
            title = f"New mesh node: {name}"
            message = f"{net} node {name}{role} was heard for the first time."
        await self._send_notification(title=title, message=message, priority=2, tags=["satellite"],
                                      cooldown_key=f"mesh:{kind}")

    async def on_mesh_message(self, msg) -> None:
        """A new message on a logged mesh channel (meshlog.MeshMessage),
        switched on on the Mesh page. At most MESH_MSG_PER_HOUR an hour so a
        busy channel cannot flood the phone."""
        if not self._settings or not self._settings.ntfy_enabled:
            return
        now = datetime.now()
        sent = [t for t in getattr(self, "_mesh_msg_sent", []) if now - t < timedelta(hours=1)]
        if len(sent) >= MESH_MSG_PER_HOUR:
            self._mesh_msg_sent = sent
            return
        net = "MeshCore" if msg.network == "meshcore" else "Meshtastic"
        who = msg.sender_name or msg.sender_id or "?"
        hops = f" · {msg.hops} hop{'s' if msg.hops != 1 else ''}" if isinstance(msg.hops, int) else ""
        if await self._send_notification(title=f"{who} on {net} {msg.channel}", message=f"{msg.text}{hops}",
                                         priority=3, tags=["speech_balloon"]):
            sent.append(now)
        self._mesh_msg_sent = sent

    async def on_rf_jam(self, event: dict) -> None:
        """A band's noise floor stayed far above normal (rfband.py): what a
        car-key or alarm jammer looks like from a fixed receiver."""
        if not self._settings or not self._settings.ntfy_enabled or not self._settings.rf_jam_alert_enabled:
            return
        minutes = max(1, int((datetime.now() - event["started"]).total_seconds() // 60))
        if event.get("kind") == "broadband":
            await self._send_notification(
                title=f"Possible RF jamming on several bands ({event['freq']} MHz)",
                message=(
                    f"The noise floor rose {event['delta']:+.0f} dB over normal on {event['freq']} MHz at the same time. "
                    "One ordinary transmitter rarely covers these bands together; a wideband jammer does."
                ),
                priority=4,
                tags=["warning", "radio"],
                cooldown_key="rf_jam:broadband",
            )
            return
        await self._send_notification(
            title=f"Possible RF jamming on {event['freq']} MHz",
            message=(
                f"The noise floor on {event['freq']} MHz has been {event['delta']:+.0f} dB over normal "
                f"for {minutes} min. Key fobs, alarm sensors and doorbells on this band may not get through."
            ),
            priority=4,
            tags=["warning", "radio"],
            cooldown_key=f"rf_jam:{event['freq']}",
        )

    async def _check_ble_spam_flood(self, device: Device, now: datetime) -> None:
        """Flag a burst of pairing-popup-style BLE advertisements
        (Apple Continuity, Microsoft Swift Pair, Samsung) system-wide --
        the same signal AWOKxDAG's "BLE Spam Watch" uses for fake-
        pairing-popup spam attacks against nearby phones. Passive: this
        only counts advertisements already being received (BlueWatch
        never transmits), same as every other check in this file.

        Counted by *advertisement type*, not by MAC, since a flood attack
        typically cycles through many randomized source addresses rather
        than reusing one -- counting per-MAC would miss it entirely.
        Fast Pair (service_data 0xFE2C) isn't included: it's normally a
        one-shot advertisement while a real earbud case is open, already
        rare enough that it wouldn't meaningfully add signal here, and
        would need parsing service_data keys rather than a simple company
        ID check.
        """
        if not self._settings.ble_spam_alert_enabled:
            return
        # Only actual pairing-popup payloads count, and each address once per
        # window. (No randomized-address filter: spam tools often use BLE
        # random static addresses, which only sometimes have the
        # locally-administered bit that is_randomized_mac() checks.) Counting every Apple sighting
        # fired this alert about every 2 minutes in a normal busy area
        # (300+ iPhones/AirTags in 5 minutes, zero popup adverts), 2026-10-09.
        if not _is_pairing_popup_advert(device):
            return

        window = timedelta(seconds=self._settings.ble_spam_window_seconds)
        self._pairing_burst.append((now, device.mac))
        while self._pairing_burst and now - self._pairing_burst[0][0] > window:
            self._pairing_burst.popleft()

        count = len({mac for _, mac in self._pairing_burst})
        threshold = self._settings.ble_spam_threshold
        if count >= threshold and not self._ble_spam_flood_active:
            self._ble_spam_flood_active = True
            await self._send_notification(
                title="⚠ Possible BLE advertisement flood",
                message=f"{count} addresses sending pairing-popup adverts in the last {self._settings.ble_spam_window_seconds}s -- may be a spam/DoS attack against nearby phones, or just an unusually busy moment.",
                priority=4,
                tags=["warning", "bluetooth"],
                cooldown_key="ble_flood",
            )
        elif count < threshold // 2:
            # Rearm once the rate has clearly dropped, not the instant it
            # dips below threshold -- avoids re-alerting on every sighting
            # while a burst hovers right at the line.
            self._ble_spam_flood_active = False

    async def _check_tracker_follow(self, device: Device) -> None:
        """Flag a tracker (TYPE_TRACKER) that has stayed near BlueWatch far
        longer than a passerby would -- AWOKxDAG's "FOLLOW" signal, refined
        after Fieldwatch v1.1.44's tracker monitoring:

        - a tag that says it is with its owner (DULT near-owner bit, SmartTag
          "with owner") is skipped: that is someone's keys walking past;
        - a Samsung SmartTag away from its owner keeps its privacy id across
          address changes, so its rotating addresses count as one tag;
        - the span must be continuous: a gap longer than
          tracker_follow_max_gap_minutes starts it over.

        Fires once per tag (in memory, so again after a restart).
        """
        if not self._settings.tracker_follow_alert_enabled:
            return
        # A tracker the operator has already filed in a category (their own,
        # a neighbour's) is known, so it doesn't need a lingering alert.
        if device.group_id is not None:
            return
        separated = advdecode.separated_state(device.adv_state)
        if separated is None and device.dult_state and "near_owner" in device.dult_state:
            separated = not device.dult_state["near_owner"]
        if separated is False:
            return
        key = advdecode.tag_id(device.adv_state) or device.mac
        if key in self._tracker_follow_alerted:
            return

        now = datetime.now()
        max_gap = timedelta(minutes=max(1, self._settings.tracker_follow_max_gap_minutes))
        run = self._tracker_runs.get(key)
        if run is None or now - run["last"] > max_gap:
            run = {"start": now, "last": now, "count": 0, "macs": set()}
            self._tracker_runs[key] = run
        run["last"] = now
        run["count"] += 1
        run["macs"].add(device.mac)
        if len(self._tracker_runs) > 5000:
            for k in [k for k, r in self._tracker_runs.items() if now - r["last"] > max_gap]:
                del self._tracker_runs[k]

        span_minutes = (now - run["start"]).total_seconds() / 60
        if run["count"] < self._settings.tracker_follow_min_sightings:
            return
        if span_minutes < self._settings.tracker_follow_min_minutes:
            return

        self._tracker_follow_alerted.add(key)
        name = device.friendly_name or device.vendor or device.mac
        span_str = self._format_duration(span_minutes)
        state = " It says it is away from its owner." if separated else ""
        addresses = f" across {len(run['macs'])} rotating addresses" if len(run["macs"]) > 1 else ""
        await self._send_notification(
            title="⚠ Tracker lingering nearby",
            message=f"{name} ({device.mac}) has been heard {run['count']} times over {span_str} without a "
                    f"break{addresses}.{state} Worth checking it isn't a planted tracker. This is a guide, "
                    "not proof: it can also be a neighbour's lost tag.",
            priority=5,
            tags=["warning", "bluetooth"],
            cooldown_key=f"tracker_follow:{key}",
        )

    async def check_absent_devices(self) -> None:
        """Check for devices that have been absent too long.

        This should be called periodically (e.g., every minute). Devices
        with an explicit per-device notify_depart override are handled
        separately from (and take precedence over) the default
        watched-device-leave behavior below.
        """
        if not self._settings or not self._settings.ntfy_enabled:
            return

        now = datetime.now()
        threshold = timedelta(minutes=self._settings.watched_absence_minutes)

        overridden = await db.get_devices_with_notify_override()
        overridden_macs = {d.mac for d in overridden if d.notify_depart is not None}

        for device in overridden:
            if device.notify_depart is None or not device.last_seen:
                continue
            depart_override = db.notify_mode_active(device.notify_depart, device.notify_depart_expires_at)
            if depart_override is not True:
                continue  # False (explicitly silenced) or lapsed temp -> no depart notification
            if now - device.last_seen < threshold:
                continue
            notified_key = f"notified_absent_{device.mac}"
            last_notified = self._watched_last_seen.get(notified_key)
            if last_notified and (now - last_notified).total_seconds() < 3600:
                continue
            name = device.friendly_name or device.vendor or device.mac
            absence_str = self._format_duration((now - device.last_seen).total_seconds() / 60)
            await self._send_notification(
                title="Device Left",
                message=f"{name} hasn't been seen for {absence_str}",
                priority=3,
                tags=["wave", "bluetooth"],
            )
            self._watched_last_seen[notified_key] = now

        if not self._settings.notify_watched_leave:
            return

        # Default behavior (unchanged) for watched devices that don't have
        # their own explicit notify_depart override.
        watched = await db.get_watched_devices()

        for device in watched:
            if device.mac in overridden_macs or not device.last_seen:
                continue
            if device.group_id is not None:
                continue  # categorized devices are silent by default; use an explicit override to hear from them

            # Check if device has been absent longer than threshold
            if now - device.last_seen >= threshold:
                # Only notify once per absence (check if we already notified)
                notified_key = f"notified_absent_{device.mac}"
                last_notified = self._watched_last_seen.get(notified_key)

                if last_notified and (now - last_notified).total_seconds() < 3600:
                    # Already notified within the last hour
                    continue

                name = device.friendly_name or device.vendor or device.mac
                absence_str = self._format_duration(
                    (now - device.last_seen).total_seconds() / 60
                )
                await self._send_notification(
                    title="Watched Device Left",
                    message=f"{name} hasn't been seen for {absence_str}",
                    priority=3,
                    tags=["wave", "bluetooth"],
                )

                # Mark as notified
                self._watched_last_seen[notified_key] = now

    def _format_duration(self, minutes: float) -> str:
        """Format a duration in minutes to a human-readable string."""
        if minutes < 60:
            return f"{int(minutes)} minutes"
        elif minutes < 1440:
            hours = minutes / 60
            return f"{hours:.1f} hours"
        else:
            days = minutes / 1440
            return f"{days:.1f} days"

    def update_watched_state(self, mac: str, watched: bool) -> None:
        """Update internal state when a device's watched status changes."""
        if watched:
            self._watched_last_seen[mac] = datetime.now()
        else:
            self._watched_last_seen.pop(mac, None)
            self._watched_last_seen.pop(f"notified_absent_{mac}", None)
