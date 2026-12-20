"""Database operations for bluewatch."""

import bisect
import json
import time
import logging
import re
import statistics
import aiosqlite
from datetime import datetime, timedelta, timezone
from typing import Optional
from dataclasses import dataclass

from . import rpa
from . import timefmt
from . import classifier
from .config import DB_PATH, DEVICE_RETENTION_DAYS, HEARTBEAT_URL, HEARTBEAT_INTERVAL, PRUNE_DAYS, PRUNE_MIN_SIGHTINGS

logger = logging.getLogger(__name__)


@dataclass
class Device:
    """Represents a Bluetooth device."""
    mac: str
    vendor: Optional[str] = None
    friendly_name: Optional[str] = None
    device_type: Optional[str] = None
    # Automatic classification, stored so SQL filters/counts can use it.
    # device_type (manual override) wins over it.
    auto_type: Optional[str] = None
    auto_confidence: Optional[str] = None   # "high" / "medium" / "low" (classifier.py)
    manual_confidence: Optional[str] = None # set by hand, wins over the above
    ignored: bool = False
    watched: bool = False  # Device of Interest
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    total_sightings: int = 0
    service_uuids: list[str] = None  # BLE service UUIDs for fingerprinting
    bt_type: str = "ble"  # "ble" or "classic"
    device_class: Optional[int] = None  # Classic BT device class
    manufacturer_data: dict = None  # company_id (int) -> raw payload bytes
    service_data: dict = None  # service UUID (str) -> raw payload bytes -- e.g. Fast Pair's 3-byte Model ID under 0xFE2C
    appearance: Optional[int] = None  # GAP Appearance (AD type 0x19) -- standardized Bluetooth SIG device-category code
    name_conflict_at: Optional[datetime] = None  # Last time this MAC advertised a different name than its stored one
    name_conflict_name: Optional[str] = None  # The conflicting name seen (stored name is left unchanged)
    apple_activity: Optional[dict] = None  # Latest decoded Apple Continuity "Nearby Info" snapshot (screen on/idle/driving) -- overwritten every sighting, not fill-once
    apple_activity_at: Optional[datetime] = None  # When apple_activity was last updated
    samsung_status: Optional[dict] = None  # Latest decoded Samsung VD power-state snapshot (device_class/power) -- overwritten every sighting, not fill-once
    samsung_status_at: Optional[datetime] = None  # When samsung_status was last updated
    fastpair_battery: Optional[dict] = None  # Latest decoded Fast Pair Battery Notification snapshot (left/right/case) -- overwritten every sighting, not fill-once
    fastpair_battery_at: Optional[datetime] = None  # When fastpair_battery was last updated
    drone_state: Optional[dict] = None  # Latest decoded ASTM F3411/OpenDroneID Remote ID snapshot (position/altitude/status/UAS ID/operator info) -- overwritten every sighting, not fill-once
    drone_state_at: Optional[datetime] = None  # When drone_state was last updated
    rf_state: Optional[dict] = None  # Latest decoded sub-GHz (rtl_433) sensor reading -- temperature/humidity/battery/etc, only for bt_type='rf' -- overwritten every sighting
    rf_state_at: Optional[datetime] = None  # When rf_state was last updated
    dult_state: Optional[dict] = None  # Latest decoded DULT (Detecting Unwanted Location Trackers) snapshot -- network_id/near_owner -- overwritten every sighting
    dult_state_at: Optional[datetime] = None  # When dult_state was last updated
    adv_state: Optional[list] = None  # Latest decoded advertisement blocks (advdecode.py: BTHome, Matter, HomeKit, Find Hub, SmartTag, ...) -- overwritten every sighting
    adv_state_at: Optional[datetime] = None  # When adv_state was last updated
    group_id: Optional[int] = None  # Device group (category or subcategory)
    notes: Optional[str] = None  # Operator notes
    new_device_notified: bool = True  # Whether new-device notification has been sent
    # Per-device notification overrides. None = inherit default (silent if
    # categorized via group_id, else normal Unknown-device behavior).
    # "off" | "always" | "temp" (temp uses the paired *_expires_at column;
    # once now() passes it, treat as if unset again -- reverts to default).
    notify_arrive: Optional[str] = None
    notify_arrive_expires_at: Optional[datetime] = None
    notify_depart: Optional[str] = None
    notify_depart_expires_at: Optional[datetime] = None
    last_rssi: Optional[int] = None  # RSSI of the most recent sighting (not a persisted column -- joined in per-query)
    identity_id: Optional[int] = None  # Links MAC-rotation siblings sharing an advertised name into one logical device
    identity_link_method: Optional[str] = None  # 'irk' | 'name' | 'fingerprint' | None (manual merge) -- see migrations comment
    identity_mac_count: Optional[int] = None  # Not persisted -- joined in per-query when identity_id is set
    identity_total_sightings: Optional[int] = None  # Not persisted -- SUM(total_sightings) across the identity's MACs
    identity_first_seen: Optional[datetime] = None  # Not persisted -- MIN(first_seen) across the identity's MACs

    def __post_init__(self):
        if self.service_uuids is None:
            self.service_uuids = []
        if self.manufacturer_data is None:
            self.manufacturer_data = {}
        if self.service_data is None:
            self.service_data = {}


@dataclass
class Sighting:
    """Represents a device sighting."""
    id: int
    mac: str
    timestamp: datetime
    rssi: Optional[int] = None


@dataclass
class DeviceGroup:
    """Represents a device group/category. parent_id is None for a
    top-level category, or points to another group's id to make this a
    subcategory (one level of nesting; not enforced beyond convention)."""
    id: int
    name: str
    color: str = "#3b82f6"  # Default blue
    icon: str = "📁"
    parent_id: Optional[int] = None


@dataclass
class Settings:
    """Application settings."""
    # Notification settings
    ntfy_topic: Optional[str] = None
    ntfy_enabled: bool = False
    ntfy_server: Optional[str] = None         # None = BLUEWATCH_NTFY_SERVER / https://ntfy.sh
    ntfy_token: Optional[str] = None          # access token for a protected topic (sent as Bearer)
    notify_new_device: bool = False
    # Device types (classifier.py TYPE_* values) that trigger an immediate
    # ntfy alert whenever detected -- regardless of categorization, unlike
    # notify_new_device above, since e.g. a Flipper Zero nearby is worth
    # flagging every time it reappears, not just the first time it's ever
    # triaged. Comma-separated string in storage; empty means no type-based
    # alerts configured.
    type_alert_types: tuple[str, ...] = ("flipper", "attack")
    notify_watched_return: bool = True
    notify_watched_leave: bool = True
    # A watched device whose signal climbs fast (someone carrying it coming
    # closer). Idea from AntiHunter's baseline "significant RSSI change".
    notify_watched_approach: bool = False
    watched_absence_minutes: int = 30  # Minutes before "left"
    watched_return_minutes: int = 5    # Minutes of absence before "return" triggers
    new_device_threshold_minutes: int = 0  # 0 = immediate, >0 = deferred
    # Operations settings
    heartbeat_url: Optional[str] = None       # None = disabled
    heartbeat_interval: int = 300             # seconds
    prune_days: int = 0                       # 0 = disabled
    prune_min_sightings: int = 0              # 0 = prune by age only (keep device records)
    device_retention_days: int = 0            # 0 = keep device records forever
    web_port: Optional[int] = None            # None = use the --port CLI default (8080); takes effect on next restart
    # Authentication settings
    auth_enabled: bool = False
    auth_username: Optional[str] = None
    auth_password_hash: Optional[str] = None  # bcrypt hash
    # BLE advertisement-flood ("spam") detection -- a burst of Apple
    # Continuity/Fast Pair/Swift Pair/Samsung pairing-popup advertisements
    # system-wide, far above normal background chatter, is the same signal
    # AWOKxDAG's "BLE Spam Watch" flags (fake pairing-popup spam attacks
    # against nearby phones). Passive: counts advertisements already being
    # received, sends nothing.
    ble_spam_alert_enabled: bool = True
    ble_spam_threshold: int = 40       # advertisements within the window below
    ble_spam_window_seconds: int = 15
    # Tracker persistence ("FOLLOW") alert -- AWOKxDAG's own name for
    # flagging a Find My/Tile/SmartTag-type device that keeps reappearing
    # or lingers far longer than a passerby would, distinct from (and
    # rarer than) the generic type_alert_types immediate alert above.
    tracker_follow_alert_enabled: bool = True
    # Any drone (Remote ID over Bluetooth or Wi-Fi, DJI DroneID, drone address
    # blocks, RC links) alerts at once, whatever the signal, plus one alert
    # when several new drones show up together (Fieldwatch 1.2.0 idea).
    drone_alert_enabled: bool = True
    # Type-based alerts only for types this sure (classifier confidence):
    # "low" = every match, "medium", "high". Drones and manual types always alert.
    min_alert_confidence: str = "low"
    # Names to watch for, one per line, on Bluetooth names and Wi-Fi network
    # names. Plain text is a prefix; * and ? make a whole-name pattern. Case
    # is ignored. (SquachWatch-CYD's "MY ALERTS" idea.)
    watch_names: str = ""
    tracker_follow_min_sightings: int = 30
    tracker_follow_min_minutes: int = 20  # first_seen..last_seen span required
    tracker_follow_max_gap_minutes: int = 20  # a longer gap starts the span over
    # Wi-Fi ears: trusted network names (one per line)
    # whose access points are learned, then watched for unknown copies.
    trusted_ssids: str = ""
    trusted_learn_days: int = 3
    # RTL-SDR band monitor (rfband.py): alert when a band's noise floor
    # stays this many dB over its normal level for this long.
    rf_jam_alert_enabled: bool = True
    rf_jam_threshold_db: int = 10
    rf_jam_minutes: int = 2


SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
    mac TEXT PRIMARY KEY,
    vendor TEXT,
    friendly_name TEXT,
    device_type TEXT,
    ignored INTEGER DEFAULT 0,
    first_seen TIMESTAMP,
    last_seen TIMESTAMP,
    total_sightings INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS sightings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mac TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    rssi INTEGER,
    FOREIGN KEY (mac) REFERENCES devices(mac)
);

CREATE TABLE IF NOT EXISTS device_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    color TEXT DEFAULT '#3b82f6',
    icon TEXT DEFAULT '📁'
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

-- Type alerts (Config > Alerts type list, e.g. drone/flipper/camera) that stay
-- on the dashboard until someone dismisses them, even after the device is gone.
CREATE TABLE IF NOT EXISTS type_alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mac TEXT NOT NULL,
    device_type TEXT,
    reason TEXT NOT NULL DEFAULT 'type',   -- 'type' (type alert) or 'watched'
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    dismissed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_type_alerts_open ON type_alerts(dismissed_at, mac);

-- One row per device per hour it was seen. Small and kept long-term, so the
-- statistics graphs (and long-range history) don't have to scan the large,
-- regularly exported sightings table.
CREATE TABLE IF NOT EXISTS hourly_seen (
    hour TEXT NOT NULL,      -- local time, "YYYY-MM-DDTHH"
    mac TEXT NOT NULL,
    PRIMARY KEY (hour, mac)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS name_vendor_map (
    name TEXT PRIMARY KEY COLLATE NOCASE,
    vendor TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS identities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS irk_keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL,
    irk_hex TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Temporary exploration table for the /rf page: every decoded rtl_433
-- (sub-GHz, 433/868 MHz) line, raw and un-deduplicated -- unlike
-- devices.rf_state (latest reading per device, overwritten each time),
-- this is a running log so the operator can see everything the RTL-SDR
-- actually picks up while getting a feel for what's worth building on.
-- Self-pruning (see log_rf_event) so it never grows unbounded.
CREATE TABLE IF NOT EXISTS rf_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    model TEXT,
    device_key TEXT,
    rssi REAL,
    raw_json TEXT NOT NULL
);

-- Band monitor (rfband.py): rtl_433's noise floor and decode count per
-- hopped frequency, in 5-minute buckets, plus periods where a band's noise
-- floor stayed far above normal (possible jamming). Kept for 7 days.
CREATE TABLE IF NOT EXISTS rf_band (
    freq TEXT NOT NULL,
    bucket TEXT NOT NULL,
    avg REAL,
    max REAL,
    n INTEGER NOT NULL DEFAULT 0,
    decodes INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (freq, bucket)
) WITHOUT ROWID;

-- RF day ring (rfactivity.py): one row per rtl_433 device per minute
-- (weather per 15 minutes) with its category, kept 30 days.
CREATE TABLE IF NOT EXISTS rf_hits (
    key TEXT NOT NULL,
    ts TEXT NOT NULL,
    cat TEXT NOT NULL,
    info TEXT,
    PRIMARY KEY (key, ts)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_rf_hits_ts ON rf_hits(ts);

-- Weather stations (rfstations.py): one climate reading per rtl_433 sensor
-- per 5-minute bucket, kept 8 days, for the Weather stations box on /rf.
CREATE TABLE IF NOT EXISTS rf_readings (
    device_key TEXT NOT NULL,
    ts TEXT NOT NULL,
    values_json TEXT NOT NULL,
    rssi REAL,
    PRIMARY KEY (device_key, ts)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_rf_readings_ts ON rf_readings(ts);

CREATE TABLE IF NOT EXISTS rf_band_events (
    freq TEXT NOT NULL,
    started TEXT NOT NULL,
    ended TEXT,
    baseline REAL,
    peak REAL,
    PRIMARY KEY (freq, started)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS wigle_lookup_cache (
    mac TEXT PRIMARY KEY,
    vendor TEXT,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS custom_types (
    key TEXT PRIMARY KEY,
    icon TEXT NOT NULL,
    label TEXT NOT NULL
);

-- Remote ears (see ears.py): extra passive listeners that post what they
-- hear. Only a SHA-256 of each ear's token is stored; the token itself is
-- shown once when the ear is added.
CREATE TABLE IF NOT EXISTS ears (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    token_hint TEXT,
    enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    last_contact TEXT,
    last_address TEXT,
    software TEXT,
    heard_total INTEGER NOT NULL DEFAULT 0
);

-- Which ear/listener has heard which device: when, how loud, how often.
CREATE TABLE IF NOT EXISTS ear_heard (
    mac TEXT NOT NULL,
    ear_id INTEGER NOT NULL,
    listener TEXT NOT NULL,
    last_heard TEXT NOT NULL,
    last_rssi INTEGER,
    best_rssi INTEGER,
    hits INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (mac, ear_id, listener)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_ear_heard_ear ON ear_heard(ear_id, last_heard);

-- Crowd (crowd.py): estimated people and personal devices per bucket, for
-- each bucket length (1, 5 or 10 minutes). Totals only, nothing per device.
CREATE TABLE IF NOT EXISTS crowd_buckets (
    minutes INTEGER NOT NULL,
    bucket TEXT NOT NULL,
    people INTEGER NOT NULL,
    devices INTEGER NOT NULL,
    addresses INTEGER NOT NULL,
    PRIMARY KEY (minutes, bucket)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS idx_sightings_mac_time ON sightings(mac, timestamp);
CREATE INDEX IF NOT EXISTS idx_sightings_timestamp ON sightings(timestamp);
CREATE INDEX IF NOT EXISTS idx_identities_name ON identities(name COLLATE NOCASE);

-- Matches _DEVICE_SORT_MAP["last_seen"]'s exact expression -- without
-- this, the default (and most common) device list view has to build a
-- temp b-tree to sort the whole devices table on every request instead
-- of scanning this index in order. Measured ~20k devices taking
-- multiple seconds per request on a Pi before this was added.
CREATE INDEX IF NOT EXISTS idx_devices_last_seen_sort ON devices(COALESCE(last_seen, ''));
-- Supports the "First seen within" filter's `d.first_seen >= ?` range scan.
CREATE INDEX IF NOT EXISTS idx_devices_first_seen ON devices(first_seen);

-- Mesh log (meshlog.py): text messages on public Meshtastic/MeshCore channels.
CREATE TABLE IF NOT EXISTS mesh_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    received_at TIMESTAMP NOT NULL,
    network TEXT NOT NULL,
    channel TEXT,
    channel_idx INTEGER,
    sender_id TEXT,
    sender_name TEXT,
    text TEXT NOT NULL,
    rssi REAL,
    snr REAL,
    hops INTEGER
);
CREATE INDEX IF NOT EXISTS idx_mesh_messages_time ON mesh_messages(received_at);

-- Mesh page day ring (meshactivity.py): the minutes each node was heard,
-- and packets per minute and network (also those naming no node). 30 days.
CREATE TABLE IF NOT EXISTS mesh_hits (
    network TEXT NOT NULL,
    node TEXT NOT NULL,
    ts TEXT NOT NULL,
    PRIMARY KEY (network, node, ts)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_mesh_hits_ts ON mesh_hits(ts);
CREATE TABLE IF NOT EXISTS mesh_signal (
    network TEXT NOT NULL,
    ts TEXT NOT NULL,
    packets INTEGER NOT NULL DEFAULT 0,
    rssi_sum REAL NOT NULL DEFAULT 0,
    rssi_n INTEGER NOT NULL DEFAULT 0,
    rssi_min REAL,
    rssi_max REAL,
    snr_sum REAL NOT NULL DEFAULT 0,
    snr_n INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (network, ts)
) WITHOUT ROWID;

-- Mesh nodes heard by a LoRa sniffer (meshnodes.py), one row per node.
CREATE TABLE IF NOT EXISTS mesh_nodes (
    network TEXT NOT NULL,
    node TEXT NOT NULL,
    name TEXT,
    short_name TEXT,
    role TEXT,
    lat REAL,
    lon REAL,
    public_key TEXT,
    first_seen TIMESTAMP,
    last_seen TIMESTAMP,
    packets INTEGER NOT NULL DEFAULT 0,
    rssi REAL,
    best_rssi REAL,
    snr REAL,
    hops INTEGER,
    min_hops INTEGER,
    PRIMARY KEY (network, node)
);

-- Mesh 2 map (meshmap.py): radio links seen in the mesh, from relays,
-- MeshCore paths and Meshtastic neighbour lists. a < b; "me" is our node.
CREATE TABLE IF NOT EXISTS mesh_links (
    network TEXT NOT NULL,
    a TEXT NOT NULL,
    b TEXT NOT NULL,
    packets INTEGER NOT NULL DEFAULT 0,
    last_seen TEXT,
    snr REAL,
    PRIMARY KEY (network, a, b)
) WITHOUT ROWID;

-- What nodes say about their own power and air (Meshtastic telemetry). 30 days.
CREATE TABLE IF NOT EXISTS mesh_telemetry (
    network TEXT NOT NULL,
    node TEXT NOT NULL,
    ts TEXT NOT NULL,
    battery REAL, voltage REAL, ch_util REAL, air_util REAL, temp REAL, humidity REAL, uptime REAL,
    PRIMARY KEY (network, node, ts)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_mesh_telemetry_ts ON mesh_telemetry(ts);

-- Where nodes said they were, when they moved 50 m or more (Mesh 2 trails). 30 days.
CREATE TABLE IF NOT EXISTS mesh_positions (
    network TEXT NOT NULL,
    node TEXT NOT NULL,
    ts TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    PRIMARY KEY (network, node, ts)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_mesh_positions_ts ON mesh_positions(ts);
"""

_CANONICAL_MAC_GLOB = (
    "[0-9A-Fa-f][0-9A-Fa-f]:[0-9A-Fa-f][0-9A-Fa-f]:[0-9A-Fa-f][0-9A-Fa-f]:"
    "[0-9A-Fa-f][0-9A-Fa-f]:[0-9A-Fa-f][0-9A-Fa-f]:[0-9A-Fa-f][0-9A-Fa-f]"
)
_RANDOMIZED_SECOND_NIBBLES = ("2", "3", "6", "7", "a", "b", "e", "f")
_DEVICE_FILTER_TYPES = {
    "phone": ("phone",),
    "laptop": ("laptop", "computer"),
    "audio": ("audio", "speaker"),
    "smart": ("smart",),
    "unknown": ("unknown",),
}


# The daemon runs the scan loop, the web server, and the prune loop in a single
# event loop, but each call below opens its own connection (each in its own
# thread). Those connections contend for SQLite's single write lock, and WAL can
# silently fall back to rollback-journal mode on some Docker bind mounts (where
# reads also block writes). Give every connection a generous busy timeout so it
# waits for the lock instead of immediately raising "database is locked".
_DB_TIMEOUT_SECONDS = 30.0


def _connect() -> aiosqlite.Connection:
    """Open a database connection sharing a common busy timeout."""
    return aiosqlite.connect(DB_PATH, timeout=_DB_TIMEOUT_SECONDS)


async def _enable_wal(db: aiosqlite.Connection) -> None:
    """Enable WAL mode and warn loudly if SQLite silently falls back.

    WAL is far more resilient to corruption on an unclean shutdown than the
    default rollback journal. The PRAGMA can be accepted but silently fall back
    to 'delete'/'truncate' mode on some filesystems (notably certain Docker
    bind mounts) — which is exactly the condition that lets an interrupted write
    leave an index out of sync with its table. Read the mode back and surface
    the fallback so it is diagnosable rather than silent.
    """
    async with db.execute("PRAGMA journal_mode=WAL") as cursor:
        row = await cursor.fetchone()
    mode = (row[0] if row else "") or ""
    if mode.lower() != "wal":
        logger.warning(
            "SQLite journal_mode is %r, not 'wal' (WAL fallback). The database "
            "is more vulnerable to corruption on unclean shutdown; check the "
            "filesystem backing %s.", mode, DB_PATH,
        )


_TREE_PAGE_RE = re.compile(r"\btree\s+(\d+)\s+page\b", re.IGNORECASE)


async def _index_rootpages(db: aiosqlite.Connection) -> dict:
    """Map each b-tree root page number to its object type ('table'/'index').

    integrity_check reports page-level damage as "Tree N page M ..." where N is
    the b-tree's root page. Resolving N back to its type lets us tell index
    corruption (rebuildable) from table corruption (data loss) when the message
    itself doesn't name an index.
    """
    async with db.execute(
        "SELECT rootpage, type FROM sqlite_master WHERE rootpage IS NOT NULL"
    ) as cursor:
        return {row[0]: row[1] for row in await cursor.fetchall()}


def _is_index_only(problems: list, roots: dict) -> bool:
    """True only if every reported problem is confined to an index b-tree.

    A line is index-related if it names an index, or points at a "Tree N" whose
    root page belongs to an index. Anything ambiguous or table-related makes this
    return False so we refuse to auto-repair and advise a restore instead.
    """
    for problem in problems:
        for line in problem.splitlines():
            line = line.strip()
            if not line or line.startswith("***"):  # section header, not a fault
                continue
            if "index" in line.lower():
                continue
            match = _TREE_PAGE_RE.search(line)
            if match and roots.get(int(match.group(1))) == "index":
                continue
            return False
    return True


async def _check_and_repair_integrity(db: aiosqlite.Connection) -> None:
    """Verify integrity at startup and self-heal index-only corruption.

    SQLite index corruption (e.g. "wrong # of entries in index ...") is fully
    recoverable from the intact table data via REINDEX, with no data loss, so we
    rebuild automatically. Corruption that touches table/page data is NOT safely
    auto-repairable; we surface it loudly and leave the file untouched for manual
    recovery from a backup.
    """
    try:
        async with db.execute("PRAGMA integrity_check") as cursor:
            rows = await cursor.fetchall()
    except aiosqlite.DatabaseError as exc:
        logger.error(
            "Integrity check could not run (%s); the database may be severely "
            "corrupt. Restore %s from a backup.", exc, DB_PATH,
        )
        return

    problems = [r[0] for r in rows if r and r[0] != "ok"]
    if not problems:
        return

    sample = "; ".join(problems[:5])
    roots = await _index_rootpages(db)
    if not _is_index_only(problems, roots):
        logger.error(
            "Database corruption detected that is NOT index-only (%d issue(s)): "
            "%s. This is not safely auto-repairable; restore %s from a backup.",
            len(problems), sample, DB_PATH,
        )
        return

    logger.warning(
        "Index corruption detected (%d issue(s)); rebuilding indexes via "
        "REINDEX: %s", len(problems), sample,
    )
    try:
        await db.execute("REINDEX")
        await db.commit()
        async with db.execute("PRAGMA integrity_check") as cursor:
            rows = await cursor.fetchall()
    except aiosqlite.DatabaseError as exc:
        logger.error("REINDEX failed (%s); restore %s from a backup.", exc, DB_PATH)
        return

    remaining = [r[0] for r in rows if r and r[0] != "ok"]
    if remaining:
        logger.error(
            "Index rebuild did not fully repair the database; %d issue(s) "
            "remain: %s. Restore %s from a backup.",
            len(remaining), "; ".join(remaining[:5]), DB_PATH,
        )
    else:
        logger.info("Database integrity restored: REINDEX successful.")


async def init_db() -> None:
    """Initialize the database schema."""
    async with _connect() as db:
        await _enable_wal(db)
        await _check_and_repair_integrity(db)
        await db.executescript(SCHEMA)

        # Migrations for devices table columns
        migrations = [
            ("device_type", "TEXT"),
            ("auto_type", "TEXT"),
            ("watched", "INTEGER DEFAULT 0"),
            ("service_uuids", "TEXT"),
            ("bt_type", "TEXT DEFAULT 'ble'"),
            ("device_class", "INTEGER"),
            ("group_id", "INTEGER REFERENCES device_groups(id)"),
            ("notes", "TEXT"),
            ("new_device_notified", "INTEGER DEFAULT 1"),
            ("notify_arrive", "TEXT"),
            ("notify_arrive_expires_at", "TIMESTAMP"),
            ("notify_depart", "TEXT"),
            ("notify_depart_expires_at", "TIMESTAMP"),
            ("identity_id", "INTEGER REFERENCES identities(id)"),
            ("manufacturer_data", "TEXT"),
            ("service_data", "TEXT"),
            ("appearance", "INTEGER"),
            ("name_conflict_at", "TIMESTAMP"),
            ("name_conflict_name", "TEXT"),
            # Apple Continuity "Nearby Info" live activity snapshot (screen
            # on/idle/driving, decoded in classifier.decode_apple_activity)
            # -- unlike every other device column, this is OVERWRITTEN on
            # every sighting rather than filled once, since it reflects
            # transient state at the moment of that specific advertisement.
            ("apple_activity", "TEXT"),
            ("apple_activity_at", "TIMESTAMP"),
            # Same overwritten-every-sighting treatment as apple_activity
            # above, for Samsung VD power state (classifier.decode_samsung_status)
            # and Fast Pair Battery Notification (fastpair_models.decode_fastpair_battery).
            ("samsung_status", "TEXT"),
            ("samsung_status_at", "TIMESTAMP"),
            ("fastpair_battery", "TEXT"),
            ("fastpair_battery_at", "TIMESTAMP"),
            # Same overwritten-every-sighting treatment, for ASTM F3411/
            # OpenDroneID Remote ID (classifier.decode_drone_remote_id).
            ("drone_state", "TEXT"),
            ("drone_state_at", "TIMESTAMP"),
            # Same overwritten-every-sighting treatment, for decoded sub-GHz
            # (rtl_433) sensor readings -- temperature, humidity, battery,
            # etc. Only ever set for bt_type='rf' devices.
            ("rf_state", "TEXT"),
            ("rf_state_at", "TIMESTAMP"),
            # Same overwritten-every-sighting treatment, for decoded DULT
            # (Detecting Unwanted Location Trackers) state -- network_id and
            # near-owner/separated (classifier.decode_dult_state).
            ("dult_state", "TEXT"),
            ("dult_state_at", "TIMESTAMP"),
            # How identity_id was set, so a weaker match can be shown/trusted
            # differently than a stronger one: 'irk' (cryptographic, from a
            # taught IRK key -- definitive), 'name' (matching advertised name
            # across a MAC rotation), 'fingerprint' (matching advertised
            # service UUIDs/manufacturer IDs/appearance across a rotation,
            # for nameless devices -- see classifier.behavioral_fingerprint()).
            # NULL if identity_id was set by hand via the merge UI.
            ("identity_link_method", "TEXT"),
            # 1 for a locally administered (randomized) address. Kept by the
            # triggers below so list queries can use an index instead of
            # testing every MAC with GLOB/substr on each request.
            ("randomized", "INTEGER NOT NULL DEFAULT 0"),
            # Same overwritten-every-sighting treatment, for the open
            # advertisement formats in advdecode.py (a JSON list of blocks).
            ("adv_state", "TEXT"),
            ("adv_state_at", "TIMESTAMP"),
            ("auto_confidence", "TEXT"),
            # Malformed adverts heard from this device (esp32_scanner.py),
            # see malformed_is_repeated().
            ("malformed_hits", "INTEGER NOT NULL DEFAULT 0"),
            ("malformed_at", "TIMESTAMP"),
            # Confidence set by hand in Device details ("high"/"medium"/"low");
            # wins over auto_confidence and the manual-type rule.
            ("manual_confidence", "TEXT"),
        ]

        for column, column_type in migrations:
            try:
                await db.execute(f"ALTER TABLE devices ADD COLUMN {column} {column_type}")
                await db.commit()
            except Exception:
                pass  # Column already exists

        try:
            await db.execute("ALTER TABLE mesh_messages ADD COLUMN repeats INTEGER NOT NULL DEFAULT 0")
            await db.commit()
        except Exception:
            pass  # Column already exists (message board repeat count, 2.0)
        # Mesh 2: a MeshCore message's path (repeater key bytes, hex, comma
        # separated), a node's hardware and its last telemetry.
        for table, column, column_type in (
                ("mesh_messages", "path", "TEXT"), ("mesh_nodes", "hw", "TEXT"),
                ("mesh_nodes", "battery", "REAL"), ("mesh_nodes", "voltage", "REAL"),
                ("mesh_nodes", "ch_util", "REAL"), ("mesh_nodes", "air_util", "REAL"),
                ("mesh_nodes", "temp", "REAL"), ("mesh_nodes", "humidity", "REAL"),
                ("mesh_nodes", "uptime", "REAL"), ("mesh_nodes", "telemetry_at", "TEXT")):
            try:
                await db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {column_type}")
                await db.commit()
            except Exception:
                pass  # Column already exists
        for column, column_type in (("zone", "TEXT"), ("ring", "TEXT"), ("rssi_offsets", "TEXT")):
            try:
                await db.execute(f"ALTER TABLE ears ADD COLUMN {column} {column_type}")
                await db.commit()
            except Exception:
                pass  # Column already exists (perimeter zones, 2.0)
        group_migrations = [
            ("parent_id", "INTEGER REFERENCES device_groups(id)"),
        ]
        for column, column_type in group_migrations:
            try:
                await db.execute(f"ALTER TABLE device_groups ADD COLUMN {column} {column_type}")
                await db.commit()
            except Exception:
                pass  # Column already exists

        # devices.identity_id is looked up via 3 correlated subqueries on
        # every paginated device-list request (identity_mac_count/
        # identity_total_sightings/identity_first_seen) -- without an
        # index this degrades from milliseconds to well over a minute
        # once the devices table grows into the tens of thousands of
        # rows, since each subquery falls back to a full table scan.
        # Added after the column itself via ALTER TABLE above, so this
        # runs last to guarantee the column exists first.
        await db.execute("CREATE INDEX IF NOT EXISTS idx_devices_identity_id ON devices(identity_id)")
        # Category views filter on group_id; without this every category click
        # scanned the whole devices table (~0.5 s for 25k devices on a Pi 3,
        # ~15 ms with the index).
        await db.execute("CREATE INDEX IF NOT EXISTS idx_devices_group_id ON devices(group_id)")

        # devices.randomized: rebuilt triggers (so a change to the rule takes
        # effect on the next start), a backfill for rows written before the
        # column existed, and an index matching the default list order.
        randomized_new = _randomized_mac_sql("NEW.mac")
        await db.execute("DROP TRIGGER IF EXISTS devices_randomized_insert")
        await db.execute("DROP TRIGGER IF EXISTS devices_randomized_update")
        await db.execute(
            f"""CREATE TRIGGER devices_randomized_insert AFTER INSERT ON devices
            BEGIN UPDATE devices SET randomized = CASE WHEN {randomized_new} THEN 1 ELSE 0 END
            WHERE mac = NEW.mac; END"""
        )
        await db.execute(
            f"""CREATE TRIGGER devices_randomized_update AFTER UPDATE OF mac ON devices
            BEGIN UPDATE devices SET randomized = CASE WHEN {randomized_new} THEN 1 ELSE 0 END
            WHERE mac = NEW.mac; END"""
        )
        randomized_row = _randomized_mac_sql("mac")
        await db.execute(
            f"UPDATE devices SET randomized = CASE WHEN {randomized_row} THEN 1 ELSE 0 END "
            f"WHERE randomized != CASE WHEN {randomized_row} THEN 1 ELSE 0 END"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_devices_randomized_last_seen "
            "ON devices(randomized, COALESCE(last_seen, ''))"
        )

        await db.commit()


def _parse_device_row(row) -> Device:
    """Parse a database row into a Device object."""
    keys = row.keys()

    # Parse service_uuids from JSON
    service_uuids = []
    if "service_uuids" in keys and row["service_uuids"]:
        try:
            service_uuids = json.loads(row["service_uuids"])
        except (json.JSONDecodeError, TypeError):
            pass
    # Malformed adverts are counted, not stored as a tag (older rows may
    # still carry it). The tag is put back only for a device that keeps
    # sending them, so one broken packet never makes an attack tool.
    service_uuids = [u for u in service_uuids if u != MALFORMED_TAG]
    malformed_hits = (row["malformed_hits"] if "malformed_hits" in keys else 0) or 0
    if malformed_is_repeated(malformed_hits, row["total_sightings"] or 0):
        service_uuids.append(MALFORMED_TAG)

    # Parse manufacturer_data from JSON (company_id -> hex string -> bytes)
    manufacturer_data = {}
    if "manufacturer_data" in keys and row["manufacturer_data"]:
        try:
            raw = json.loads(row["manufacturer_data"])
            manufacturer_data = {int(k): bytes.fromhex(v) for k, v in raw.items()}
        except (json.JSONDecodeError, TypeError, ValueError):
            pass

    # Parse service_data from JSON (service UUID -> hex string -> bytes)
    service_data = {}
    if "service_data" in keys and row["service_data"]:
        try:
            raw = json.loads(row["service_data"])
            service_data = {k: bytes.fromhex(v) for k, v in raw.items()}
        except (json.JSONDecodeError, TypeError, ValueError):
            pass

    apple_activity = None
    if "apple_activity" in keys and row["apple_activity"]:
        try:
            apple_activity = json.loads(row["apple_activity"])
        except (json.JSONDecodeError, TypeError):
            pass

    samsung_status = None
    if "samsung_status" in keys and row["samsung_status"]:
        try:
            samsung_status = json.loads(row["samsung_status"])
        except (json.JSONDecodeError, TypeError):
            pass

    fastpair_battery = None
    if "fastpair_battery" in keys and row["fastpair_battery"]:
        try:
            fastpair_battery = json.loads(row["fastpair_battery"])
        except (json.JSONDecodeError, TypeError):
            pass

    drone_state = None
    if "drone_state" in keys and row["drone_state"]:
        try:
            drone_state = json.loads(row["drone_state"])
        except (json.JSONDecodeError, TypeError):
            pass

    rf_state = None
    if "rf_state" in keys and row["rf_state"]:
        try:
            rf_state = json.loads(row["rf_state"])
        except (json.JSONDecodeError, TypeError):
            pass

    dult_state = None
    if "dult_state" in keys and row["dult_state"]:
        try:
            dult_state = json.loads(row["dult_state"])
        except (json.JSONDecodeError, TypeError):
            pass

    adv_state = None
    if "adv_state" in keys and row["adv_state"]:
        try:
            adv_state = json.loads(row["adv_state"])
        except (json.JSONDecodeError, TypeError):
            pass

    return Device(
        mac=row["mac"],
        vendor=row["vendor"],
        friendly_name=row["friendly_name"],
        device_type=row["device_type"] if "device_type" in keys else None,
        auto_type=row["auto_type"] if "auto_type" in keys else None,
        auto_confidence=row["auto_confidence"] if "auto_confidence" in keys else None,
        manual_confidence=row["manual_confidence"] if "manual_confidence" in keys else None,
        ignored=bool(row["ignored"]),
        watched=bool(row["watched"]) if "watched" in keys else False,
        first_seen=datetime.fromisoformat(row["first_seen"]) if row["first_seen"] else None,
        last_seen=datetime.fromisoformat(row["last_seen"]) if row["last_seen"] else None,
        total_sightings=row["total_sightings"],
        service_uuids=service_uuids,
        manufacturer_data=manufacturer_data,
        service_data=service_data,
        name_conflict_at=datetime.fromisoformat(row["name_conflict_at"]) if "name_conflict_at" in keys and row["name_conflict_at"] else None,
        name_conflict_name=row["name_conflict_name"] if "name_conflict_name" in keys else None,
        bt_type=row["bt_type"] if "bt_type" in keys and row["bt_type"] else "ble",
        device_class=row["device_class"] if "device_class" in keys else None,
        appearance=row["appearance"] if "appearance" in keys else None,
        group_id=row["group_id"] if "group_id" in keys else None,
        notes=row["notes"] if "notes" in keys else None,
        new_device_notified=bool(row["new_device_notified"]) if "new_device_notified" in keys else True,
        notify_arrive=row["notify_arrive"] if "notify_arrive" in keys else None,
        notify_arrive_expires_at=(
            datetime.fromisoformat(row["notify_arrive_expires_at"])
            if "notify_arrive_expires_at" in keys and row["notify_arrive_expires_at"] else None
        ),
        notify_depart=row["notify_depart"] if "notify_depart" in keys else None,
        notify_depart_expires_at=(
            datetime.fromisoformat(row["notify_depart_expires_at"])
            if "notify_depart_expires_at" in keys and row["notify_depart_expires_at"] else None
        ),
        last_rssi=row["last_rssi"] if "last_rssi" in keys else None,
        identity_id=row["identity_id"] if "identity_id" in keys else None,
        identity_link_method=row["identity_link_method"] if "identity_link_method" in keys else None,
        identity_mac_count=row["identity_mac_count"] if "identity_mac_count" in keys else None,
        identity_total_sightings=row["identity_total_sightings"] if "identity_total_sightings" in keys else None,
        identity_first_seen=(
            datetime.fromisoformat(row["identity_first_seen"])
            if "identity_first_seen" in keys and row["identity_first_seen"] else None
        ),
        apple_activity=apple_activity,
        apple_activity_at=(
            datetime.fromisoformat(row["apple_activity_at"])
            if "apple_activity_at" in keys and row["apple_activity_at"] else None
        ),
        samsung_status=samsung_status,
        samsung_status_at=(
            datetime.fromisoformat(row["samsung_status_at"])
            if "samsung_status_at" in keys and row["samsung_status_at"] else None
        ),
        fastpair_battery=fastpair_battery,
        fastpair_battery_at=(
            datetime.fromisoformat(row["fastpair_battery_at"])
            if "fastpair_battery_at" in keys and row["fastpair_battery_at"] else None
        ),
        drone_state=drone_state,
        drone_state_at=(
            datetime.fromisoformat(row["drone_state_at"])
            if "drone_state_at" in keys and row["drone_state_at"] else None
        ),
        rf_state=rf_state,
        rf_state_at=(
            datetime.fromisoformat(row["rf_state_at"])
            if "rf_state_at" in keys and row["rf_state_at"] else None
        ),
        dult_state=dult_state,
        dult_state_at=(
            datetime.fromisoformat(row["dult_state_at"])
            if "dult_state_at" in keys and row["dult_state_at"] else None
        ),
        adv_state=adv_state,
        adv_state_at=(
            datetime.fromisoformat(row["adv_state_at"])
            if "adv_state_at" in keys and row["adv_state_at"] else None
        ),
    )


async def get_device(mac: str) -> Optional[Device]:
    """Get a device by MAC address."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT d.*,
                (SELECT COUNT(*) FROM devices d2 WHERE d2.identity_id = d.identity_id) AS identity_mac_count,
                (SELECT SUM(d2.total_sightings) FROM devices d2 WHERE d2.identity_id = d.identity_id) AS identity_total_sightings,
                (SELECT MIN(d2.first_seen) FROM devices d2 WHERE d2.identity_id = d.identity_id) AS identity_first_seen
                FROM devices d WHERE d.mac = ?""",
            (mac,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return _parse_device_row(row)
            return None


async def get_all_devices(include_ignored: bool = True) -> list[Device]:
    """Get all devices."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT * FROM devices"
        if not include_ignored:
            query += " WHERE ignored = 0"
        query += " ORDER BY last_seen DESC"

        async with db.execute(query) as cursor:
            rows = await cursor.fetchall()
            return [_parse_device_row(row) for row in rows]


def _is_randomized_mac(mac: str) -> bool:
    """Python-side equivalent of _randomized_mac_sql, for call sites (like
    upsert_device's auto-attach check) that already have the value in hand
    and don't need a SQL round-trip."""
    parts = mac.split(":")
    if len(parts) != 6 or any(len(p) != 2 for p in parts):
        return False
    return parts[0][1].lower() in _RANDOMIZED_SECOND_NIBBLES


def _is_ble_rpa(mac: str) -> bool:
    """BLE resolvable private address: the top two bits of the first octet
    are 01 (0x40-0x7F). BLE marks a random address by its address type, not
    by the locally-administered bit _is_randomized_mac checks, so rotating
    devices (an LG soundbar hourly, a nameless Nest Hub every 15 min) were
    never linked to an identity. From PR #13 by sbsecops."""
    parts = mac.split(":")
    if len(parts) != 6 or any(len(p) != 2 for p in parts):
        return False
    try:
        return (int(parts[0], 16) & 0xC0) == 0x40
    except ValueError:
        return False


_OUI_PREFIXES: Optional[frozenset] = None
_OUI_LOADED_AT = 0.0


def _known_oui(mac: str) -> bool:
    """True when the MAC's first three bytes are assigned to a maker in the
    vendor lists the scanner keeps in DATA_DIR (IEEE via mac_vendor_lookup,
    maclookup.app). Reloaded at most once a day; no lists = nothing known."""
    global _OUI_PREFIXES, _OUI_LOADED_AT
    if _OUI_PREFIXES is None or time.time() - _OUI_LOADED_AT > 86400:
        from .config import DATA_DIR
        found = set()
        for name in ("mac-vendors.txt", "mac-vendors-maclookup.csv"):
            try:
                with open(DATA_DIR / name, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        m = re.match(r"\s*([0-9A-Fa-f]{2})[:\-]?([0-9A-Fa-f]{2})[:\-]?([0-9A-Fa-f]{2})", line)
                        if m:
                            found.add("".join(m.groups()).upper())
            except OSError:
                continue
        _OUI_PREFIXES, _OUI_LOADED_AT = frozenset(found), time.time()
    return mac.replace(":", "").replace("-", "")[:6].upper() in _OUI_PREFIXES


def _is_rotating(mac: str, bt_type: Optional[str] = "ble") -> bool:
    """A MAC that may be one rotation of a device, for identity linking only
    (never for hiding devices). A BLE RPA counts unless its first three
    bytes are assigned to a maker: fixed addresses (Apple and others) also
    start with 0x40-0x7F, and two different "iPhone"s must not be merged by
    name. The stored vendor column is no guide here: it is also filled from
    the advert's company ID."""
    if _is_randomized_mac(mac):
        return True
    return (bt_type or "ble") == "ble" and _is_ble_rpa(mac) and not _known_oui(mac)


def _randomized_mac_sql(column: str) -> str:
    """SQL expression for locally-administered (randomized) MAC addresses."""
    nibbles = ", ".join(f"'{n}'" for n in _RANDOMIZED_SECOND_NIBBLES)
    return (
        f"({column} GLOB '{_CANONICAL_MAC_GLOB}' "
        f"AND lower(substr({column}, 2, 1)) IN ({nibbles}))"
    )


_FIRST_SEEN_FILTER_HOURS = {"6h": 6, "12h": 12, "24h": 24, "48h": 48, "7d": 7 * 24, "30d": 30 * 24}


def _build_device_query_filters(
    include_ignored: bool,
    device_filter: str,
    search: Optional[str],
    exclude_randomized: bool,
    group_ids: Optional[list] = None,
    show_all: bool = False,
    hide_classified: bool = False,
    hide_grouped: bool = False,
    active_within_seconds: Optional[int] = None,
    first_seen_filter: Optional[str] = None,
    hide_nameless: bool = False,
    hide_apple: bool = False,
) -> tuple[str, list]:
    """Build WHERE clause and parameters for device list queries.

    first_seen_filter narrows to devices first seen within a given
    window -- "6h"/"12h"/"24h"/"48h"/"7d"/"30d" (the "First seen within"
    slider's 6 levels), surfacing genuinely new devices. Unrecognized/
    absent values apply no filter. Cutoffs are computed in Python (like
    active_within_seconds below) rather than via SQL datetime('now'),
    which is UTC and would drift against first_seen's local-time-
    formatted values.

    active_within_seconds, when given, restricts to devices last seen in
    that window (the "live/nearby now" view) and implies show_all -- a
    device currently in range is worth seeing regardless of category.

    group_ids, when given, restricts to devices whose group_id is in that
    set -- callers filtering by a category should pass that category's id
    plus its direct subcategories' ids so a click on a top-level category
    also picks up devices filed under its subcategories.

    show_all bypasses the default "uncategorized only" restriction below,
    for an explicit "show every device regardless of category" view --
    ignored if group_ids is also given (a specific category takes
    precedence).

    hide_classified and hide_grouped are two independent "hide
    categorized devices" toggles -- unlike the default triage-queue
    restriction below (which a search term or show_all bypasses), these
    always win, so the user can focus on Unknown/unfiled devices even
    while searching. Deliberately separate, not one combined toggle:
    a device can have a well-known Class (e.g. classify_device()
    recognized its company ID as a car-audio system) without the
    operator having reviewed and filed it into a Group yet -- that's
    still a device worth surfacing in triage, so hiding it just because
    BlueWatch auto-classified its type would hide genuinely new devices
    the operator hasn't actually looked at. hide_classified hides
    devices with a known device_type; hide_grouped hides devices
    already filed into a Group; either, both, or neither can be on."""
    conditions: list[str] = []
    params: list = []

    if not include_ignored:
        conditions.append("d.ignored = 0")

    if exclude_randomized:
        conditions.append("d.randomized = 0")

    filter_key = (device_filter or "all").strip().lower()
    if filter_key == "watched":
        conditions.append("d.watched = 1")
    elif filter_key in _DEVICE_FILTER_TYPES:
        filter_types = _DEVICE_FILTER_TYPES[filter_key]
        placeholders = ", ".join("?" for _ in filter_types)
        conditions.append(f"COALESCE(d.device_type, d.auto_type, 'unknown') IN ({placeholders})")
        params.extend(filter_types)

    search_value = (search or "").strip()

    if hide_classified or hide_grouped:
        sub_conditions = []
        if hide_classified:
            sub_conditions.append("COALESCE(d.device_type, d.auto_type, 'unknown') = 'unknown'")
        if hide_grouped:
            sub_conditions.append("d.group_id IS NULL")
        conditions.append(" AND ".join(sub_conditions))
    elif group_ids:
        placeholders = ", ".join("?" for _ in group_ids)
        conditions.append(f"d.group_id IN ({placeholders})")
        params.extend(group_ids)
    elif not show_all and not search_value and not active_within_seconds:
        # No explicit category selected and no search text -- the main
        # list is the triage queue, so once a device has been sorted into
        # any category it drops out of here and only shows up under that
        # category. A text search should always search everything so
        # nothing is hidden from the results.
        conditions.append("d.group_id IS NULL")

    if active_within_seconds:
        cutoff = (datetime.now() - timedelta(seconds=active_within_seconds)).isoformat()
        conditions.append("d.last_seen >= ?")
        params.append(cutoff)

    if first_seen_filter in _FIRST_SEEN_FILTER_HOURS:
        cutoff = (datetime.now() - timedelta(hours=_FIRST_SEEN_FILTER_HOURS[first_seen_filter])).isoformat()
        conditions.append("d.first_seen >= ?")
        params.append(cutoff)

    # Collapse identity-clustered MAC-rotation siblings to a single
    # representative row (the most recently seen MAC in the group) --
    # devices with no identity_id are unaffected.
    # The representatives are worked out once per query (a window over the
    # few thousand linked rows), not with a sorted subquery for every row.
    conditions.append(
        "(d.identity_id IS NULL OR d.mac IN ("
        "SELECT mac FROM (SELECT mac, ROW_NUMBER() OVER ("
        "PARTITION BY identity_id ORDER BY last_seen DESC, mac DESC) AS rn "
        "FROM devices WHERE identity_id IS NOT NULL) WHERE rn = 1))"
    )

    if hide_apple:
        # Apple devices, by vendor, by an "Apple ..." identifier, or by Apple's
        # Bluetooth company ID (0x004C = 76) in the advertisement. Watched and
        # categorized devices are never hidden this way.
        conditions.append(
            "NOT ((COALESCE(d.vendor, '') LIKE 'Apple%' OR COALESCE(d.friendly_name, '') LIKE 'Apple%' "
            "OR COALESCE(d.manufacturer_data, '') LIKE '%\"76\": %') "
            "AND d.watched = 0 AND d.group_id IS NULL)"
        )

    if hide_nameless:
        # Unknown devices with neither an identifier nor a vendor: nothing to go
        # on. Watched and categorized devices are never hidden this way.
        conditions.append(
            "NOT (COALESCE(d.device_type, d.auto_type, 'unknown') = 'unknown' "
            "AND TRIM(COALESCE(d.friendly_name, '')) = '' AND TRIM(COALESCE(d.vendor, '')) = '' "
            "AND d.watched = 0 AND d.group_id IS NULL)"
        )

    if search_value:
        wildcard = f"%{search_value}%"
        conditions.append(
            "(d.mac LIKE ? OR COALESCE(d.vendor, '') LIKE ? OR COALESCE(d.friendly_name, '') LIKE ?)"
        )
        params.extend([wildcard, wildcard, wildcard])

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    return where_clause, params


_DEVICE_SORT_MAP = {
    "class": "COALESCE(d.device_type, d.auto_type, 'unknown')",
    "mac": "d.mac",
    "vendor": "COALESCE(d.vendor, '')",
    "identifier": "COALESCE(d.friendly_name, '')",
    "sightings": "d.total_sightings",
    "last_seen": "COALESCE(d.last_seen, '')",
    "first_seen": "COALESCE(d.first_seen, '')",
    # Known the longest: first to last seen (Fieldwatch's "Longest heard").
    "longest": "COALESCE(julianday(substr(d.last_seen, 1, 19)) - julianday(substr(d.first_seen, 1, 19)), -1)",
    "rssi": "(SELECT s.rssi FROM sightings s WHERE s.mac = d.mac ORDER BY s.timestamp DESC LIMIT 1)",
    "group": "COALESCE(g.name, '')",
}


async def get_devices_page(
    page: int = 1,
    page_size: int = 50,
    include_ignored: bool = True,
    device_filter: str = "all",
    search: Optional[str] = None,
    sort_column: str = "last_seen",
    sort_direction: str = "desc",
    exclude_randomized: bool = True,
    group_ids: Optional[list] = None,
    show_all: bool = False,
    hide_classified: bool = False,
    hide_grouped: bool = False,
    active_within_seconds: Optional[int] = None,
    first_seen_filter: Optional[str] = None,
    hide_nameless: bool = False,
    hide_apple: bool = False,
) -> tuple[list[Device], int]:
    """Get a single page of devices and total count for the current query."""
    safe_page = max(1, page)
    safe_page_size = max(1, min(page_size, 500))
    offset = (safe_page - 1) * safe_page_size

    sort_expr = _DEVICE_SORT_MAP.get(sort_column, _DEVICE_SORT_MAP["last_seen"])
    direction = "ASC" if str(sort_direction).lower() == "asc" else "DESC"

    where_clause, params = _build_device_query_filters(
        include_ignored=include_ignored,
        device_filter=device_filter,
        search=search,
        exclude_randomized=exclude_randomized,
        group_ids=group_ids,
        show_all=show_all,
        active_within_seconds=active_within_seconds,
        hide_classified=hide_classified,
        hide_grouped=hide_grouped,
        first_seen_filter=first_seen_filter,
        hide_nameless=hide_nameless,
        hide_apple=hide_apple,
    )

    base_query = "FROM devices d LEFT JOIN device_groups g ON g.id = d.group_id"
    if sort_column == "rssi":
        order_clause = f" ORDER BY ({sort_expr}) IS NULL ASC, {sort_expr} {direction}, d.mac ASC"
    else:
        order_clause = f" ORDER BY {sort_expr} {direction}, d.mac ASC"

    async with _connect() as db:
        db.row_factory = aiosqlite.Row

        async with db.execute(
            f"SELECT COUNT(*) AS total {base_query}{where_clause}",
            params,
        ) as cursor:
            count_row = await cursor.fetchone()
            total = int(count_row["total"]) if count_row else 0

        page_params = [*params, safe_page_size, offset]
        async with db.execute(
            # Pick the page first and only then compute the per-device
            # subqueries, so they run for one page of rows, not every device
            # that matches the filter.
            f"""SELECT d.*,
                -- LAN hosts never carry an RSSI, and walking their thousands of
                -- NULL rows took ~75 ms per host on a Pi.
                CASE WHEN d.bt_type = 'lan' THEN NULL ELSE
                    (SELECT s.rssi FROM sightings s WHERE s.mac = d.mac AND s.rssi IS NOT NULL ORDER BY s.timestamp DESC LIMIT 1)
                END AS last_rssi,
                (SELECT COUNT(*) FROM devices d2 WHERE d2.identity_id = d.identity_id) AS identity_mac_count,
                (SELECT SUM(d2.total_sightings) FROM devices d2 WHERE d2.identity_id = d.identity_id) AS identity_total_sightings,
                (SELECT MIN(d2.first_seen) FROM devices d2 WHERE d2.identity_id = d.identity_id) AS identity_first_seen
                FROM (
                    SELECT d.* {base_query}{where_clause}{order_clause} LIMIT ? OFFSET ?
                ) d""",
            page_params,
        ) as cursor:
            rows = await cursor.fetchall()
            return ([_parse_device_row(row) for row in rows], total)


def _days_ago(days: float) -> str:
    """A cutoff N days back, in the same naive local ISO form as the stored
    timestamps. SQLite's datetime('now', ...) is UTC with a space instead of
    a T, so comparing it with stored values as text was wrong twice over."""
    return (datetime.now() - timedelta(days=days)).isoformat()


async def get_devices_export(
    include_ignored: bool = True,
    device_filter: str = "all",
    search: Optional[str] = None,
    sort_column: str = "last_seen",
    sort_direction: str = "desc",
    exclude_randomized: bool = True,
) -> list[Device]:
    """Return every device matching the query (no pagination), for CSV export."""
    sort_expr = _DEVICE_SORT_MAP.get(sort_column, _DEVICE_SORT_MAP["last_seen"])
    direction = "ASC" if str(sort_direction).lower() == "asc" else "DESC"

    where_clause, params = _build_device_query_filters(
        include_ignored=include_ignored,
        device_filter=device_filter,
        search=search,
        exclude_randomized=exclude_randomized,
        show_all=True,  # export is a deliberate, explicit action -- always a complete picture, categorized devices included
    )

    base_query = "FROM devices d LEFT JOIN device_groups g ON g.id = d.group_id"
    if sort_column == "rssi":
        order_clause = f" ORDER BY ({sort_expr}) IS NULL ASC, {sort_expr} {direction}, d.mac ASC"
    else:
        order_clause = f" ORDER BY {sort_expr} {direction}, d.mac ASC"

    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            f"SELECT d.* {base_query}{where_clause}{order_clause}",
            params,
        ) as cursor:
            rows = await cursor.fetchall()
            return [_parse_device_row(row) for row in rows]


async def get_sightings_for_export(
    macs: list[str],
    days: Optional[int] = None,
) -> list[dict]:
    """Return every raw sighting (mac, timestamp, rssi) for the given devices.

    This is the un-aggregated detail behind the device export: one record per
    actual contact, not a summary. ``days`` limits to the last N days when set;
    the default (None) exports the full history. Sightings are pulled in MAC
    chunks to stay within SQLite's bound-parameter limit on large exports and
    returned ordered by MAC then time.
    """
    if not macs:
        return []

    rows_out: list[dict] = []
    chunk = 400  # well under SQLite's default bound-parameter limit

    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        for start in range(0, len(macs), chunk):
            subset = macs[start:start + chunk]
            placeholders = ", ".join("?" for _ in subset)
            where = f"mac IN ({placeholders})"
            params: list = list(subset)
            if days is not None:
                where += " AND timestamp > ?"
                params.append(_days_ago(days))

            async with db.execute(
                f"""
                SELECT mac, timestamp, rssi FROM sightings
                WHERE {where}
                ORDER BY mac ASC, timestamp ASC
                """,
                params,
            ) as cursor:
                async for row in cursor:
                    rows_out.append({
                        "mac": row["mac"],
                        "timestamp": row["timestamp"],
                        "rssi": row["rssi"],
                    })

    return rows_out


_DASH_STATS_TTL = 5.0  # seconds
_dash_stats_cache: dict = {}  # include_ignored -> (monotonic time, stats)


async def get_dashboard_stats(include_ignored: bool = True) -> dict:
    """Dashboard stats, cached for a few seconds. The query scans the whole
    devices table (~0.5 s on a Raspberry Pi with 25k devices) and every
    /api/devices call, including each live-refresh, used to run it."""
    cached = _dash_stats_cache.get(include_ignored)
    if cached and time.monotonic() - cached[0] < _DASH_STATS_TTL:
        return cached[1]
    stats = await _compute_dashboard_stats(include_ignored)
    _dash_stats_cache[include_ignored] = (time.monotonic(), stats)
    return stats


async def _compute_dashboard_stats(include_ignored: bool = True) -> dict:
    """Get dashboard stats and server-side filter counts without loading all rows."""
    now = datetime.now()
    today_start = datetime.combine(now.date(), datetime.min.time())
    one_hour_ago = now - timedelta(hours=1)

    randomized_sql = "d.randomized"
    where_clause = "" if include_ignored else "WHERE d.ignored = 0"

    # The `flagged` CTE reads each row once; MATERIALIZED stops the planner
    # from re-evaluating it in every SUM(CASE...) branch. The randomized flag
    # is a stored column (kept by a trigger), not the GLOB test it used to be.
    query = f"""
        WITH flagged AS MATERIALIZED (
            SELECT d.last_seen, d.first_seen, d.watched, COALESCE(d.device_type, d.auto_type) AS device_type,
                   {randomized_sql} AS is_randomized
            FROM devices d
            {where_clause}
        )
        SELECT
            SUM(CASE WHEN NOT is_randomized THEN 1 ELSE 0 END) AS total,
            SUM(CASE WHEN is_randomized THEN 1 ELSE 0 END) AS randomized_count,
            SUM(CASE WHEN NOT is_randomized AND last_seen >= ? THEN 1 ELSE 0 END) AS active_today,
            SUM(CASE WHEN NOT is_randomized AND first_seen >= ? THEN 1 ELSE 0 END) AS new_past_hour,
            SUM(CASE WHEN NOT is_randomized AND watched = 1 THEN 1 ELSE 0 END) AS watched_count,
            SUM(CASE WHEN NOT is_randomized AND COALESCE(device_type, 'unknown') = 'phone' THEN 1 ELSE 0 END) AS phone_count,
            SUM(CASE WHEN NOT is_randomized AND COALESCE(device_type, 'unknown') IN ('laptop', 'computer') THEN 1 ELSE 0 END) AS laptop_count,
            SUM(CASE WHEN NOT is_randomized AND COALESCE(device_type, 'unknown') IN ('audio', 'speaker') THEN 1 ELSE 0 END) AS audio_count,
            SUM(CASE WHEN NOT is_randomized AND COALESCE(device_type, 'unknown') = 'smart' THEN 1 ELSE 0 END) AS smart_count,
            SUM(CASE WHEN NOT is_randomized AND COALESCE(device_type, 'unknown') = 'unknown' THEN 1 ELSE 0 END) AS unknown_count
        FROM flagged
    """

    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(query, (today_start.isoformat(), one_hour_ago.isoformat())) as cursor:
            row = await cursor.fetchone()

    if not row:
        return {
            "total": 0,
            "randomized_count": 0,
            "active_today": 0,
            "new_past_hour": 0,
            "filter_counts": {"all": 0, "watched": 0, "phone": 0, "laptop": 0, "audio": 0, "smart": 0, "unknown": 0},
        }

    total = int(row["total"] or 0)
    filter_counts = {
        "all": total,
        "watched": int(row["watched_count"] or 0),
        "phone": int(row["phone_count"] or 0),
        "laptop": int(row["laptop_count"] or 0),
        "audio": int(row["audio_count"] or 0),
        "smart": int(row["smart_count"] or 0),
        "unknown": int(row["unknown_count"] or 0),
    }

    return {
        "total": total,
        "randomized_count": int(row["randomized_count"] or 0),
        "active_today": int(row["active_today"] or 0),
        "new_past_hour": int(row["new_past_hour"] or 0),
        "filter_counts": filter_counts,
    }


async def get_global_stats(include_ignored: bool = True) -> dict:
    """Get global device totals without loading full row data."""
    today_start = datetime.combine(datetime.now().date(), datetime.min.time()).isoformat()
    where_clause = "" if include_ignored else "WHERE ignored = 0"

    query = f"""
        SELECT
            COUNT(*) AS total_devices,
            SUM(CASE WHEN last_seen >= ? THEN 1 ELSE 0 END) AS active_today,
            SUM(total_sightings) AS total_sightings
        FROM devices
        {where_clause}
    """

    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(query, (today_start,)) as cursor:
            row = await cursor.fetchone()

    if not row:
        return {"total_devices": 0, "active_today": 0, "total_sightings": 0}

    return {
        "total_devices": int(row["total_devices"] or 0),
        "active_today": int(row["active_today"] or 0),
        "total_sightings": int(row["total_sightings"] or 0),
    }


async def get_day_ring(most_seen_macs: list[str], usual_days: int = 7, now: Optional[datetime] = None) -> dict:
    """Per-hour figures for the dashboard's day ring (2.0): devices heard
    each hour today against the median of the same hour over the last
    `usual_days` days (hourly_seen), new devices per hour (first_seen),
    people per hour (the highest 10-minute Crowd count), which of the given
    most-seen devices were around each hour, and today's priority alerts."""
    now = now or datetime.now()
    day = now.date()
    t0 = f"{day.isoformat()}T00"
    t1 = f"{(day + timedelta(days=1)).isoformat()}T00"
    u0 = f"{(day - timedelta(days=usual_days)).isoformat()}T00"
    start = datetime.combine(day, datetime.min.time())
    today = [0] * 24
    per_day: dict[str, list[int]] = {}
    fresh = [0] * 24
    people = [None] * 24
    presence: dict[str, list[bool]] = {m: [False] * 24 for m in most_seen_macs}
    async with _connect() as db:
        async with db.execute(
            "SELECT substr(hour, 1, 10), CAST(substr(hour, 12, 2) AS INTEGER), COUNT(*) FROM hourly_seen "
            "WHERE hour >= ? AND hour < ? GROUP BY 1, 2", (u0, t1),
        ) as cursor:
            for d, h, n in await cursor.fetchall():
                if h is None or not 0 <= h < 24:
                    continue
                if d == day.isoformat():
                    today[h] = n
                else:
                    per_day.setdefault(d, [0] * 24)[h] = n
        async with db.execute(
            "SELECT CAST(substr(first_seen, 12, 2) AS INTEGER), COUNT(*) FROM devices WHERE first_seen >= ? GROUP BY 1",
            (start.isoformat(),),
        ) as cursor:
            for h, n in await cursor.fetchall():
                if h is not None and 0 <= h < 24:
                    fresh[h] = n
        async with db.execute(
            "SELECT CAST(substr(bucket, 12, 2) AS INTEGER), MAX(people) FROM crowd_buckets "
            "WHERE minutes = 10 AND bucket >= ? GROUP BY 1", (start.isoformat(timespec="minutes"),),
        ) as cursor:
            for h, n in await cursor.fetchall():
                if h is not None and 0 <= h < 24:
                    people[h] = n
        if most_seen_macs:
            marks = ",".join("?" for _ in most_seen_macs)
            async with db.execute(
                f"SELECT mac, CAST(substr(hour, 12, 2) AS INTEGER) FROM hourly_seen WHERE hour >= ? AND hour < ? AND mac IN ({marks})",
                (t0, t1, *most_seen_macs),
            ) as cursor:
                for mac, h in await cursor.fetchall():
                    if mac in presence and h is not None and 0 <= h < 24:
                        presence[mac][h] = True
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT a.id, a.mac, a.device_type, a.reason, a.first_seen, a.dismissed_at, d.friendly_name, d.vendor "
            "FROM type_alerts a LEFT JOIN devices d ON d.mac = a.mac WHERE a.first_seen >= ? ORDER BY a.first_seen",
            (start.isoformat(),),
        ) as cursor:
            alerts = [dict(r) for r in await cursor.fetchall()]
    usual = []
    for h in range(24):
        vals = sorted(v[h] for v in per_day.values())
        usual.append(vals[len(vals) // 2] if vals else None)
    for a in alerts:
        try:
            a["hour"] = datetime.fromisoformat(a["first_seen"]).hour
        except (TypeError, ValueError):
            a["hour"] = None
    return {
        "hour": now.hour,
        "minute": now.minute,
        "hours": [{"h": h, "today": today[h] if h <= now.hour else None, "usual": usual[h],
                   "new": fresh[h] if h <= now.hour else None, "people": people[h]} for h in range(24)],
        "presence": presence,
        "alerts": alerts,
    }


async def get_device_day_profile(mac: str, days: int = 30, now: Optional[datetime] = None) -> dict:
    """Device Details 2.0 ring: for each hour of the day over the last
    `days` days, on which days this device (and the other addresses linked to
    it as one identity) was heard, its average signal per day, and the
    range. From sightings, which pruning may have thinned out."""
    now = now or datetime.now()
    first_day = (now - timedelta(days=days - 1)).date()
    async with _connect() as db:
        async with db.execute(
            "SELECT mac FROM devices WHERE identity_id IS NOT NULL AND identity_id = "
            "(SELECT identity_id FROM devices WHERE mac = ?)", (mac,),
        ) as cursor:
            macs = [r[0] for r in await cursor.fetchall()] or [mac]
        if mac not in macs:
            macs.append(mac)
        marks = ",".join("?" for _ in macs)
        async with db.execute(
            "SELECT substr(timestamp, 1, 10), CAST(substr(timestamp, 12, 2) AS INTEGER), "
            "AVG(rssi), MIN(rssi), MAX(rssi), COUNT(*) FROM sightings "
            f"WHERE mac IN ({marks}) AND timestamp >= ? GROUP BY 1, 2",
            (*macs, first_day.isoformat()),
        ) as cursor:
            rows = await cursor.fetchall()
    day_index = {(first_day + timedelta(days=i)).isoformat(): i for i in range(days)}
    hours = [{"h": h, "present": [False] * days, "rssi": [None] * days, "lo": None, "hi": None, "sightings": 0}
             for h in range(24)]
    for d, h, avg, lo, hi, n in rows:
        i = day_index.get(d)
        if i is None or h is None or not 0 <= h < 24:
            continue
        o = hours[h]
        o["present"][i] = True
        o["rssi"][i] = round(avg) if avg is not None else None
        o["sightings"] += n
        if lo is not None:
            o["lo"] = lo if o["lo"] is None else min(o["lo"], lo)
        if hi is not None:
            o["hi"] = hi if o["hi"] is None else max(o["hi"], hi)
    for o in hours:
        vals = sorted(v for v in o["rssi"] if v is not None)
        o["days"] = sum(o["present"])
        o["median"] = vals[len(vals) // 2] if vals else None
        o["per_day"] = round(o["sightings"] / o["days"]) if o["days"] else 0
    return {"days": days, "first_day": first_day.isoformat(), "hour": now.hour, "minute": now.minute,
            "addresses": len(macs), "hours": hours}


async def get_live_stats(active_within_seconds: int, most_seen_limit: int = 5) -> dict:
    """Stats for the "nearby now" live view: how many devices are currently
    in range (last seen within the window), and the currently-active
    devices with the most sightings overall -- the ones that are always
    around, not just whichever has the strongest signal this instant."""
    cutoff = (datetime.now() - timedelta(seconds=active_within_seconds)).isoformat()

    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT COUNT(*) AS total_devices FROM devices") as cursor:
            total_row = await cursor.fetchone()

        async with db.execute(
            "SELECT COUNT(*) AS active_now FROM devices WHERE last_seen >= ?",
            (cutoff,),
        ) as cursor:
            active_row = await cursor.fetchone()

        # Two counts on purpose: the raw total includes privacy-randomized
        # MACs that rotate throughout the day (one physical device can look
        # like several "new" ones), while the fixed-only count is closer to
        # genuinely new physical devices -- showing both makes MAC rotation
        # visible rather than hiding it, which is useful in itself.
        today_start = datetime.combine(datetime.now().date(), datetime.min.time()).isoformat()
        async with db.execute(
            "SELECT COUNT(*) AS new_today FROM devices WHERE first_seen >= ?",
            (today_start,),
        ) as cursor:
            new_today_row = await cursor.fetchone()

        async with db.execute(
            f"SELECT COUNT(*) AS new_today_fixed FROM devices WHERE first_seen >= ? AND randomized = 0",
            (today_start,),
        ) as cursor:
            new_today_fixed_row = await cursor.fetchone()

        async with db.execute(
            """
            SELECT mac, vendor, friendly_name, total_sightings
            FROM devices
            WHERE last_seen >= ?
            ORDER BY total_sightings DESC, last_seen DESC
            LIMIT ?
            """,
            (cutoff, most_seen_limit),
        ) as cursor:
            top_rows = await cursor.fetchall()

    most_seen = [
        {
            "mac": row["mac"],
            "vendor": row["vendor"],
            "friendly_name": row["friendly_name"],
            "total_sightings": row["total_sightings"],
        }
        for row in top_rows
        if row["total_sightings"]
    ]

    return {
        "total_devices": int(total_row["total_devices"] or 0) if total_row else 0,
        "active_now": int(active_row["active_now"] or 0) if active_row else 0,
        "new_today": int(new_today_row["new_today"] or 0) if new_today_row else 0,
        "new_today_fixed": int(new_today_fixed_row["new_today_fixed"] or 0) if new_today_fixed_row else 0,
        "most_seen": most_seen,
    }


MALFORMED_TAG = "ble-sig:malformed"
MALFORMED_MIN_HITS = 3          # broken adverts before a device counts as sending them
MALFORMED_MIN_SHARE = 0.2       # ... and at least this share of its sightings


def malformed_is_repeated(hits: int, sightings: int) -> bool:
    """A fuzzer or crash tool sends broken adverts again and again; a normal
    device with one glitch (or a packet cut short on the way) does not."""
    return hits >= MALFORMED_MIN_HITS and hits >= MALFORMED_MIN_SHARE * max(sightings, 1)


class ExcludeList:
    """Full addresses or address blocks (first 3-5 bytes) never stored.
    Reloaded from settings by the daemon; lookups are in memory."""

    def __init__(self) -> None:
        self.full: set[str] = set()
        self.prefixes: tuple[str, ...] = ()
        self.text = ""

    def load(self, text: Optional[str]) -> None:
        self.text = text or ""
        full, pre = set(), []
        for line in self.text.splitlines():
            v = line.split("#", 1)[0].strip().upper().replace("-", ":")
            if not v:
                continue
            parts = v.split(":")
            if len(parts) == 6:
                full.add(v)
            elif 3 <= len(parts) <= 5 and all(len(p) == 2 for p in parts):
                pre.append(v + ":")
        self.full, self.prefixes = full, tuple(pre)

    def matches(self, mac: Optional[str]) -> bool:
        if not mac or not (self.full or self.prefixes):
            return False
        m = mac.upper()
        return m in self.full or m.startswith(self.prefixes)


EXCLUDE = ExcludeList()

# Live signal readings (radar, zones) skip never-store addresses too.
from . import livesignal as _livesignal  # noqa: E402
_livesignal.LiveSignal.skip = staticmethod(EXCLUDE.matches)


async def upsert_device(
    mac: str,
    vendor: Optional[str] = None,
    friendly_name: Optional[str] = None,
    rssi: Optional[int] = None,
    service_uuids: Optional[list[str]] = None,
    bt_type: str = "ble",
    device_class: Optional[int] = None,
    manufacturer_data: Optional[dict] = None,
    service_data: Optional[dict] = None,
    appearance: Optional[int] = None,
    rf_state: Optional[dict] = None,
) -> tuple[Device, bool]:
    """Insert or update a device and record a sighting.

    Returns tuple of (device, is_new) where is_new indicates first sighting.
    """
    from .classifier import identify_apple_model, decode_apple_activity, decode_samsung_status, identify_apple_unknown_label, identify_ibeacon_label, decode_drone_remote_id, decode_dult_state
    from .fastpair_models import identify_fastpair_device, decode_fastpair_battery
    from . import advdecode, company_identifiers

    # Config > Operations > Never store: a listed address or address block is
    # not written at all (nothing stored, nothing alerted).
    if EXCLUDE.matches(mac):
        return Device(mac=mac, friendly_name=friendly_name, ignored=True), False
    malformed = bool(service_uuids) and MALFORMED_TAG in service_uuids
    if malformed:
        service_uuids = [u for u in service_uuids if u != MALFORMED_TAG] or None

    now = datetime.now()
    uuids_json = json.dumps(service_uuids) if service_uuids else None
    mfg_json = (
        json.dumps({str(k): v.hex() for k, v in manufacturer_data.items()})
        if manufacturer_data else None
    )
    svc_data_json = (
        json.dumps({str(k): v.hex() for k, v in service_data.items()})
        if service_data else None
    )

    # Generic third-party Find My-network accessories consistently
    # broadcast this exact raw name -- not a real AirTag (Apple's own
    # AirTags normally advertise no custom name at all while in their
    # offline-finding state), just some accessory's own product string.
    # Relabeled for clarity at the operator's request; device_type stays
    # "tracker" from the genuine Find My protocol-byte match regardless.
    if friendly_name == "ING-Find My":
        friendly_name = "Apple Find My - ING"

    # AirPods/Beats broadcast a generic or empty local name, so Apple's
    # Continuity Proximity Pairing message (when present) is a better
    # source for friendly_name than the advertised name itself -- only
    # used as a fallback when there's no advertised name to use instead.
    apple_model = identify_apple_model(manufacturer_data) if manufacturer_data else None
    if not friendly_name and apple_model:
        friendly_name = apple_model[0]

    # Fast Pair devices broadcast a Model ID (service_data under 0xFE2C)
    # that resolves to an exact product name/manufacturer via the bundled
    # registry (fastpair_models.py) -- same only-fill-if-empty fallback
    # reasoning as the Apple model lookup above.
    fastpair_match = identify_fastpair_device(service_data) if service_data else None
    if fastpair_match:
        if not friendly_name:
            friendly_name = fastpair_match["name"]
        if not vendor and fastpair_match.get("manufacturer"):
            vendor = fastpair_match["manufacturer"]

    # Last-resort friendly_name fill: an Apple Continuity advert whose
    # message type(s) we don't decode into a name/model above -- still
    # worth surfacing as "Apple device (type 0xNN)" rather than leaving
    # the device nameless (see identify_apple_unknown_label's docstring).
    if not friendly_name and manufacturer_data:
        friendly_name = identify_ibeacon_label(manufacturer_data)
    if not friendly_name and manufacturer_data:
        unknown_label = identify_apple_unknown_label(manufacturer_data)
        if unknown_label:
            friendly_name = unknown_label

    # Live activity snapshot (screen on/idle/driving, etc.) -- overwritten
    # on every sighting rather than filled once, since it's transient
    # state, not a fixed property of the device. None (not an Apple
    # Nearby Info advertisement this cycle) leaves the stored value alone
    # rather than clearing it, so it still reflects the last time we did see one.
    apple_activity = decode_apple_activity(manufacturer_data) if manufacturer_data else None
    apple_activity_json = json.dumps(apple_activity) if apple_activity else None

    # Same live/overwritten-every-sighting treatment as apple_activity
    # above, for Samsung VD power state and Fast Pair battery levels.
    samsung_status = decode_samsung_status(manufacturer_data) if manufacturer_data else None
    samsung_status_json = json.dumps(samsung_status) if samsung_status else None

    fastpair_battery = decode_fastpair_battery(service_data) if service_data else None
    fastpair_battery_json = json.dumps(fastpair_battery) if fastpair_battery else None

    drone_state = decode_drone_remote_id(service_data) if service_data else None
    drone_state_json = json.dumps(drone_state) if drone_state else None

    dult_state = decode_dult_state(service_data) if service_data else None
    dult_state_json = json.dumps(dult_state) if dult_state else None

    # Open advertisement formats (BTHome, Matter, HomeKit, Find Hub,
    # SmartTag, Sidewalk, Microsoft Nearby Sharing, ...): same live,
    # overwritten-every-sighting treatment. A computer name from Nearby
    # Sharing or a HomeKit category also fills an empty friendly_name.
    adv_state = (advdecode.decode_adv_state(manufacturer_data, service_data, service_uuids, friendly_name)
                 if (manufacturer_data or service_data) else None)
    adv_state_json = json.dumps(adv_state) if adv_state else None
    if not friendly_name:
        friendly_name = advdecode.name_hint(adv_state)
    rf_state_json = json.dumps(rf_state) if rf_state else None

    # A cryptographic IRK match (if any key is configured and resolves this
    # address) is strictly stronger evidence than the advertised-name
    # heuristic below, so it's resolved first and takes precedence wherever
    # both would apply. Uses its own connection since it's a self-contained
    # read-mostly lookup, cheap even when no IRKs are configured (bails
    # immediately for non-randomized MACs).
    irk_identity_id = await resolve_irk_identity(mac)

    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        # Check if device exists
        async with db.execute("SELECT * FROM devices WHERE mac = ?", (mac,)) as cursor:
            existing = await cursor.fetchone()

        is_new = existing is None

        if existing:
            # Build update based on what we have
            updates = ["last_seen = ?", "total_sightings = total_sightings + 1"]
            params = [now.isoformat()]

            # Update friendly_name if we have one and device doesn't
            if friendly_name and not existing["friendly_name"]:
                updates.append("friendly_name = ?")
                params.append(friendly_name)
            elif friendly_name and existing["friendly_name"] and friendly_name != existing["friendly_name"]:
                # A single MAC address advertising a different name than it
                # did before is a real anomaly -- a device doesn't normally
                # rename itself mid-lifetime. Keep the original (sticky)
                # name as before, but record the conflicting name so it's
                # visible in the UI, e.g. as a possible spoofing/cloning
                # signal rather than silently ignored or silently swapped.
                updates.append("name_conflict_at = ?")
                params.append(now.isoformat())
                updates.append("name_conflict_name = ?")
                params.append(friendly_name)

            # Update vendor if we have one and device doesn't
            if vendor and not existing["vendor"]:
                updates.append("vendor = ?")
                params.append(vendor)
            elif not existing["vendor"]:
                # No vendor from this sighting (or OUI lookup never found
                # one) and none set yet -- check whether this device's
                # advertised name was previously taught to us via
                # set_device_vendor() (e.g. "P mesh" -> "Plejd"), so every
                # device sharing that name gets labeled automatically.
                lookup_name = friendly_name or existing["friendly_name"]
                mapped_vendor = None
                if lookup_name:
                    async with db.execute(
                        "SELECT vendor FROM name_vendor_map WHERE name = ? COLLATE NOCASE",
                        (lookup_name,),
                    ) as cursor:
                        mapped = await cursor.fetchone()
                    if mapped:
                        mapped_vendor = mapped["vendor"]
                if mapped_vendor:
                    updates.append("vendor = ?")
                    params.append(mapped_vendor)
                elif manufacturer_data:
                    # Last resort: the Bluetooth SIG company ID leading
                    # every manufacturer-data blob names who made the
                    # radio chip/stack -- a weak signal (covers a
                    # vendor's whole product line, not a specific
                    # device), but a real one straight from the device's
                    # own broadcast, unlike OUI lookup which has nothing
                    # to go on for a randomized MAC.
                    sig_vendor = company_identifiers.vendor_from_manufacturer_data(manufacturer_data)
                    if sig_vendor:
                        updates.append("vendor = ?")
                        params.append(sig_vendor)

            # Update/merge service_uuids if we have new ones
            if service_uuids:
                existing_uuids = []
                if "service_uuids" in existing.keys() and existing["service_uuids"]:
                    try:
                        existing_uuids = json.loads(existing["service_uuids"])
                    except (json.JSONDecodeError, TypeError):
                        pass
                # Merge UUIDs (keep unique)
                merged = [u for u in set(existing_uuids + service_uuids) if u != MALFORMED_TAG]
                updates.append("service_uuids = ?")
                params.append(json.dumps(merged))

            # Update/merge manufacturer_data if we have new company IDs (or
            # updated payloads for ones we already had -- firmware can
            # rotate the bytes, e.g. an AirTag's rolling identifier).
            if manufacturer_data:
                existing_mfg = {}
                if "manufacturer_data" in existing.keys() and existing["manufacturer_data"]:
                    try:
                        raw = json.loads(existing["manufacturer_data"])
                        existing_mfg = {str(k): v for k, v in raw.items()}
                    except (json.JSONDecodeError, TypeError):
                        pass
                existing_mfg.update({str(k): v.hex() for k, v in manufacturer_data.items()})
                updates.append("manufacturer_data = ?")
                params.append(json.dumps(existing_mfg))

            # Same merge behavior for service_data (Fast Pair's Model ID
            # under 0xFE2C, Eddystone frames, etc.)
            if service_data:
                existing_svc_data = {}
                if "service_data" in existing.keys() and existing["service_data"]:
                    try:
                        raw = json.loads(existing["service_data"])
                        existing_svc_data = {str(k): v for k, v in raw.items()}
                    except (json.JSONDecodeError, TypeError):
                        pass
                existing_svc_data.update({str(k): v.hex() for k, v in service_data.items()})
                updates.append("service_data = ?")
                params.append(json.dumps(existing_svc_data))

            # Update bt_type if we got classic BT info for a device we only had BLE for
            existing_bt_type = existing["bt_type"] if "bt_type" in existing.keys() else "ble"
            if bt_type == "classic" and existing_bt_type == "ble":
                updates.append("bt_type = ?")
                params.append("both")
            elif bt_type == "ble" and existing_bt_type == "classic":
                updates.append("bt_type = ?")
                params.append("both")

            # Update device_class if we have it and didn't before
            existing_device_class = existing["device_class"] if "device_class" in existing.keys() else None
            if device_class and not existing_device_class:
                updates.append("device_class = ?")
                params.append(device_class)

            # Same -- fill appearance once, don't chase re-advertised values
            existing_appearance = existing["appearance"] if "appearance" in existing.keys() else None
            if appearance is not None and existing_appearance is None:
                updates.append("appearance = ?")
                params.append(appearance)

            # Unlike every field above, this one is deliberately overwritten
            # on every sighting that has one -- it's live state, not a
            # fixed property to fill once.
            if apple_activity_json is not None:
                updates.append("apple_activity = ?")
                params.append(apple_activity_json)
                updates.append("apple_activity_at = ?")
                params.append(now.isoformat())

            if samsung_status_json is not None:
                updates.append("samsung_status = ?")
                params.append(samsung_status_json)
                updates.append("samsung_status_at = ?")
                params.append(now.isoformat())

            if fastpair_battery_json is not None:
                updates.append("fastpair_battery = ?")
                params.append(fastpair_battery_json)
                updates.append("fastpair_battery_at = ?")
                params.append(now.isoformat())

            if drone_state_json is not None:
                updates.append("drone_state = ?")
                params.append(drone_state_json)
                updates.append("drone_state_at = ?")
                params.append(now.isoformat())

            if rf_state_json is not None:
                updates.append("rf_state = ?")
                params.append(rf_state_json)
                updates.append("rf_state_at = ?")
                params.append(now.isoformat())

            if dult_state_json is not None:
                updates.append("dult_state = ?")
                params.append(dult_state_json)
                updates.append("dult_state_at = ?")
                params.append(now.isoformat())

            if adv_state_json is not None:
                updates.append("adv_state = ?")
                params.append(adv_state_json)
                updates.append("adv_state_at = ?")
                params.append(now.isoformat())

            # An IRK match always wins over whatever identity_id (if any)
            # the device already had -- it's a proof, not a guess.
            existing_identity_id = existing["identity_id"] if "identity_id" in existing.keys() else None
            if irk_identity_id is not None and irk_identity_id != existing_identity_id:
                updates.append("identity_id = ?")
                params.append(irk_identity_id)
                updates.append("identity_link_method = ?")
                params.append("irk")

            params.append(mac)
            await db.execute(
                f"UPDATE devices SET {', '.join(updates)} WHERE mac = ?",
                params
            )
        else:
            insert_vendor = vendor
            if not insert_vendor and friendly_name:
                # No vendor from the OUI lookup -- check if this advertised
                # name was previously taught to us (see set_device_vendor()).
                async with db.execute(
                    "SELECT vendor FROM name_vendor_map WHERE name = ? COLLATE NOCASE",
                    (friendly_name,),
                ) as cursor:
                    mapped = await cursor.fetchone()
                if mapped:
                    insert_vendor = mapped["vendor"]
            if not insert_vendor and manufacturer_data:
                # Last resort: Bluetooth SIG company ID from the device's
                # own manufacturer-data broadcast -- see the matching
                # comment on the UPDATE path above for why this is a
                # weak-but-real fallback for a randomized MAC.
                insert_vendor = company_identifiers.vendor_from_manufacturer_data(manufacturer_data)

            # Insert new device
            await db.execute(
                """
                INSERT INTO devices (mac, vendor, friendly_name, first_seen, last_seen, total_sightings, service_uuids, bt_type, device_class, manufacturer_data, service_data, appearance, new_device_notified, apple_activity, apple_activity_at, samsung_status, samsung_status_at, fastpair_battery, fastpair_battery_at, drone_state, drone_state_at, rf_state, rf_state_at, dult_state, dult_state_at, adv_state, adv_state_at)
                VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mac, insert_vendor, friendly_name, now.isoformat(), now.isoformat(), uuids_json, bt_type,
                    device_class, mfg_json, svc_data_json, appearance,
                    apple_activity_json, now.isoformat() if apple_activity_json else None,
                    samsung_status_json, now.isoformat() if samsung_status_json else None,
                    fastpair_battery_json, now.isoformat() if fastpair_battery_json else None,
                    drone_state_json, now.isoformat() if drone_state_json else None,
                    rf_state_json, now.isoformat() if rf_state_json else None,
                    dult_state_json, now.isoformat() if dult_state_json else None,
                    adv_state_json, now.isoformat() if adv_state_json else None,
                )
            )

            linked = False
            if irk_identity_id is not None:
                # Cryptographic IRK match -- definitive, skip the guesses below.
                await db.execute(
                    "UPDATE devices SET identity_id = ?, identity_link_method = 'irk' WHERE mac = ?",
                    (irk_identity_id, mac),
                )
                linked = True
            elif friendly_name and (_is_rotating(mac, bt_type) or bt_type == "wifi"):
                # Wi-Fi: access points with the same network name (2.4 and
                # 5 GHz radios in one box, mesh nodes) fold into one row
                # (Fieldwatch 1.2.7's folded access point list).
                # Auto-attach to an existing identity: a brand-new randomized-MAC
                # device that advertises a name already clustered under an
                # identity is, in all likelihood, that same physical device
                # having rotated its address again. Non-randomized MACs are
                # deliberately excluded -- a shared name on a fixed/vendor MAC is
                # just as likely to be a genuinely different unit of the same
                # product, not a rotation of one physical device.
                async with db.execute(
                    "SELECT id FROM identities WHERE name = ? COLLATE NOCASE",
                    (friendly_name,),
                ) as cursor:
                    identity_row = await cursor.fetchone()
                if identity_row:
                    await db.execute(
                        "UPDATE devices SET identity_id = ?, identity_link_method = 'name' WHERE mac = ?",
                        (identity_row["id"], mac),
                    )
                    linked = True
                else:
                    # No identity exists for this name yet -- this could
                    # still be the *first* rotation of a device whose
                    # earlier MAC is sitting there un-clustered (identities
                    # are otherwise only created via the manual merge UI).
                    # If another randomized-MAC device already shares this
                    # exact name and isn't in an identity of its own yet,
                    # spin up a new identity now and link both MACs into it
                    # -- this is what actually makes rotation auto-tracked
                    # from the second sighting onward instead of requiring
                    # a manual merge every time.
                    async with db.execute(
                        "SELECT mac, bt_type FROM devices WHERE friendly_name = ? COLLATE NOCASE "
                        "AND mac != ? AND identity_id IS NULL LIMIT 1",
                        (friendly_name, mac),
                    ) as cursor:
                        sibling_row = await cursor.fetchone()
                    if sibling_row and (_is_rotating(sibling_row["mac"], sibling_row["bt_type"])
                                        or bt_type == sibling_row["bt_type"] == "wifi"):
                        cursor = await db.execute(
                            "INSERT INTO identities (name) VALUES (?)", (friendly_name,)
                        )
                        new_identity_id = cursor.lastrowid
                        await db.execute(
                            "UPDATE devices SET identity_id = ?, identity_link_method = 'name' WHERE mac IN (?, ?)",
                            (new_identity_id, mac, sibling_row["mac"]),
                        )
                        linked = True

            if not linked and _is_rotating(mac, bt_type):
                # Nameless-device fallback, inspired by AntiHunter's
                # randomized-MAC behavioral correlation: no name to match a
                # rotation by, so try the shape of the advertisement itself
                # (service UUIDs / manufacturer IDs / appearance) instead.
                # Weaker signal than IRK or name -- see
                # classifier.behavioral_fingerprint() for why it refuses to
                # even try on a too-generic fingerprint, and the window/
                # candidate-count limits below for why this stays cautious
                # about merging two coincidentally-identical but genuinely
                # different devices (e.g. two of the same headphone model).
                fp = classifier.behavioral_fingerprint(
                    json.loads(uuids_json) if uuids_json else [],
                    json.loads(mfg_json) if mfg_json else {},
                    json.loads(svc_data_json) if svc_data_json else {},
                    appearance,
                )
                if fp:
                    # Candidates: other randomized addresses with the same
                    # fingerprint that went quiet 10 s to 20 min ago. Then
                    # classifier.pick_rotation_match() keeps the one whose
                    # last signal fits the new one (rotation handover) and
                    # refuses when two fit equally well.
                    cutoff = (now - timedelta(minutes=20)).isoformat()
                    grace = (now - timedelta(seconds=10)).isoformat()
                    async with db.execute(
                        """
                        SELECT mac, identity_id, last_seen, bt_type FROM devices
                        WHERE mac != ?
                          AND last_seen >= ? AND last_seen <= ?
                        ORDER BY last_seen DESC
                        LIMIT 50
                        """,
                        (mac, cutoff, grace),
                    ) as cursor:
                        candidates = await cursor.fetchall()
                    same_fp = []
                    for cand in candidates:
                        if not _is_rotating(cand["mac"], cand["bt_type"]):
                            continue
                        async with db.execute(
                            "SELECT service_uuids, manufacturer_data, service_data, appearance FROM devices WHERE mac = ?",
                            (cand["mac"],),
                        ) as cursor:
                            cand_row = await cursor.fetchone()
                        cand_fp = classifier.behavioral_fingerprint(
                            json.loads(cand_row["service_uuids"]) if cand_row["service_uuids"] else [],
                            json.loads(cand_row["manufacturer_data"]) if cand_row["manufacturer_data"] else {},
                            json.loads(cand_row["service_data"]) if cand_row["service_data"] else {},
                            cand_row["appearance"],
                        )
                        if cand_fp != fp:
                            continue
                        async with db.execute(
                            "SELECT rssi FROM sightings WHERE mac = ? ORDER BY timestamp DESC LIMIT 1",
                            (cand["mac"],),
                        ) as cursor:
                            last = await cursor.fetchone()
                        try:
                            gap_s = (now - datetime.fromisoformat(cand["last_seen"])).total_seconds()
                        except (TypeError, ValueError):
                            continue
                        same_fp.append({
                            "mac": cand["mac"], "identity_id": cand["identity_id"],
                            "gap_s": gap_s, "last_rssi": last["rssi"] if last else None,
                        })
                    match = classifier.pick_rotation_match(same_fp, rssi)
                    if match:
                        if match["identity_id"] is not None:
                            target_identity_id = match["identity_id"]
                        else:
                            # identities.name is NOT NULL and shown in the UI --
                            # these two devices never advertised a name, so
                            # label the identity by what we do know rather
                            # than leave it blank. Deliberately distinct from
                            # any real advertised name so it can never
                            # collide with the name-based matching above.
                            fp_label = f"{insert_vendor} device (fingerprint-linked)" if insert_vendor else "Fingerprint-linked device"
                            cursor = await db.execute("INSERT INTO identities (name) VALUES (?)", (fp_label,))
                            target_identity_id = cursor.lastrowid
                            await db.execute(
                                "UPDATE devices SET identity_id = ?, identity_link_method = 'fingerprint' WHERE mac = ?",
                                (target_identity_id, match["mac"]),
                            )
                        await db.execute(
                            "UPDATE devices SET identity_id = ?, identity_link_method = 'fingerprint' WHERE mac = ?",
                            (target_identity_id, mac),
                        )

        # Record sighting
        await db.execute(
            "INSERT INTO sightings (mac, timestamp, rssi) VALUES (?, ?, ?)",
            (mac, now.isoformat(), rssi)
        )
        await db.execute(
            "INSERT OR IGNORE INTO hourly_seen (hour, mac) VALUES (?, ?)",
            (now.strftime("%Y-%m-%dT%H"), mac)
        )
        if malformed:
            await db.execute("UPDATE devices SET malformed_hits = malformed_hits + 1, malformed_at = ? WHERE mac = ?",
                             (now.isoformat(), mac))

        await db.commit()

    device = await get_device(mac)
    if device is not None:
        try:
            await _refresh_auto_type(device)
        except Exception as e:  # never let classification break scanning
            logger.debug(f"auto_type refresh failed for {mac}: {e}")
    return device, is_new


async def set_friendly_name(mac: str, name: str) -> None:
    """Set a friendly name for a device."""
    async with _connect() as db:
        await db.execute(
            "UPDATE devices SET friendly_name = ? WHERE mac = ?",
            (name, mac)
        )
        await db.commit()


async def set_ignored(mac: str, ignored: bool) -> None:
    """Set whether a device is ignored."""
    async with _connect() as db:
        await db.execute(
            "UPDATE devices SET ignored = ? WHERE mac = ?",
            (1 if ignored else 0, mac)
        )
        await db.commit()


async def set_watched(mac: str, watched: bool) -> None:
    """Set whether a device is a Device of Interest (watched)."""
    async with _connect() as db:
        await db.execute(
            "UPDATE devices SET watched = ? WHERE mac = ?",
            (1 if watched else 0, mac)
        )
        await db.commit()


async def set_device_type(mac: str, device_type: str) -> None:
    """Set the device type for a device."""
    async with _connect() as db:
        await db.execute(
            "UPDATE devices SET device_type = ? WHERE mac = ?",
            (device_type, mac)
        )
        await db.commit()


CONFIDENCE_LEVELS = ("high", "medium", "low")


async def set_device_confidence(mac: str, confidence: Optional[str]) -> None:
    """Set a device's confidence by hand, or back to automatic (None)."""
    if confidence is not None and confidence not in CONFIDENCE_LEVELS:
        raise ValueError(f"invalid confidence: {confidence}")
    async with _connect() as db:
        await db.execute("UPDATE devices SET manual_confidence = ? WHERE mac = ?", (confidence, mac))
        await db.commit()


async def set_device_vendor(mac: str, vendor: Optional[str]) -> None:
    """Manually set (or clear) a device's vendor, overriding whatever the
    automatic OUI lookup found (or didn't find). If the device belongs to
    an identity (merged MAC-rotation/cluster), the vendor is applied to
    every MAC in that identity, not just the one currently viewed --
    otherwise the label would only show up while that specific MAC happens
    to be the collapsed representative row.

    Also remembers name -> vendor in name_vendor_map when the device has an
    advertised name and a non-empty vendor is being set, so any OTHER
    device (now or found later) advertising that same name gets the vendor
    auto-applied too -- see _apply_name_vendor_hint(), called from
    upsert_device. E.g. teach it once that "P mesh" is Plejd, and every
    Plejd mesh switch anyone's scanner finds afterward is labeled without
    having to set it MAC by MAC."""
    vendor = vendor.strip() if vendor else None
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT identity_id, friendly_name FROM devices WHERE mac = ?", (mac,)
        ) as cursor:
            row = await cursor.fetchone()
        identity_id = row["identity_id"] if row else None
        friendly_name = row["friendly_name"] if row else None

        if identity_id:
            await db.execute(
                "UPDATE devices SET vendor = ? WHERE identity_id = ?",
                (vendor, identity_id)
            )
        else:
            await db.execute(
                "UPDATE devices SET vendor = ? WHERE mac = ?",
                (vendor, mac)
            )

        if friendly_name and vendor:
            await db.execute(
                "INSERT INTO name_vendor_map (name, vendor) VALUES (?, ?) "
                "ON CONFLICT(name) DO UPDATE SET vendor = excluded.vendor",
                (friendly_name, vendor)
            )

        await db.commit()


async def set_device_notes(mac: str, notes: Optional[str]) -> None:
    """Set operator notes for a device."""
    async with _connect() as db:
        await db.execute(
            "UPDATE devices SET notes = ? WHERE mac = ?",
            (notes if notes else None, mac)
        )
        await db.commit()


async def mark_new_device_notified(mac: str) -> None:
    """Mark a device's new-device notification as sent."""
    async with _connect() as db:
        await db.execute(
            "UPDATE devices SET new_device_notified = 1 WHERE mac = ?",
            (mac,)
        )
        await db.commit()


async def get_sightings(mac: str, days: int = 30) -> list[Sighting]:
    """Get sightings for a device within the last N days."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT * FROM sightings
            WHERE mac = ? AND timestamp > ?
            ORDER BY timestamp DESC
            """,
            (mac, _days_ago(days))
        ) as cursor:
            rows = await cursor.fetchall()
            sightings = []
            for row in rows:
                if not isinstance(row["timestamp"], str):
                    continue  # Skip malformed rows (e.g. wrong column type affinity left over from a db recovery) rather than 500 the whole device page.
                sightings.append(Sighting(
                    id=row["id"],
                    mac=row["mac"],
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    rssi=row["rssi"],
                ))
            return sightings


async def get_hourly_distribution(mac: str, days: int = 30) -> dict[int, int]:
    """Get hourly distribution of sightings for pattern analysis."""
    async with _connect() as db:
        async with db.execute(
            """
            SELECT strftime('%H', timestamp) as hour, COUNT(*) as count
            FROM sightings
            WHERE mac = ? AND timestamp > ?
            GROUP BY hour
            ORDER BY hour
            """,
            (mac, _days_ago(days))
        ) as cursor:
            rows = await cursor.fetchall()
            return {int(row[0]): row[1] for row in rows}


async def get_daily_distribution(mac: str, days: int = 30) -> dict[int, int]:
    """Get daily distribution of sightings (0=Monday, 6=Sunday)."""
    async with _connect() as db:
        async with db.execute(
            """
            SELECT strftime('%w', timestamp) as day, COUNT(*) as count
            FROM sightings
            WHERE mac = ? AND timestamp > ?
            GROUP BY day
            ORDER BY day
            """,
            (mac, _days_ago(days))
        ) as cursor:
            rows = await cursor.fetchall()
            # SQLite %w: 0=Sunday, 1=Monday... Convert to 0=Monday
            return {(int(row[0]) - 1) % 7: row[1] for row in rows}


async def get_daily_sightings(mac: str, days: int = 30) -> list[dict]:
    """Get daily sighting counts for timeline visualization."""
    async with _connect() as db:
        async with db.execute(
            """
            SELECT date(timestamp) as date, COUNT(*) as count, AVG(rssi) as avg_rssi
            FROM sightings
            WHERE mac = ? AND timestamp > ?
            GROUP BY date(timestamp)
            ORDER BY date ASC
            """,
            (mac, _days_ago(days))
        ) as cursor:
            rows = await cursor.fetchall()
            return [
                {
                    "date": row[0],
                    "count": row[1],
                    "avg_rssi": round(row[2]) if row[2] else None,
                }
                for row in rows
            ]


async def cleanup_old_sightings(days: int = 90) -> int:
    """Remove sightings older than N days. Returns count deleted."""
    async with _connect() as db:
        cursor = await db.execute(
            "DELETE FROM sightings WHERE timestamp < ?",
            (_days_ago(days),)
        )
        await db.commit()
        return cursor.rowcount


async def vacuum_if_fragmented(min_free_mb: float = 64.0) -> float:
    """VACUUM the database when it has accumulated free pages worth reclaiming.

    Deleting rows (e.g. pruning stale devices) frees pages inside the file but
    does not shrink the file on disk — only VACUUM does, by rewriting it. VACUUM
    is expensive and takes a brief exclusive lock, so we only run it once the
    freelist is large enough to be worth the cost. After a VACUUM the freelist
    drops back to ~0, so this self-throttles: it fires after a big prune and then
    stays quiet until fragmentation builds up again.

    Returns the approximate megabytes that were free before vacuuming (0.0 when
    skipped).
    """
    async with _connect() as db:
        async with db.execute("PRAGMA freelist_count") as cursor:
            free_pages = (await cursor.fetchone())[0]
        async with db.execute("PRAGMA page_size") as cursor:
            page_size = (await cursor.fetchone())[0]

        free_mb = free_pages * page_size / (1024 * 1024)
        if free_mb < min_free_mb:
            return 0.0

        # VACUUM cannot run inside a transaction; make sure none is open.
        await db.commit()
        await db.execute("VACUUM")
        return round(free_mb, 1)


async def prune_stale_devices(days: int, min_sightings: int) -> int:
    """Delete stale devices and all of their sightings.

    A device is pruned only when it has not been seen for more than `days`
    days AND has accumulated fewer than `min_sightings` total sightings.
    Watched devices (Devices of Interest) and devices assigned to any
    category are never pruned -- both are a deliberate "keep this" signal
    from the user, same as watching. The foreign key
    on sightings is not enforced by SQLite, so the sighting rows are removed
    explicitly. Returns the number of devices deleted.

    Deletions are done in small MAC batches, each committed on its own. On a
    large database a single bulk DELETE can hold the write lock for over a
    minute, which both freezes the scanner and trips the busy timeout when the
    scanner is actively writing — so the prune would throw and silently delete
    nothing. Short, frequently-committed transactions let the scanner interleave.
    """
    if days <= 0 or min_sightings <= 0:
        return 0

    async with _connect() as db:
        cutoff = _days_ago(days)
        async with db.execute(
            """
            SELECT mac FROM devices
            WHERE COALESCE(watched, 0) = 0
              AND group_id IS NULL
              AND last_seen < ?
              AND total_sightings < ?
            """,
            (cutoff, min_sightings),
        ) as cursor:
            macs = [row[0] for row in await cursor.fetchall()]

        if not macs:
            return 0

        deleted = 0
        chunk = 400  # short transactions; also stays under SQLite's bound-param limit
        for start in range(0, len(macs), chunk):
            subset = macs[start:start + chunk]
            placeholders = ", ".join("?" for _ in subset)
            await db.execute(
                f"DELETE FROM sightings WHERE mac IN ({placeholders})", subset
            )
            cursor = await db.execute(
                f"DELETE FROM devices WHERE mac IN ({placeholders})", subset
            )
            await db.commit()
            deleted += cursor.rowcount
        return deleted


async def forget_inactive_devices(days: int) -> int:
    """Delete device records (and their sightings) not seen for `days` days.

    Unlike prune_stale_devices() this ignores the sighting count: most old
    records are rotating BLE addresses that each lived for a while and then
    never came back, so a sighting limit misses them. Anything the user has
    marked is kept: watched, in a category, named, with notes, or linked to
    a known identity (IRK). The hourly rollup is left alone so the stats
    history keeps its counts. Deleted in short batches, like the prune, so
    the scanner can keep writing. Returns the number of devices deleted.
    """
    if days <= 0:
        return 0
    async with _connect() as db:
        async with db.execute(
            """
            SELECT mac FROM devices
            WHERE last_seen < ?
              AND COALESCE(watched, 0) = 0
              AND group_id IS NULL
              AND identity_id IS NULL
              AND COALESCE(friendly_name, '') = ''
              AND COALESCE(notes, '') = ''
            """,
            (_days_ago(days),),
        ) as cursor:
            macs = [row[0] for row in await cursor.fetchall()]

        deleted = 0
        chunk = 400
        for start in range(0, len(macs), chunk):
            subset = macs[start:start + chunk]
            placeholders = ", ".join("?" for _ in subset)
            await db.execute(f"DELETE FROM sightings WHERE mac IN ({placeholders})", subset)
            cursor = await db.execute(f"DELETE FROM devices WHERE mac IN ({placeholders})", subset)
            await db.commit()
            deleted += cursor.rowcount
        return deleted


async def search_devices(
    mac_filter: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
) -> list[dict]:
    """
    Search for devices by MAC and/or time range.
    Returns devices with sighting count in the specified range.
    """
    async with _connect() as db:
        db.row_factory = aiosqlite.Row

        # Build query based on filters
        if start_time or end_time:
            # Search by time range - find devices seen in that range
            conditions = []
            params = []

            if mac_filter:
                conditions.append("d.mac LIKE ?")
                params.append(f"%{mac_filter}%")

            if start_time:
                conditions.append("s.timestamp >= ?")
                params.append(start_time.isoformat())

            if end_time:
                conditions.append("s.timestamp <= ?")
                params.append(end_time.isoformat())

            where_clause = " AND ".join(conditions) if conditions else "1=1"

            query = f"""
                SELECT d.*, COUNT(s.id) as range_sightings,
                       MIN(s.timestamp) as range_first,
                       MAX(s.timestamp) as range_last
                FROM devices d
                JOIN sightings s ON d.mac = s.mac
                WHERE {where_clause}
                GROUP BY d.mac
                ORDER BY range_sightings DESC
            """
        else:
            # Just MAC filter, no time range
            if mac_filter:
                query = """
                    SELECT *, total_sightings as range_sightings,
                           first_seen as range_first, last_seen as range_last
                    FROM devices
                    WHERE mac LIKE ? OR friendly_name LIKE ? OR vendor LIKE ?
                    ORDER BY last_seen DESC
                """
                params = [f"%{mac_filter}%", f"%{mac_filter}%", f"%{mac_filter}%"]
            else:
                query = """
                    SELECT *, total_sightings as range_sightings,
                           first_seen as range_first, last_seen as range_last
                    FROM devices
                    ORDER BY last_seen DESC
                """
                params = []

        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [
                {
                    "mac": row["mac"],
                    "vendor": row["vendor"],
                    "friendly_name": row["friendly_name"],
                    "device_type": row["device_type"] if "device_type" in row.keys() else None,
                    "device_class": row["device_class"] if "device_class" in row.keys() else None,
                    "group_id": row["group_id"] if "group_id" in row.keys() else None,
                    "ignored": bool(row["ignored"]),
                    "first_seen": row["first_seen"],
                    "last_seen": row["last_seen"],
                    "total_sightings": row["total_sightings"],
                    "range_sightings": row["range_sightings"],
                    "range_first": row["range_first"],
                    "range_last": row["range_last"],
                }
                for row in rows
            ]


# ============================================================================
# Settings Management
# ============================================================================

async def get_settings() -> Settings:
    """Get all application settings."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT key, value FROM settings") as cursor:
            rows = await cursor.fetchall()
            settings_dict = {row["key"]: row["value"] for row in rows}

    return Settings(
        ntfy_topic=settings_dict.get("ntfy_topic"),
        ntfy_enabled=settings_dict.get("ntfy_enabled", "0") == "1",
        ntfy_server=settings_dict.get("ntfy_server") or None,
        ntfy_token=settings_dict.get("ntfy_token") or None,
        notify_new_device=settings_dict.get("notify_new_device", "0") == "1",
        type_alert_types=tuple(
            t for t in (settings_dict.get("type_alert_types", "flipper,attack") or "").split(",") if t
        ),
        notify_watched_return=settings_dict.get("notify_watched_return", "1") == "1",
        notify_watched_leave=settings_dict.get("notify_watched_leave", "1") == "1",
        notify_watched_approach=settings_dict.get("notify_watched_approach", "0") == "1",
        watched_absence_minutes=int(settings_dict.get("watched_absence_minutes", "30")),
        watched_return_minutes=int(settings_dict.get("watched_return_minutes", "5")),
        new_device_threshold_minutes=int(settings_dict.get("new_device_threshold_minutes", "0")),
        heartbeat_url=settings_dict.get("heartbeat_url", HEARTBEAT_URL),
        heartbeat_interval=int(settings_dict.get("heartbeat_interval", str(HEARTBEAT_INTERVAL))),
        prune_days=int(settings_dict.get("prune_days", str(PRUNE_DAYS))),
        prune_min_sightings=int(settings_dict.get("prune_min_sightings", str(PRUNE_MIN_SIGHTINGS))),
        device_retention_days=int(settings_dict.get("device_retention_days", str(DEVICE_RETENTION_DAYS))),
        web_port=(int(settings_dict["web_port"]) if settings_dict.get("web_port") else None),
        auth_enabled=settings_dict.get("auth_enabled", "0") == "1",
        auth_username=settings_dict.get("auth_username"),
        auth_password_hash=settings_dict.get("auth_password_hash"),
        ble_spam_alert_enabled=settings_dict.get("ble_spam_alert_enabled", "1") == "1",
        ble_spam_threshold=int(settings_dict.get("ble_spam_threshold", "40")),
        ble_spam_window_seconds=int(settings_dict.get("ble_spam_window_seconds", "15")),
        tracker_follow_alert_enabled=settings_dict.get("tracker_follow_alert_enabled", "1") == "1",
        drone_alert_enabled=settings_dict.get("drone_alert_enabled", "1") == "1",
        min_alert_confidence=settings_dict.get("min_alert_confidence", "low") or "low",
        watch_names=settings_dict.get("watch_names", "") or "",
        tracker_follow_min_sightings=int(settings_dict.get("tracker_follow_min_sightings", "30")),
        tracker_follow_min_minutes=int(settings_dict.get("tracker_follow_min_minutes", "20")),
        tracker_follow_max_gap_minutes=int(settings_dict.get("tracker_follow_max_gap_minutes", "20")),
        trusted_ssids=settings_dict.get("trusted_ssids", "") or "",
        trusted_learn_days=int(settings_dict.get("trusted_learn_days", "3")),
        rf_jam_alert_enabled=settings_dict.get("rf_jam_alert_enabled", "1") == "1",
        rf_jam_threshold_db=int(settings_dict.get("rf_jam_threshold_db", "10")),
        rf_jam_minutes=int(settings_dict.get("rf_jam_minutes", "2")),
    )


async def get_raw_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    """Read a single setting value (no schema for it in Settings)."""
    async with _connect() as db:
        async with db.execute("SELECT value FROM settings WHERE key = ?", (key,)) as cursor:
            row = await cursor.fetchone()
    return row[0] if row and row[0] is not None else default


async def set_setting(key: str, value: str) -> None:
    """Set a single setting value."""
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, value)
        )
        await db.commit()


async def update_settings(settings: Settings) -> None:
    """Update all settings from a Settings object."""
    async with _connect() as db:
        settings_pairs = [
            ("ntfy_topic", settings.ntfy_topic or ""),
            ("ntfy_enabled", "1" if settings.ntfy_enabled else "0"),
            ("ntfy_server", settings.ntfy_server or ""),
            ("ntfy_token", settings.ntfy_token or ""),
            ("notify_new_device", "1" if settings.notify_new_device else "0"),
            ("type_alert_types", ",".join(settings.type_alert_types)),
            ("notify_watched_return", "1" if settings.notify_watched_return else "0"),
            ("notify_watched_leave", "1" if settings.notify_watched_leave else "0"),
            ("notify_watched_approach", "1" if settings.notify_watched_approach else "0"),
            ("watched_absence_minutes", str(settings.watched_absence_minutes)),
            ("watched_return_minutes", str(settings.watched_return_minutes)),
            ("new_device_threshold_minutes", str(settings.new_device_threshold_minutes)),
            ("heartbeat_url", settings.heartbeat_url or ""),
            ("heartbeat_interval", str(settings.heartbeat_interval)),
            ("prune_days", str(settings.prune_days)),
            ("prune_min_sightings", str(settings.prune_min_sightings)),
            ("device_retention_days", str(settings.device_retention_days)),
            ("web_port", str(settings.web_port) if settings.web_port else ""),
            ("ble_spam_alert_enabled", "1" if settings.ble_spam_alert_enabled else "0"),
            ("ble_spam_threshold", str(settings.ble_spam_threshold)),
            ("ble_spam_window_seconds", str(settings.ble_spam_window_seconds)),
            ("tracker_follow_alert_enabled", "1" if settings.tracker_follow_alert_enabled else "0"),
            ("drone_alert_enabled", "1" if settings.drone_alert_enabled else "0"),
            ("min_alert_confidence", settings.min_alert_confidence or "low"),
            ("watch_names", settings.watch_names or ""),
            ("tracker_follow_min_sightings", str(settings.tracker_follow_min_sightings)),
            ("tracker_follow_min_minutes", str(settings.tracker_follow_min_minutes)),
            ("tracker_follow_max_gap_minutes", str(settings.tracker_follow_max_gap_minutes)),
            ("trusted_ssids", settings.trusted_ssids or ""),
            ("trusted_learn_days", str(settings.trusted_learn_days)),
            ("rf_jam_alert_enabled", "1" if settings.rf_jam_alert_enabled else "0"),
            ("rf_jam_threshold_db", str(settings.rf_jam_threshold_db)),
            ("rf_jam_minutes", str(settings.rf_jam_minutes)),
        ]
        for key, value in settings_pairs:
            await db.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                (key, value)
            )
        await db.commit()


async def update_auth_settings(
    enabled: bool,
    username: Optional[str] = None,
    password_hash: Optional[str] = None
) -> None:
    """Update authentication settings."""
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            ("auth_enabled", "1" if enabled else "0")
        )
        if username is not None:
            await db.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                ("auth_username", username)
            )
        if password_hash is not None:
            await db.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                ("auth_password_hash", password_hash)
            )
        await db.commit()


# ============================================================================
# Device Groups Management
# ============================================================================

async def get_groups() -> list[DeviceGroup]:
    """Get all device groups (top-level categories and subcategories alike;
    callers that need the tree shape should group by parent_id)."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM device_groups ORDER BY name") as cursor:
            rows = await cursor.fetchall()
            return [_parse_group_row(row) for row in rows]


def _parse_group_row(row) -> DeviceGroup:
    keys = row.keys()
    return DeviceGroup(
        id=row["id"],
        name=row["name"],
        color=row["color"] or "#3b82f6",
        icon=row["icon"] or "📁",
        parent_id=row["parent_id"] if "parent_id" in keys else None,
    )


async def get_group(group_id: int) -> Optional[DeviceGroup]:
    """Get a device group by ID."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM device_groups WHERE id = ?", (group_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return _parse_group_row(row) if row else None


async def create_group(
    name: str, color: str = "#3b82f6", icon: str = "📁", parent_id: Optional[int] = None
) -> DeviceGroup:
    """Create a new device group. Pass parent_id to create it as a
    subcategory of an existing top-level category."""
    async with _connect() as db:
        cursor = await db.execute(
            "INSERT INTO device_groups (name, color, icon, parent_id) VALUES (?, ?, ?, ?)",
            (name, color, icon, parent_id)
        )
        await db.commit()
        return DeviceGroup(id=cursor.lastrowid, name=name, color=color, icon=icon, parent_id=parent_id)


async def update_group(
    group_id: int, name: str, color: str, icon: str, parent_id: Optional[int] = None
) -> None:
    """Update a device group, including re-parenting it."""
    async with _connect() as db:
        await db.execute(
            "UPDATE device_groups SET name = ?, color = ?, icon = ?, parent_id = ? WHERE id = ?",
            (name, color, icon, parent_id, group_id)
        )
        await db.commit()


async def delete_group(group_id: int) -> None:
    """Delete a device group. Devices in it fall back to Unknown (group_id
    NULL); subcategories of it are promoted to top-level (parent_id NULL)
    rather than being deleted or orphaned."""
    async with _connect() as db:
        await db.execute(
            "UPDATE devices SET group_id = NULL WHERE group_id = ?",
            (group_id,)
        )
        await db.execute(
            "UPDATE device_groups SET parent_id = NULL WHERE parent_id = ?",
            (group_id,)
        )
        await db.execute("DELETE FROM device_groups WHERE id = ?", (group_id,))
        await db.commit()


async def set_device_group(mac: str, group_id: Optional[int]) -> None:
    """Assign a device to a group (or remove from group if None)."""
    async with _connect() as db:
        await db.execute(
            "UPDATE devices SET group_id = ? WHERE mac = ?",
            (group_id, mac)
        )
        await db.commit()


async def set_device_notify(
    mac: str, event: str, mode: Optional[str], hours: Optional[float] = None
) -> None:
    """Set a per-device notification override.

    event: "arrive" or "depart"
    mode: None (inherit default), "off", "always", or "temp"
    hours: required when mode == "temp" -- how many hours from now the
    override stays active before automatically reverting to the default.
    """
    if event not in ("arrive", "depart"):
        raise ValueError(f"invalid event: {event}")
    if mode not in (None, "off", "always", "temp"):
        raise ValueError(f"invalid mode: {mode}")

    expires_at = None
    if mode == "temp":
        if not hours or hours <= 0:
            raise ValueError("temp mode requires a positive hours value")
        expires_at = (datetime.now() + timedelta(hours=hours)).isoformat()

    mode_col = f"notify_{event}"
    expires_col = f"notify_{event}_expires_at"
    async with _connect() as db:
        # Pre-registering a "watch for this address" override on a MAC we
        # haven't actually seen yet (e.g. a known device's fixed address,
        # ahead of it ever broadcasting) is a legitimate use -- create a
        # bare placeholder row rather than requiring a prior sighting.
        await db.execute("INSERT OR IGNORE INTO devices (mac) VALUES (?)", (mac,))
        await db.execute(
            f"UPDATE devices SET {mode_col} = ?, {expires_col} = ? WHERE mac = ?",
            (mode, expires_at, mac)
        )
        await db.commit()


def notify_mode_active(mode: Optional[str], expires_at: Optional[datetime]) -> Optional[bool]:
    """Resolve a raw (mode, expires_at) pair to whether the override is
    currently active. Returns True (notify), False (explicitly silenced),
    or None (no override -- caller should fall back to the category/Unknown
    default). A "temp" override past its expiry is treated as None (lapsed
    back to default) -- callers that want to clear the stale columns should
    do so separately; this function is read-only."""
    if mode is None:
        return None
    if mode == "off":
        return False
    if mode == "always":
        return True
    if mode == "temp":
        if expires_at and datetime.now() < expires_at:
            return True
        return None  # lapsed
    return None


async def get_devices_with_notify_override() -> list[Device]:
    """Devices that have any per-device notify_arrive/notify_depart
    override set (used by the notification loop instead of scanning the
    whole device table every cycle)."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM devices WHERE notify_arrive IS NOT NULL OR notify_depart IS NOT NULL"
        ) as cursor:
            rows = await cursor.fetchall()
            return [_parse_device_row(row) for row in rows]


async def get_devices_by_group(group_id: int) -> list[Device]:
    """Get all devices in a group."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM devices WHERE group_id = ? ORDER BY last_seen DESC",
            (group_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [_parse_device_row(row) for row in rows]


# ============================================================================
# Identities (MAC-rotation clustering)
# ============================================================================
#
# BLE privacy addressing means a single physical device (an iPhone's Find My
# relay, a mesh node, etc.) resurfaces as a brand-new MAC every ~15 minutes.
# An "identity" groups several MAC addresses that are (almost certainly) the
# same physical device -- created by merging devices that share an advertised
# name, after which any NEW device sharing that same name gets auto-attached
# on first sighting (see upsert_device) so the clustering keeps working
# without the user re-merging every rotation forever.

async def find_identity_by_name(name: str) -> Optional[int]:
    """Case-insensitive exact-name lookup, used both by the manual merge
    endpoint (reuse an existing identity instead of creating a duplicate)
    and by the auto-attach path in upsert_device."""
    async with _connect() as db:
        async with db.execute(
            "SELECT id FROM identities WHERE name = ? COLLATE NOCASE", (name,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None


async def merge_devices_into_identity(macs: list[str], name: str) -> int:
    """Merge the given MAC addresses into one identity, named `name`. Reuses
    an existing identity with that exact (case-insensitive) name if one
    exists, rather than creating a duplicate -- so merging a newly-noticed
    rotation sibling into an already-clustered name just extends the same
    identity. Returns the identity id."""
    if not macs:
        raise ValueError("no MAC addresses given")

    identity_id = await find_identity_by_name(name)
    async with _connect() as db:
        if identity_id is None:
            cursor = await db.execute(
                "INSERT INTO identities (name) VALUES (?)", (name,)
            )
            identity_id = cursor.lastrowid
        placeholders = ", ".join("?" for _ in macs)
        await db.execute(
            f"UPDATE devices SET identity_id = ? WHERE mac IN ({placeholders})",
            [identity_id, *macs],
        )
        await db.commit()
    return identity_id


async def unmerge_device(mac: str) -> None:
    """Detach a single MAC from whatever identity it's in (does not delete
    the identity itself, even if this was its last member -- an empty
    identity is harmless and simply won't match anything)."""
    async with _connect() as db:
        await db.execute("UPDATE devices SET identity_id = NULL WHERE mac = ?", (mac,))
        await db.commit()


async def get_identity_members(identity_id: int) -> list[Device]:
    """Every MAC address ever attached to this identity, most recently seen
    first -- powers the "click to see all MACs" drill-down."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM devices WHERE identity_id = ? ORDER BY last_seen DESC",
            (identity_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [_parse_device_row(row) for row in rows]


async def get_irk_keys() -> list[dict]:
    """All configured Identity Resolving Keys, most recently added first."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, label, irk_hex, created_at FROM irk_keys ORDER BY id DESC"
        ) as cursor:
            rows = await cursor.fetchall()
            # created_at is CURRENT_TIMESTAMP, so already UTC
            return [dict(row, created_at=timefmt.utc_naive(row["created_at"])) for row in rows]


async def add_irk_key(label: str, irk_hex: str) -> int:
    """Store a new IRK (already validated/normalized hex, 32 chars) under a
    human-readable label. Returns the new row's id."""
    async with _connect() as db:
        cursor = await db.execute(
            "INSERT INTO irk_keys (label, irk_hex) VALUES (?, ?)",
            (label, irk_hex),
        )
        await db.commit()
        return cursor.lastrowid


async def delete_irk_key(irk_id: int) -> None:
    async with _connect() as db:
        await db.execute("DELETE FROM irk_keys WHERE id = ?", (irk_id,))
        await db.commit()


async def resolve_irk_identity(mac: str) -> Optional[int]:
    """Try to resolve a randomized MAC against every configured IRK. On a
    match, returns the id of the identity named "IRK: <label>" (creating it
    if this is the first MAC that key has ever resolved) -- a cryptographic
    match is strictly stronger evidence than the advertised-name heuristic
    in upsert_device's auto-attach path, so callers should prefer this over
    (and let it override) a name-based identity_id when both are available.

    Returns None immediately, with no DB work, if no IRKs are configured or
    this MAC isn't a Resolvable Private Address in the first place."""
    if not _is_randomized_mac(mac):
        return None

    keys = await get_irk_keys()
    if not keys:
        return None

    irk_pairs = []
    for k in keys:
        try:
            irk_pairs.append((k["label"], rpa.parse_irk_hex(k["irk_hex"])))
        except ValueError:
            continue

    label = rpa.resolve_against_keys(mac, irk_pairs)
    if label is None:
        return None

    identity_name = f"IRK: {label}"
    async with _connect() as db:
        async with db.execute(
            "SELECT id FROM identities WHERE name = ? COLLATE NOCASE", (identity_name,)
        ) as cursor:
            row = await cursor.fetchone()
        if row:
            return row[0]
        cursor = await db.execute(
            "INSERT INTO identities (name) VALUES (?)", (identity_name,)
        )
        await db.commit()
        return cursor.lastrowid


async def get_wigle_credentials() -> Optional[tuple[str, str]]:
    """Returns (api_name, api_token) if WiGLE lookup is configured, else None.

    Stored via the generic settings key/value table rather than the
    Settings dataclass so the credential never has to round-trip through
    the general /api/settings GET response -- a dedicated masked endpoint
    handles display instead (see api_get_wigle_settings)."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT key, value FROM settings WHERE key IN ('wigle_api_name', 'wigle_api_token')"
        ) as cursor:
            rows = await cursor.fetchall()
    values = {row["key"]: row["value"] for row in rows}
    api_name = values.get("wigle_api_name")
    api_token = values.get("wigle_api_token")
    if not api_name or not api_token:
        return None
    return (api_name, api_token)


async def set_wigle_credentials(api_name: str, api_token: str) -> None:
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('wigle_api_name', ?)",
            (api_name,),
        )
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('wigle_api_token', ?)",
            (api_token,),
        )
        await db.commit()


async def clear_wigle_credentials() -> None:
    async with _connect() as db:
        await db.execute("DELETE FROM settings WHERE key IN ('wigle_api_name', 'wigle_api_token')")
        await db.commit()


async def get_fastpair_settings() -> bool:
    """Whether Fast Pair anti-spoof verification is enabled in Scan Unit.

    Stored via the generic settings table (same pattern as other toggles).
    There is no API key here -- Google doesn't publish a self-service
    lookup API for Anti-Spoofing Public Keys, so verification only works
    for Model IDs added by hand to the local key file (see fastpair.py)."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT value FROM settings WHERE key = 'fastpair_enabled'"
        ) as cursor:
            row = await cursor.fetchone()
    return bool(row and row["value"] == "1")


async def set_fastpair_settings(enabled: bool) -> None:
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('fastpair_enabled', ?)",
            ("1" if enabled else "0",),
        )
        await db.commit()


_ESP32_SCANNER_DEFAULT_HOST = "192.168.5.1"


async def get_esp32_scanner_settings() -> tuple[bool, str]:
    """Whether the ESP32-S3 (blesploit firmware) second BLE radio is
    enabled, and the host/IP to reach it on -- defaults to the USB-CDC
    gadget address the firmware assigns itself when connected over USB
    (192.168.5.1), since that's the expected common case."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT key, value FROM settings WHERE key IN ('esp32_scanner_enabled', 'esp32_scanner_host')"
        ) as cursor:
            rows = await cursor.fetchall()
    values = {row["key"]: row["value"] for row in rows}
    enabled = values.get("esp32_scanner_enabled") == "1"
    host = values.get("esp32_scanner_host") or _ESP32_SCANNER_DEFAULT_HOST
    return (enabled, host)


async def set_esp32_scanner_settings(enabled: bool, host: str) -> None:
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('esp32_scanner_enabled', ?)",
            ("1" if enabled else "0",),
        )
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('esp32_scanner_host', ?)",
            (host or _ESP32_SCANNER_DEFAULT_HOST,),
        )
        await db.commit()


async def create_ear(name: str, token_hash: str, token_hint: str) -> int:
    async with _connect() as db:
        cursor = await db.execute(
            "INSERT INTO ears (name, token_hash, token_hint, created_at) VALUES (?, ?, ?, ?)",
            (name, token_hash, token_hint, datetime.now().isoformat(timespec="seconds")),
        )
        await db.commit()
        return cursor.lastrowid


async def list_ears() -> list[dict]:
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT e.id, e.name, e.token_hint, e.enabled, e.created_at, e.last_contact,"
            " e.last_address, e.software, e.heard_total, e.zone, e.ring, e.rssi_offsets,"
            " (SELECT COUNT(DISTINCT h.mac) FROM ear_heard h WHERE h.ear_id = e.id"
            "    AND h.last_heard >= ?) AS devices_today"
            " FROM ears e ORDER BY e.name COLLATE NOCASE",
            ((datetime.now() - timedelta(hours=24)).isoformat(),),
        ) as cursor:
            return [dict(row) for row in await cursor.fetchall()]


async def get_ear_by_token_hash(token_hash: str) -> Optional[dict]:
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, name, enabled FROM ears WHERE token_hash = ?", (token_hash,)
        ) as cursor:
            row = await cursor.fetchone()
    return dict(row) if row else None


async def update_ear(ear_id: int, name: Optional[str] = None, enabled: Optional[bool] = None,
                     zone: Optional[str] = None, ring: Optional[str] = None,
                     rssi_offsets: Optional[str] = None) -> bool:
    sets, args = [], []
    if rssi_offsets is not None:
        sets.append("rssi_offsets = ?")
        args.append(rssi_offsets or None)
    if zone is not None:
        sets.append("zone = ?")
        args.append(zone or None)
    if ring is not None:
        sets.append("ring = ?")
        args.append(ring if ring in ("outer", "inner") else None)
    if name is not None:
        sets.append("name = ?")
        args.append(name)
    if enabled is not None:
        sets.append("enabled = ?")
        args.append(1 if enabled else 0)
    if not sets:
        return False
    async with _connect() as db:
        cursor = await db.execute(f"UPDATE ears SET {', '.join(sets)} WHERE id = ?", (*args, ear_id))
        await db.commit()
        return cursor.rowcount > 0


async def delete_ear(ear_id: int) -> bool:
    async with _connect() as db:
        await db.execute("DELETE FROM ear_heard WHERE ear_id = ?", (ear_id,))
        cursor = await db.execute("DELETE FROM ears WHERE id = ?", (ear_id,))
        await db.commit()
        return cursor.rowcount > 0


async def note_ear_contact(ear_id: int, address: Optional[str], software: Optional[str], heard: int) -> None:
    async with _connect() as db:
        await db.execute(
            "UPDATE ears SET last_contact = ?, last_address = ?, software = COALESCE(?, software),"
            " heard_total = heard_total + ? WHERE id = ?",
            (datetime.now().isoformat(timespec="seconds"), address, software, heard, ear_id),
        )
        await db.commit()


async def record_ear_heard(rows: list[tuple]) -> None:
    """rows: (mac, ear_id, listener, age_seconds, last_rssi, best_rssi, hits)
    as handed over by ears.EarHub.drain()."""
    rows = [r for r in rows if not EXCLUDE.matches(r[0])]   # Never store
    if not rows:
        return
    now = datetime.now()
    async with _connect() as db:
        await db.executemany(
            "INSERT INTO ear_heard (mac, ear_id, listener, last_heard, last_rssi, best_rssi, hits)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(mac, ear_id, listener) DO UPDATE SET"
            "  last_heard = MAX(last_heard, excluded.last_heard),"
            "  last_rssi = excluded.last_rssi,"
            "  best_rssi = MAX(COALESCE(best_rssi, -127), excluded.best_rssi),"
            "  hits = hits + excluded.hits",
            [
                (mac, ear_id, listener,
                 (now - timedelta(seconds=age)).isoformat(timespec="seconds"),
                 last_rssi, best_rssi, hits)
                for mac, ear_id, listener, age, last_rssi, best_rssi, hits in rows
            ],
        )
        await db.commit()


async def get_ear_heard_for_device(mac: str, limit: int = 12) -> list[dict]:
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT h.ear_id, e.name AS ear_name, h.listener, h.last_heard, h.last_rssi,"
            " h.best_rssi, h.hits FROM ear_heard h JOIN ears e ON e.id = h.ear_id"
            " WHERE h.mac = ? ORDER BY h.last_heard DESC LIMIT ?",
            (mac.upper(), limit),
        ) as cursor:
            return [dict(row) for row in await cursor.fetchall()]


async def prune_ear_heard(days: int = 30) -> int:
    cutoff = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    async with _connect() as db:
        cursor = await db.execute("DELETE FROM ear_heard WHERE last_heard < ?", (cutoff,))
        await db.commit()
        return cursor.rowcount


_RTL433_DEFAULT_FREQUENCIES = "433.92M,868.3M"


async def get_rtl433_settings() -> tuple[bool, str]:
    """Whether optional sub-GHz (433/868 MHz) discovery via rtl_433 and an
    RTL-SDR dongle is enabled, and which frequencies to hop between.
    Defaults to enabled -- this only ever does anything if the rtl_433
    binary and an actual RTL-SDR are both present (see rtl433.py), so
    leaving it on by default is harmless for anyone without the hardware."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT key, value FROM settings WHERE key IN ('rtl433_enabled', 'rtl433_frequencies')"
        ) as cursor:
            rows = await cursor.fetchall()
    values = {row["key"]: row["value"] for row in rows}
    enabled = values.get("rtl433_enabled", "1") == "1"
    frequencies = values.get("rtl433_frequencies") or _RTL433_DEFAULT_FREQUENCIES
    return (enabled, frequencies)


async def set_rtl433_settings(enabled: bool, frequencies: str) -> None:
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('rtl433_enabled', ?)",
            ("1" if enabled else "0",),
        )
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('rtl433_frequencies', ?)",
            (frequencies or _RTL433_DEFAULT_FREQUENCIES,),
        )
        await db.commit()


def address_run(values: list[int], target: int, max_step: int) -> list[int]:
    """The run of address suffixes around `target` where each next one is at
    most `max_step` above the previous (sorted, distinct)."""
    vals = sorted(set(values) | {target})
    i = vals.index(target)
    lo = hi = i
    while lo > 0 and vals[lo] - vals[lo - 1] <= max_step:
        lo -= 1
    while hi < len(vals) - 1 and vals[hi + 1] - vals[hi] <= max_step:
        hi += 1
    return vals[lo:hi + 1]


ROLLOUT_MAX_STEP = 16
ROLLOUT_MIN_UNITS = 3


async def get_last_rssi(mac: str) -> Optional[int]:
    async with _connect() as db:
        async with db.execute(
            "SELECT rssi FROM sightings WHERE mac = ? ORDER BY timestamp DESC LIMIT 1", (mac,)
        ) as cursor:
            row = await cursor.fetchone()
    return row[0] if row else None


async def get_address_run(mac: str, days: int = 30) -> Optional[dict]:
    """Rollout clue (idea: AntiHunter Command Center's "sequentialMac" fleet
    rule, MIT): other fixed-address devices from the same maker block whose
    addresses are numbered close to this one, seen in the last `days`. A
    maker hands out addresses in order, so several units with near-consecutive
    addresses usually came out of one batch: one installer's cameras, a
    company's vans, a building's sensors. None if fewer than
    ROLLOUT_MIN_UNITS or the address is randomized/not a MAC."""
    mac = (mac or "").upper()
    if len(mac) != 17 or mac.count(":") != 5 or _is_randomized_mac(mac):
        return None
    prefix = mac[:9]
    since = (datetime.now() - timedelta(days=days)).isoformat()
    async with _connect() as db:
        async with db.execute(
            "SELECT mac FROM devices WHERE mac >= ? AND mac < ? AND last_seen >= ?",
            (prefix, prefix[:8] + ";", since),
        ) as cursor:
            macs = [r[0].upper() for r in await cursor.fetchall()]
    values = {}
    for m in macs:
        try:
            values[int(m[9:].replace(":", ""), 16)] = m
        except ValueError:
            continue
    target = int(mac[9:].replace(":", ""), 16)
    run = address_run(list(values), target, ROLLOUT_MAX_STEP)
    if len(run) < ROLLOUT_MIN_UNITS:
        return None
    return {"units": len(run), "first": values.get(run[0], mac), "last": values.get(run[-1], mac), "days": days}


MESH_KEEP_DAYS_DEFAULT = 90


async def get_mesh_settings() -> dict:
    """Mesh log targets ("" = off, a serial path or "tcp:host[:port]", see
    meshlog.parse_target) and how many days of messages to keep (0 = forever)."""
    async with _connect() as db:
        async with db.execute(
            "SELECT key, value FROM settings WHERE key IN "
            "('mesh_meshtastic', 'mesh_meshcore', 'mesh_keep_days', 'mesh_sniffers', 'mesh_hashtags', 'mesh_private')"
        ) as cursor:
            values = {k: v for k, v in await cursor.fetchall()}
    try:
        keep = int(values.get("mesh_keep_days", MESH_KEEP_DAYS_DEFAULT))
    except (TypeError, ValueError):
        keep = MESH_KEEP_DAYS_DEFAULT
    return {
        "meshtastic": values.get("mesh_meshtastic") or "",
        "meshcore": values.get("mesh_meshcore") or "",
        "keep_days": max(0, keep),
        # LoRa sniffers (bluewatch-lora firmware), one target per line.
        "sniffers": [x for x in (values.get("mesh_sniffers") or "").splitlines() if x.strip()],
        # MeshCore #hashtag channels to decrypt besides Public.
        "hashtags": [x for x in (values.get("mesh_hashtags") or "").split() if x.strip()],
        # Private channels the operator is a member of: [{network, name,
        # key}], key in base64 or hex. Never sent to the browser.
        "private": _json_list(values.get("mesh_private")),
    }


def _json_list(raw) -> list:
    try:
        value = json.loads(raw) if raw else []
    except ValueError:
        return []
    return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []


async def get_mesh_config() -> dict:
    """Config > Mesh: region, Meshtastic preset and channel, this node's
    name, its Meshtastic node number (made once), and the TCP tx key."""
    from . import meshtx
    raw = await get_raw_setting("mesh_config")
    try:
        cfg = json.loads(raw) if raw else {}
    except ValueError:
        cfg = {}
    if not isinstance(cfg, dict):
        cfg = {}
    changed = False
    if not cfg.get("node_id"):
        cfg["node_id"] = meshtx.new_node_id()
        changed = True
    cfg.setdefault("region", "EU")
    cfg.setdefault("meshtastic_preset", "LongFast")
    cfg.setdefault("meshtastic_channel", "LongFast")
    cfg.setdefault("node_name", "BlueWatch")
    cfg.setdefault("short_name", "BW")
    cfg.setdefault("tx_key", "")
    if changed:
        await set_setting("mesh_config", json.dumps(cfg))
    return cfg


async def set_mesh_config(cfg: dict) -> dict:
    await set_setting("mesh_config", json.dumps(cfg))
    return cfg


async def _mesh_radio_commands() -> list[str]:
    from . import meshtx
    try:
        return [s.command() for s in meshtx.radio_settings(await get_mesh_config()).values()]
    except Exception:
        return []


async def set_mesh_settings(meshtastic: str, meshcore: str, keep_days: int,
                            sniffers: Optional[list] = None, hashtags: Optional[list] = None,
                            private: Optional[list] = None) -> None:
    """`private`: [{network, name, key}], already checked; None keeps the
    saved list."""
    sniffers = [str(x).strip()[:200] for x in (sniffers or []) if str(x).strip()][:4]
    tags = []
    for t in hashtags or []:
        t = str(t).strip()
        if t:
            t = t if t.startswith("#") else "#" + t
            if t not in tags:
                tags.append(t[:40])
    async with _connect() as db:
        for key, value in (("mesh_meshtastic", (meshtastic or "").strip()[:200]),
                           ("mesh_meshcore", (meshcore or "").strip()[:200]),
                           ("mesh_sniffers", "\n".join(sniffers)),
                           ("mesh_hashtags", " ".join(tags[:20])),
                           ("mesh_keep_days", str(max(0, min(3650, int(keep_days)))))) + (
                (("mesh_private", json.dumps(private[:10])),) if private is not None else ()):
            await db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
        await db.commit()


async def add_mesh_message(msg) -> int:
    """Store one meshlog.MeshMessage. Returns its id."""
    async with _connect() as db:
        cursor = await db.execute(
            "INSERT INTO mesh_messages (received_at, network, channel, channel_idx, sender_id, sender_name, text, rssi, snr, hops, path) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (msg.received_at.isoformat(), msg.network, msg.channel, msg.channel_idx, msg.sender_id,
             msg.sender_name, msg.text, msg.rssi, msg.snr, msg.hops, getattr(msg, "path", None)),
        )
        await db.commit()
        return cursor.lastrowid


async def count_mesh_repeat(row_id: int) -> None:
    """The same message heard once more (a repeater, our own reply echoed)."""
    async with _connect() as db:
        await db.execute("UPDATE mesh_messages SET repeats = repeats + 1 WHERE id = ?", (row_id,))
        await db.commit()


async def get_mesh_messages(network: Optional[str] = None, query: Optional[str] = None,
                            before_id: Optional[int] = None, limit: int = 200) -> list[dict]:
    """Newest first. `query` matches text or sender name (case-insensitive)."""
    where, params = [], []
    if network:
        where.append("network = ?")
        params.append(network)
    if query:
        where.append("(text LIKE ? ESCAPE '\\' OR sender_name LIKE ? ESCAPE '\\')")
        like = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        params += [like, like]
    if before_id:
        where.append("id < ?")
        params.append(before_id)
    sql = "SELECT * FROM mesh_messages"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(max(1, min(1000, limit)))
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(sql, params) as cursor:
            return [dict(r) for r in await cursor.fetchall()]


async def get_mesh_counts(since: datetime) -> dict:
    """Messages and distinct senders per network since `since`."""
    async with _connect() as db:
        async with db.execute(
            "SELECT network, COUNT(*), COUNT(DISTINCT COALESCE(sender_id, sender_name)) "
            "FROM mesh_messages WHERE received_at >= ? GROUP BY network",
            (since.isoformat(),),
        ) as cursor:
            rows = await cursor.fetchall()
    return {r[0]: {"messages": r[1], "senders": r[2]} for r in rows}


async def prune_mesh_messages(keep_days: int) -> int:
    if keep_days <= 0:
        return 0
    cutoff = (datetime.now() - timedelta(days=keep_days)).isoformat()
    async with _connect() as db:
        cursor = await db.execute("DELETE FROM mesh_messages WHERE received_at < ?", (cutoff,))
        await db.commit()
        return cursor.rowcount


MESH_NODE_COLUMNS = ("network", "node", "name", "short_name", "role", "lat", "lon", "public_key",
                     "first_seen", "last_seen", "packets", "rssi", "best_rssi", "snr", "hops", "min_hops",
                     "hw", "battery", "voltage", "ch_util", "air_util", "temp", "humidity", "uptime", "telemetry_at")


async def save_mesh_nodes(rows: list[dict]) -> None:
    if not rows:
        return
    cols = ", ".join(MESH_NODE_COLUMNS)
    marks = ", ".join("?" for _ in MESH_NODE_COLUMNS)
    async with _connect() as db:
        await db.executemany(f"INSERT OR REPLACE INTO mesh_nodes ({cols}) VALUES ({marks})",
                             [tuple(r.get(c) for c in MESH_NODE_COLUMNS) for r in rows])
        await db.commit()


async def get_mesh_nodes(limit: int = 5000) -> list[dict]:
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM mesh_nodes ORDER BY last_seen DESC LIMIT ?", (limit,)) as cursor:
            return [dict(r) for r in await cursor.fetchall()]


MESH_ACTIVITY_DAYS = 30


async def save_mesh_links(rows: list[tuple]) -> None:
    """meshnodes.BOOK.take_links(): (network, a, b, packets, last_seen, snr)."""
    if not rows:
        return
    async with _connect() as db:
        await db.executemany("INSERT OR REPLACE INTO mesh_links (network, a, b, packets, last_seen, snr) "
                             "VALUES (?, ?, ?, ?, ?, ?)", rows)
        cutoff = (datetime.now() - timedelta(days=MESH_ACTIVITY_DAYS)).isoformat()
        await db.execute("DELETE FROM mesh_links WHERE last_seen < ?", (cutoff,))
        await db.commit()


async def get_mesh_links() -> list[dict]:
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM mesh_links ORDER BY last_seen DESC LIMIT 20000") as cursor:
            return [dict(r) for r in await cursor.fetchall()]


async def save_mesh_telemetry(rows: list[tuple]) -> None:
    """meshnodes.BOOK.take_telemetry(); drops rows over 30 days."""
    if not rows:
        return
    async with _connect() as db:
        await db.executemany("INSERT OR REPLACE INTO mesh_telemetry (network, node, ts, battery, voltage, ch_util, "
                             "air_util, temp, humidity, uptime) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
        cutoff = (datetime.now() - timedelta(days=MESH_ACTIVITY_DAYS)).isoformat()
        await db.execute("DELETE FROM mesh_telemetry WHERE ts < ?", (cutoff,))
        await db.commit()


async def get_mesh_telemetry(since: datetime) -> list[dict]:
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM mesh_telemetry WHERE ts >= ? ORDER BY ts", (since.isoformat(),)) as cursor:
            return [dict(r) for r in await cursor.fetchall()]


async def save_mesh_positions(rows: list[tuple]) -> None:
    """meshnodes.BOOK.take_positions(); drops rows over 30 days."""
    if not rows:
        return
    async with _connect() as db:
        await db.executemany("INSERT OR REPLACE INTO mesh_positions (network, node, ts, lat, lon) VALUES (?, ?, ?, ?, ?)", rows)
        cutoff = (datetime.now() - timedelta(days=MESH_ACTIVITY_DAYS)).isoformat()
        await db.execute("DELETE FROM mesh_positions WHERE ts < ?", (cutoff,))
        await db.commit()


async def get_mesh_positions(since: datetime) -> list[dict]:
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM mesh_positions WHERE ts >= ? ORDER BY ts LIMIT 50000", (since.isoformat(),)) as cursor:
            return [dict(r) for r in await cursor.fetchall()]


async def get_mesh_hours(since: datetime, network: Optional[str] = None, node: Optional[str] = None) -> list[tuple]:
    """Nodes heard per day and hour: (network, "YYYY-MM-DD", hour, nodes).
    With network and node: that node's minutes heard per day and hour."""
    sql = ("SELECT network, substr(ts, 1, 10), CAST(substr(ts, 12, 2) AS INTEGER), COUNT(DISTINCT node) "
           "FROM mesh_hits WHERE ts >= ?")
    args: list = [since.isoformat()]
    if network and node:
        sql = sql.replace("COUNT(DISTINCT node)", "COUNT(*)") + " AND network = ? AND node = ?"
        args += [network, node]
    sql += " GROUP BY 1, 2, 3"
    async with _connect() as db:
        async with db.execute(sql, args) as cursor:
            return [tuple(r) for r in await cursor.fetchall()]


async def get_mesh_hit_times(since: datetime) -> list[tuple]:
    """Every (network, node, minute) a mesh node was heard since then, for
    the Mesh 2 status lights (each node's usual gap between visits)."""
    async with _connect() as db:
        async with db.execute("SELECT network, node, ts FROM mesh_hits WHERE ts >= ?", (since.isoformat(),)) as cursor:
            return [tuple(r) for r in await cursor.fetchall()]


async def save_mesh_activity(hits: list[tuple], traffic: list[tuple]) -> None:
    """meshnodes.BOOK.take_activity() to the database; drops rows over 30 days."""
    if not hits and not traffic:
        return
    async with _connect() as db:
        await db.executemany("INSERT OR IGNORE INTO mesh_hits (network, node, ts) VALUES (?, ?, ?)", hits)
        await db.executemany(
            "INSERT INTO mesh_signal (network, ts, packets, rssi_sum, rssi_n, rssi_min, rssi_max, snr_sum, snr_n) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(network, ts) DO UPDATE SET "
            "packets = packets + excluded.packets, rssi_sum = rssi_sum + excluded.rssi_sum, rssi_n = rssi_n + excluded.rssi_n, "
            "rssi_min = MIN(COALESCE(rssi_min, excluded.rssi_min), COALESCE(excluded.rssi_min, rssi_min)), "
            "rssi_max = MAX(COALESCE(rssi_max, excluded.rssi_max), COALESCE(excluded.rssi_max, rssi_max)), "
            "snr_sum = snr_sum + excluded.snr_sum, snr_n = snr_n + excluded.snr_n", traffic)
        cutoff = (datetime.now() - timedelta(days=MESH_ACTIVITY_DAYS)).isoformat()
        await db.execute("DELETE FROM mesh_hits WHERE ts < ?", (cutoff,))
        await db.execute("DELETE FROM mesh_signal WHERE ts < ?", (cutoff,))
        await db.commit()


async def get_mesh_activity(since: datetime) -> dict:
    """Hits, traffic and messages since a time, oldest first, for the day ring."""
    out: dict = {"hits": [], "traffic": [], "messages": []}
    async with _connect() as db:
        async with db.execute("SELECT network, node, ts FROM mesh_hits WHERE ts >= ? ORDER BY ts", (since.isoformat(),)) as c:
            out["hits"] = [{"network": n, "node": node, "ts": datetime.fromisoformat(ts)} for n, node, ts in await c.fetchall()]
        async with db.execute("SELECT network, ts, packets, rssi_sum, rssi_n, rssi_min, rssi_max, snr_sum, snr_n FROM mesh_signal "
                              "WHERE ts >= ? ORDER BY ts", (since.isoformat(),)) as c:
            out["traffic"] = [{"network": n, "ts": datetime.fromisoformat(ts), "packets": p, "rssi_sum": rs, "rssi_n": rn,
                               "rssi_min": rmin, "rssi_max": rmax, "snr_sum": ss, "snr_n": sn}
                              for n, ts, p, rs, rn, rmin, rmax, ss, sn in await c.fetchall()]
        async with db.execute("SELECT received_at, network, channel, sender_id, sender_name, rssi, snr, hops FROM mesh_messages "
                              "WHERE received_at >= ? ORDER BY received_at", (since.isoformat(),)) as c:
            for ts, n, ch, sid, sname, rssi, snr, hops in await c.fetchall():
                try:
                    out["messages"].append({"ts": datetime.fromisoformat(str(ts)), "network": n, "channel": ch, "sender_id": sid,
                                            "sender_name": sname, "rssi": rssi, "snr": snr, "hops": hops})
                except ValueError:
                    continue
    return out


async def prune_mesh_nodes(keep_days: int) -> int:
    if keep_days <= 0:
        return 0
    cutoff = (datetime.now() - timedelta(days=keep_days)).isoformat()
    async with _connect() as db:
        cursor = await db.execute("DELETE FROM mesh_nodes WHERE last_seen < ?", (cutoff,))
        await db.commit()
        return cursor.rowcount


RTL433_METER_REGIONS = ("off", "eu", "na")


async def get_rtl433_meters() -> str:
    """Utility meter region for rtl_433: "off" (default), "eu" or "na".
    See rtl433.METER_REGIONS."""
    async with _connect() as db:
        async with db.execute("SELECT value FROM settings WHERE key = 'rtl433_meters'") as cursor:
            row = await cursor.fetchone()
    value = row[0] if row else "off"
    return value if value in RTL433_METER_REGIONS else "off"


async def set_rtl433_meters(region: str) -> None:
    if region not in RTL433_METER_REGIONS:
        raise ValueError(f"meter region must be one of {', '.join(RTL433_METER_REGIONS)}")
    async with _connect() as db:
        await db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('rtl433_meters', ?)", (region,))
        await db.commit()


_RF_LOG_MAX_ROWS = 5000


async def log_rf_event(model: Optional[str], device_key: Optional[str], rssi: Optional[float], raw: dict) -> None:
    """Append one raw rtl_433 decode to the temporary /rf firehose log --
    every event, un-deduplicated, independent of the devices table. Prunes
    down to the newest _RF_LOG_MAX_ROWS each time so this exploratory table
    never grows unbounded."""
    if EXCLUDE.matches(device_key):   # Never store
        return
    async with _connect() as db:
        await db.execute(
            "INSERT INTO rf_log (model, device_key, rssi, raw_json) VALUES (?, ?, ?, ?)",
            (model, device_key, rssi, json.dumps(raw)),
        )
        await db.execute(
            "DELETE FROM rf_log WHERE id NOT IN "
            "(SELECT id FROM rf_log ORDER BY id DESC LIMIT ?)",
            (_RF_LOG_MAX_ROWS,),
        )
        await db.commit()


_RF_BAND_KEEP_DAYS = 7


async def save_rf_band_rows(rows: list[tuple[str, dict]]) -> None:
    """Finished band-monitor buckets (rfband.BandMonitor.take_rows())."""
    if not rows:
        return
    cutoff = (datetime.now() - timedelta(days=_RF_BAND_KEEP_DAYS)).isoformat()
    async with _connect() as db:
        await db.executemany(
            "INSERT OR REPLACE INTO rf_band (freq, bucket, avg, max, n, decodes) VALUES (?, ?, ?, ?, ?, ?)",
            [(freq, r["start"].isoformat(), r["avg"], r["max"], r["n"], r["decodes"]) for freq, r in rows],
        )
        await db.execute("DELETE FROM rf_band WHERE bucket < ?", (cutoff,))
        await db.commit()


async def get_rf_band_history(since: datetime) -> list[dict]:
    async with _connect() as db:
        async with db.execute(
            "SELECT freq, bucket, avg, max, n, decodes FROM rf_band WHERE bucket >= ? ORDER BY bucket",
            (since.isoformat(),),
        ) as cursor:
            rows = await cursor.fetchall()
    out = []
    for freq, bucket, avg, mx, n, decodes in rows:
        try:
            start = datetime.fromisoformat(bucket)
        except ValueError:
            continue
        out.append({"freq": freq, "start": start, "avg": avg, "max": mx, "n": n, "decodes": decodes})
    return out


async def save_rf_band_event(event: dict) -> None:
    cutoff = (datetime.now() - timedelta(days=_RF_BAND_KEEP_DAYS * 4)).isoformat()
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO rf_band_events (freq, started, ended, baseline, peak) VALUES (?, ?, ?, ?, ?)",
            (event["freq"], event["started"].isoformat(),
             event["ended"].isoformat() if event.get("ended") else None,
             event["baseline"], event["peak"]),
        )
        await db.execute("DELETE FROM rf_band_events WHERE started < ?", (cutoff,))
        await db.commit()


async def get_rf_band_events(limit: int = 30) -> list[dict]:
    async with _connect() as db:
        async with db.execute(
            "SELECT freq, started, ended, baseline, peak FROM rf_band_events ORDER BY started DESC LIMIT ?",
            (limit,),
        ) as cursor:
            rows = await cursor.fetchall()
    return [
        {"freq": f, "started": st, "ended": en, "baseline": b, "peak": p,
         "delta": round(p - b, 1) if p is not None and b is not None else None,
         "kind": "broadband" if " + " in (f or "") else "band"}
        for f, st, en, b, p in rows
    ]


_rf_readings_pruned = 0.0


async def save_rf_reading(device_key: str, values: dict, rssi: Optional[float], now: Optional[datetime] = None) -> None:
    """One weather-station reading; the newest in each 5-minute bucket wins."""
    global _rf_readings_pruned
    from . import rfstations
    if EXCLUDE.matches(device_key):
        return
    now = now or datetime.now()
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO rf_readings (device_key, ts, values_json, rssi) VALUES (?, ?, ?, ?)",
            (device_key, rfstations.bucket(now).isoformat(), json.dumps(values), rssi),
        )
        if time.monotonic() - _rf_readings_pruned > 3600:
            _rf_readings_pruned = time.monotonic()
            cutoff = (now - timedelta(days=rfstations.KEEP_DAYS)).isoformat()
            await db.execute("DELETE FROM rf_readings WHERE ts < ?", (cutoff,))
        await db.commit()


async def get_rf_readings(since: datetime, device_key: Optional[str] = None) -> list[dict]:
    """Weather-station readings since a time, oldest first."""
    sql = "SELECT device_key, ts, values_json, rssi FROM rf_readings WHERE ts >= ?"
    params: list = [since.isoformat()]
    if device_key is not None:
        sql += " AND device_key = ?"
        params.append(device_key)
    async with _connect() as db:
        async with db.execute(sql + " ORDER BY ts", params) as cursor:
            rows = await cursor.fetchall()
    out = []
    for key, ts, vj, rssi in rows:
        try:
            out.append({"device_key": key, "ts": datetime.fromisoformat(ts), "values": json.loads(vj), "rssi": rssi})
        except (ValueError, TypeError):
            continue
    return out


_rf_hits_pruned = 0.0


async def save_rf_hit(key: str, cat: str, info: Optional[str], now: Optional[datetime] = None) -> None:
    """One rtl_433 device heard, for the RF day ring; one row per minute."""
    global _rf_hits_pruned
    from . import rfactivity
    now = now or datetime.now()
    async with _connect() as db:
        await db.execute("INSERT OR REPLACE INTO rf_hits (key, ts, cat, info) VALUES (?, ?, ?, ?)",
                         (key, rfactivity.minute(now, cat).isoformat(), cat, info))
        if time.monotonic() - _rf_hits_pruned > 3600:
            _rf_hits_pruned = time.monotonic()
            await db.execute("DELETE FROM rf_hits WHERE ts < ?", ((now - timedelta(days=rfactivity.KEEP_DAYS)).isoformat(),))
        await db.commit()


async def get_rf_hits(since: datetime) -> list[dict]:
    async with _connect() as db:
        async with db.execute("SELECT key, ts, cat, info FROM rf_hits WHERE ts >= ? ORDER BY ts", (since.isoformat(),)) as cursor:
            rows = await cursor.fetchall()
    out = []
    for key, ts, cat, info in rows:
        try:
            out.append({"key": key, "ts": datetime.fromisoformat(ts), "cat": cat, "info": info})
        except ValueError:
            continue
    return out


async def backfill_rf_hits() -> int:
    """Fill rf_hits from the raw RF log once (per rfactivity.BACKFILL)."""
    from . import rfactivity
    if await get_raw_setting("rf_hits_backfill") == rfactivity.BACKFILL:
        return 0
    zone = timefmt.server_zone()
    rows = {}
    async with _connect() as db:
        async with db.execute("SELECT timestamp, model, device_key, raw_json FROM rf_log WHERE device_key IS NOT NULL ORDER BY id") as cursor:
            for stamp, model, key, raw_json in await cursor.fetchall():
                try:
                    raw = json.loads(raw_json)
                    utc = datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc)
                    when = (utc.astimezone(zone) if zone else utc.astimezone()).replace(tzinfo=None)
                except (ValueError, TypeError):
                    continue
                cat = rfactivity.category(model, raw)
                rows[(key, rfactivity.minute(when, cat).isoformat())] = (cat, rfactivity.info(cat, raw))
        await db.execute("DELETE FROM rf_hits")
        await db.executemany("INSERT OR REPLACE INTO rf_hits (key, ts, cat, info) VALUES (?, ?, ?, ?)",
                             [(k, ts, c, i) for (k, ts), (c, i) in rows.items()])
        await db.commit()
    await set_setting("rf_hits_backfill", rfactivity.BACKFILL)
    return len(rows)


async def get_device_note_titles(macs: list[str]) -> dict:
    """First line of each device's note, used as a name where a device has
    no name of its own (weather stations)."""
    out: dict = {}
    async with _connect() as db:
        for start in range(0, len(macs), 400):
            subset = macs[start:start + 400]
            async with db.execute(
                f"SELECT mac, notes FROM devices WHERE notes IS NOT NULL AND mac IN ({', '.join('?' for _ in subset)})",
                subset,
            ) as cursor:
                for mac, notes in await cursor.fetchall():
                    title = (notes or "").strip().splitlines()[0].strip() if (notes or "").strip() else ""
                    if title:
                        out[mac] = title[:40]
    return out


async def backfill_rf_readings() -> int:
    """Fill rf_readings from the raw RF log once (per BACKFILL version), so
    stations show up with some history right after an upgrade."""
    from . import rfstations
    if await get_raw_setting("rf_readings_backfill") == rfstations.BACKFILL:
        return 0
    async with _connect() as db:
        await db.execute("DELETE FROM rf_readings")
        async with db.execute("SELECT timestamp, model, device_key, rssi, raw_json FROM rf_log "
                              "WHERE device_key IS NOT NULL ORDER BY id") as cursor:
            rows = await cursor.fetchall()
        cutoff = datetime.now() - timedelta(days=rfstations.KEEP_DAYS)
        batch = {}
        for stamp, model, key, rssi, raw_json in rows:
            if EXCLUDE.matches(key):
                continue
            try:
                raw = json.loads(raw_json)
                # rf_log.timestamp is SQLite's CURRENT_TIMESTAMP (UTC); store local like everything else.
                utc = datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc)
                zone = timefmt.server_zone()
                when = (utc.astimezone(zone) if zone else utc.astimezone()).replace(tzinfo=None)
            except (ValueError, TypeError):
                continue
            values = rfstations.stored_values(raw)
            if when < cutoff or not rfstations.is_station(model, values):
                continue
            batch[(key, rfstations.bucket(when).isoformat())] = (json.dumps(values), rssi)
        await db.executemany(
            "INSERT OR REPLACE INTO rf_readings (device_key, ts, values_json, rssi) VALUES (?, ?, ?, ?)",
            [(k, ts, vj, r) for (k, ts), (vj, r) in batch.items()],
        )
        await db.commit()
    await set_setting("rf_readings_backfill", rfstations.BACKFILL)
    return len(batch)


async def get_rf_log(limit: int = 200) -> list[dict]:
    """Newest-first raw rtl_433 events for the /rf page."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, timestamp, model, device_key, rssi, raw_json FROM rf_log "
            "ORDER BY id DESC LIMIT ?",
            (limit,),
        ) as cursor:
            rows = await cursor.fetchall()
    out = []
    for row in rows:
        try:
            raw = json.loads(row["raw_json"])
        except (json.JSONDecodeError, TypeError):
            raw = {}
        out.append({
            "id": row["id"],
            "timestamp": timefmt.utc_naive(row["timestamp"]),  # CURRENT_TIMESTAMP, UTC
            "model": row["model"],
            "device_key": row["device_key"],
            "rssi": row["rssi"],
            "raw": raw,
        })
    return out


async def get_custom_types() -> list[dict]:
    """User-defined device classification types (e.g. "Lawnmower"),
    added via Config > Classes -- on top of the hardcoded TYPE_*
    constants in classifier.py."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT key, icon, label FROM custom_types ORDER BY label COLLATE NOCASE") as cursor:
            rows = await cursor.fetchall()
    return [{"key": r["key"], "icon": r["icon"], "label": r["label"]} for r in rows]


async def add_custom_type(key: str, icon: str, label: str) -> None:
    async with _connect() as db:
        await db.execute(
            "INSERT INTO custom_types (key, icon, label) VALUES (?, ?, ?)",
            (key, icon, label),
        )
        await db.commit()


async def update_custom_type(key: str, icon: str, label: str) -> None:
    async with _connect() as db:
        await db.execute(
            "UPDATE custom_types SET icon = ?, label = ? WHERE key = ?",
            (icon, label, key),
        )
        await db.commit()


async def delete_custom_type(key: str) -> None:
    """Removes the custom type definition itself. Devices already
    classified under this key are left untouched -- they'll just show
    the generic Unknown icon/label until reassigned, same as a device
    with any other now-unrecognized type string would."""
    async with _connect() as db:
        await db.execute("DELETE FROM custom_types WHERE key = ?", (key,))
        await db.commit()


async def get_wigle_cache_entry(mac: str) -> Optional[dict]:
    """None means this MAC has never been checked against WiGLE. A dict
    (possibly with vendor=None) means it has -- callers should not query
    WiGLE again for it, to conserve the free-tier daily quota."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT vendor FROM wigle_lookup_cache WHERE mac = ?", (mac,)
        ) as cursor:
            row = await cursor.fetchone()
    return {"vendor": row["vendor"]} if row else None


async def set_wigle_cache_entry(mac: str, vendor: Optional[str]) -> None:
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO wigle_lookup_cache (mac, vendor, checked_at) "
            "VALUES (?, ?, CURRENT_TIMESTAMP)",
            (mac, vendor),
        )
        await db.commit()


async def get_watched_devices() -> list[Device]:
    """Get all watched (devices of interest)."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM devices WHERE watched = 1 ORDER BY last_seen DESC"
        ) as cursor:
            rows = await cursor.fetchall()
            return [_parse_device_row(row) for row in rows]


async def get_priority_devices(type_alert_types: tuple[str, ...], minutes: int = 1, limit: int = 25) -> list[Device]:
    """Devices that should always surface regardless of the main table's
    active filters: watched devices AND type-alert-listed devices (Config
    > Alerts), both gated to the last `minutes` (default 1 -- the
    operator explicitly wants this tight: gone the moment a device
    stops being seen, back the instant it is again, not a lingering
    grace period). This is meant to read as "here's what's actually
    here right now", not a permanent watch-list display (that already
    exists separately in Config > Alerts' own Watched Devices list,
    with no recency filter, by design). A watched device that hasn't
    been seen in the last minute has nothing to surface right now, so
    it drops out of this box until it's actually seen again --
    confirmed with the operator after the box kept showing two watched
    Flipper Zeros hours after they were last nearby.

    The type-alert half classifies candidates in Python
    (classify_device()) rather than filtering on the devices.device_type
    SQL column directly -- that column is essentially never populated by
    normal scanning (only the TUI's "list" command's auto-classify path
    ever writes it; the web dashboard has always computed it on the fly
    per request instead), so a raw SQL `device_type IN (...)` filter
    would silently never match most real devices. Caught live: a Flipper
    Zero that wasn't yet individually watched would not have appeared
    here despite "flipper" being on the operator's alert-type list, even
    though the same device rendered correctly as "Flipper Zero" in the
    main table (which does fall back to classify_device()).
    """
    from .classifier import classify_device

    cutoff = (datetime.now() - timedelta(minutes=minutes)).isoformat()
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM devices WHERE watched = 1 AND last_seen >= ? ORDER BY last_seen DESC",
            (cutoff,),
        ) as cursor:
            result = [_parse_device_row(row) for row in await cursor.fetchall()]
        result_macs = {d.mac for d in result}

        if type_alert_types:
            async with db.execute(
                "SELECT * FROM devices WHERE ignored = 0 AND watched = 0 "
                "AND last_seen >= ? ORDER BY last_seen DESC LIMIT 200",
                (cutoff,),
            ) as cursor:
                candidates = [_parse_device_row(row) for row in await cursor.fetchall()]
            for d in candidates:
                if d.mac in result_macs:
                    continue
                device_type = d.device_type or d.auto_type or classify_device(
                    d.vendor, d.friendly_name, d.service_uuids, d.device_class,
                    d.manufacturer_data, appearance=d.appearance,
                    service_data=d.service_data, mac=d.mac,
                )
                if device_type in type_alert_types:
                    result.append(d)
                    result_macs.add(d.mac)

        result.sort(key=lambda d: d.last_seen or datetime.min, reverse=True)
        return result[:limit]


async def get_last_seen_map() -> dict[str, datetime]:
    """MAC -> last_seen for every device; seeds the notification manager's
    memory of previous sightings so returns after an absence are recognised
    right after a restart too."""
    async with _connect() as db:
        async with db.execute(
            "SELECT mac, last_seen FROM devices WHERE last_seen IS NOT NULL"
        ) as cursor:
            rows = await cursor.fetchall()
    out: dict[str, datetime] = {}
    for mac, last_seen in rows:
        try:
            out[mac] = datetime.fromisoformat(last_seen)
        except (TypeError, ValueError):
            continue
    return out


# ---------------------------------------------------------------------------
# Statistics overview (the graphs at the top of the All devices page)
# ---------------------------------------------------------------------------
# The hourly "unique devices" query groups ~170k sightings from the last 24 h
# (about 1.6 s on a Raspberry Pi 3), so the result is cached for a few minutes
# and recomputed by at most one caller at a time.
_STATS_OVERVIEW_TTL = 300.0
_stats_overview_cache: tuple = (0.0, None)
_stats_overview_lock = None  # asyncio.Lock, created lazily inside the loop


def _auto_classify_detail(d: Device) -> tuple:
    """(type, confidence, reason) of a device row, ignoring any manual override."""
    from .classifier import classify_device_detail

    return classify_device_detail(
        d.vendor, d.friendly_name, d.service_uuids, d.device_class,
        d.manufacturer_data, appearance=d.appearance,
        service_data=d.service_data, mac=d.mac,
    )


def _auto_classify(d: Device) -> str:
    """Automatic classification of a device row (ignores any manual override)."""
    return _auto_classify_detail(d)[0]


def _computed_device_type(d: Device) -> str:
    """The type the dashboard shows: the manual override, else the stored
    automatic type, else a fresh classification."""
    return d.device_type or d.auto_type or _auto_classify(d)


# Signature of what the automatic type was last computed from, per device, so
# upsert_device() only re-classifies when the inputs actually changed.
_auto_type_sig: dict = {}


def _classification_signature(d: Device) -> int:
    return hash(repr((
        d.friendly_name, d.vendor, d.service_uuids, d.manufacturer_data,
        d.service_data, d.appearance, d.device_class,
    )))


async def _refresh_auto_type(device: Device) -> None:
    """Store the automatic type when it is missing or its inputs changed."""
    sig = _classification_signature(device)
    if device.auto_type is not None and _auto_type_sig.get(device.mac) == sig:
        return
    new_type, grade, _ = _auto_classify_detail(device)
    _auto_type_sig[device.mac] = sig
    if new_type != device.auto_type or grade != device.auto_confidence:
        async with _connect() as db:
            await db.execute("UPDATE devices SET auto_type = ?, auto_confidence = ? WHERE mac = ?",
                             (new_type, grade, device.mac))
            await db.commit()
        device.auto_type, device.auto_confidence = new_type, grade


async def recompute_auto_types(after_rowid: int = 0, limit: int = 200) -> tuple[int, int, int]:
    """Recompute the stored automatic type for one batch of devices, in place.
    Returns (last rowid handled, devices looked at, devices whose type changed);
    looked at == 0 means the pass is finished."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT rowid AS rid, * FROM devices WHERE rowid > ? ORDER BY rowid LIMIT ?", (after_rowid, limit)
        ) as cursor:
            rows = await cursor.fetchall()
        changed = 0
        last = after_rowid
        for r in rows:
            last = r["rid"]
            d = _parse_device_row(r)
            new_type, grade, _ = _auto_classify_detail(d)
            _auto_type_sig[d.mac] = _classification_signature(d)
            if new_type != d.auto_type or grade != d.auto_confidence:
                await db.execute("UPDATE devices SET auto_type = ?, auto_confidence = ? WHERE mac = ?",
                                 (new_type, grade, d.mac))
                changed += new_type != d.auto_type
        await db.commit()
    return last, len(rows), changed


async def backfill_auto_types(limit: int = 200) -> int:
    """Classify devices that have no stored automatic type yet. Returns how
    many were done (0 = nothing left)."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM devices WHERE auto_type IS NULL LIMIT ?", (limit,)
        ) as cursor:
            devices = [_parse_device_row(r) for r in await cursor.fetchall()]
        for d in devices:
            new_type, grade, _ = _auto_classify_detail(d)
            _auto_type_sig[d.mac] = _classification_signature(d)
            await db.execute("UPDATE devices SET auto_type = ?, auto_confidence = ? WHERE mac = ?",
                             (new_type, grade, d.mac))
        await db.commit()
    return len(devices)


async def _devices_by_mac(db, macs: list) -> dict:
    out: dict = {}
    for i in range(0, len(macs), 500):
        chunk = macs[i:i + 500]
        placeholders = ", ".join("?" for _ in chunk)
        async with db.execute(
            f"SELECT * FROM devices WHERE mac IN ({placeholders})", chunk
        ) as cursor:
            for row in await cursor.fetchall():
                out[row["mac"]] = _parse_device_row(row)
    return out


async def get_stats_overview(force: bool = False, stale_ok: bool = False) -> dict:
    """Data for the statistics graphs: unique devices per hour for the last 24 h
    (split by type) and the type mix of the devices active right now.

    stale_ok: return whatever is cached, however old (the daemon refreshes it
    in the background), and only compute inline when nothing is cached yet."""
    global _stats_overview_cache, _stats_overview_lock
    import asyncio
    from .classifier import get_type_label

    cached_at, cached = _stats_overview_cache
    if cached is not None and stale_ok and not force:
        return cached
    if cached is not None and not force and time.monotonic() - cached_at < _STATS_OVERVIEW_TTL:
        return cached
    if _stats_overview_lock is None:
        _stats_overview_lock = asyncio.Lock()
    async with _stats_overview_lock:
        cached_at, cached = _stats_overview_cache
        if cached is not None and not force and time.monotonic() - cached_at < _STATS_OVERVIEW_TTL:
            return cached

        now = datetime.now()
        current_hour = now.replace(minute=0, second=0, microsecond=0)
        hour_starts = [current_hour - timedelta(hours=23 - i) for i in range(24)]
        hour_keys = [h.strftime("%Y-%m-%dT%H") for h in hour_starts]
        since = hour_starts[0].isoformat()
        active_since = (now - timedelta(minutes=15)).isoformat()

        async with _connect() as db:
            db.row_factory = aiosqlite.Row
            if await hourly_seen_ready():
                query = "SELECT hour AS h, mac FROM hourly_seen WHERE hour >= ?"
                params = (hour_keys[0],)
            else:  # rollup not filled yet: fall back to the (slow) raw scan
                query = ("SELECT substr(timestamp, 1, 13) AS h, mac FROM sightings "
                         "WHERE timestamp >= ? GROUP BY h, mac")
                params = (since,)
            async with db.execute(query, params) as cursor:
                pairs = [(r["h"], r["mac"]) for r in await cursor.fetchall()]
            macs = sorted({m for _, m in pairs})
            # Only the type is needed: read the stored one (light query) and
            # fall back to a full classification for the rare device without.
            type_of: dict = {}
            missing: list = []
            for i in range(0, len(macs), 500):
                chunk = macs[i:i + 500]
                placeholders = ", ".join("?" for _ in chunk)
                async with db.execute(
                    f"SELECT mac, COALESCE(device_type, auto_type) FROM devices WHERE mac IN ({placeholders})",
                    chunk,
                ) as cursor:
                    for mac, t in await cursor.fetchall():
                        if t:
                            type_of[mac] = t
                        else:
                            missing.append(mac)
            if missing:
                for mac, device in (await _devices_by_mac(db, missing)).items():
                    type_of[mac] = _computed_device_type(device)
            active_types: dict = {}
            active_total = 0
            async with db.execute(
                "SELECT COALESCE(device_type, auto_type, 'unknown'), COUNT(*) FROM devices "
                "WHERE last_seen >= ? GROUP BY 1",
                (active_since,),
            ) as cursor:
                for t, n in await cursor.fetchall():
                    active_types[t] = n
                    active_total += n

        per_hour: dict = {k: {} for k in hour_keys}
        totals: dict = {}
        for h, mac in pairs:
            bucket = per_hour.get(h)
            t = type_of.get(mac)
            if bucket is None or t is None:
                continue
            bucket[t] = bucket.get(t, 0) + 1
            totals[t] = totals.get(t, 0) + 1

        labels = {t: get_type_label(t) for t in set(totals) | set(active_types)}
        result = {
            "generated": now.isoformat(),
            "hours": [
                {"hour": k, "label": k[-2:], "unique": sum(per_hour[k].values()), "types": per_hour[k]}
                for k in hour_keys
            ],
            "current_hour": hour_keys[-1],
            "types_24h": totals,
            "active_now": {
                "window_minutes": 15,
                "total": active_total,
                "types": active_types,
            },
            "type_labels": labels,
        }
        _stats_overview_cache = (time.monotonic(), result)
        return result


def _confidence_floor(min_confidence: Optional[str]) -> list:
    """The auto_confidence values at or above `min_confidence`."""
    order = ["low", "medium", "high"]
    return order[order.index(min_confidence):] if min_confidence in order else order


async def record_type_alerts(type_alert_types, regap_minutes: int = 5, active_seconds: int = 45,
                             min_confidence: str = "low") -> int:
    """Create or refresh the sticky dashboard alerts for devices that are on the
    watchlist or of an alert type (drone, Flipper, camera ...) and were seen just
    now. An alert stays until someone dismisses it. A dismissed alert stays
    dismissed while the device is still around; the device coming back after
    `regap_minutes` away opens a new one. Returns the number of new alerts."""
    types = [t for t in (type_alert_types or []) if t]
    now = datetime.now()
    cutoff = (now - timedelta(seconds=active_seconds)).isoformat()
    condition = "watched = 1"
    params: list = [cutoff]
    if types:
        # A confidence set by hand decides. Otherwise a manual type is
        # certain; an automatic one must reach the minimum confidence, except
        # drones (they always alert). A device not graded yet
        # (auto_confidence NULL, before the recompute) counts as sure.
        floor = _confidence_floor(min_confidence)
        marks = ', '.join('?' for _ in floor)
        condition += (f" OR (COALESCE(device_type, auto_type) IN ({', '.join('?' for _ in types)})"
                      f" AND (manual_confidence IN ({marks}) OR (manual_confidence IS NULL"
                      " AND (device_type IS NOT NULL OR auto_type = 'drone' OR auto_confidence IS NULL"
                      f" OR auto_confidence IN ({marks}))))"
                      # Heard at least twice (one advert can be a corrupted
                      # packet), except drones and anything set by hand.
                      " AND (total_sightings >= 2 OR auto_type = 'drone' OR device_type IS NOT NULL"
                      " OR manual_confidence IS NOT NULL))")
        params += types + floor + floor
    created = 0
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT mac, watched, COALESCE(device_type, auto_type) AS t, last_seen FROM devices "
            f"WHERE ignored = 0 AND last_seen >= ? AND ({condition})",
            params,
        ) as cursor:
            seen = await cursor.fetchall()
        for row in seen:
            async with db.execute(
                "SELECT id, last_seen, dismissed_at FROM type_alerts WHERE mac = ? ORDER BY id DESC LIMIT 1",
                (row["mac"],),
            ) as cursor:
                latest = await cursor.fetchone()
            new_alert = latest is None
            if latest is not None and latest["dismissed_at"] is not None:
                try:
                    gap = (datetime.fromisoformat(row["last_seen"]) - datetime.fromisoformat(latest["last_seen"])).total_seconds() / 60
                except (TypeError, ValueError):
                    gap = 0
                new_alert = gap >= regap_minutes
            if new_alert:
                reason = "watched" if row["watched"] else "type"
                await db.execute(
                    "INSERT INTO type_alerts (mac, device_type, reason, first_seen, last_seen) VALUES (?, ?, ?, ?, ?)",
                    (row["mac"], row["t"], reason, row["last_seen"], row["last_seen"]),
                )
                created += 1
            else:
                await db.execute("UPDATE type_alerts SET last_seen = ? WHERE id = ?", (row["last_seen"], latest["id"]))
        await db.commit()
    return created


async def get_open_drone_alerts(limit: int = 20) -> list[dict]:
    """Open drone alerts with the device's own fields and last RSSI, in one
    query. Drones are picked in SQL, so no number of other open alerts can
    push a drone out of the list (the warning pop-up polls this every 4 s)."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT a.id, a.mac, a.first_seen, a.last_seen, d.friendly_name, d.vendor, d.bt_type, "
            "d.rf_state, d.drone_state, "
            "(SELECT s.rssi FROM sightings s WHERE s.mac = a.mac ORDER BY s.timestamp DESC LIMIT 1) AS rssi "
            "FROM type_alerts a LEFT JOIN devices d ON d.mac = a.mac "
            "WHERE a.dismissed_at IS NULL AND COALESCE(d.device_type, d.auto_type, a.device_type) = 'drone' "
            "ORDER BY a.last_seen DESC LIMIT ?",
            (limit,),
        ) as cursor:
            rows = [dict(r) for r in await cursor.fetchall()]
    for r in rows:
        state = {}
        for key in ("rf_state", "drone_state"):
            try:
                src = json.loads(r.pop(key) or "null")
            except (TypeError, ValueError):
                src = None
            if isinstance(src, dict):
                state.update({k: v for k, v in src.items() if isinstance(v, (str, int, float, bool))})
        r["state"] = state
    return rows


async def get_open_type_alerts(limit: int = 50) -> list[dict]:
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT a.id, a.mac, a.reason, a.first_seen, a.last_seen, COALESCE(d.device_type, d.auto_type, a.device_type) AS type, "
            "d.friendly_name, d.vendor, d.watched FROM type_alerts a LEFT JOIN devices d ON d.mac = a.mac "
            "WHERE a.dismissed_at IS NULL ORDER BY a.last_seen DESC LIMIT ?",
            (limit,),
        ) as cursor:
            return [dict(r) for r in await cursor.fetchall()]


async def dismiss_type_alert(alert_id: Optional[int] = None) -> int:
    """Dismiss one alert, or all open ones when alert_id is None."""
    now = datetime.now().isoformat()
    async with _connect() as db:
        if alert_id is None:
            cursor = await db.execute("UPDATE type_alerts SET dismissed_at = ? WHERE dismissed_at IS NULL", (now,))
        else:
            cursor = await db.execute(
                "UPDATE type_alerts SET dismissed_at = ? WHERE id = ? AND dismissed_at IS NULL", (now, alert_id)
            )
        await db.commit()
        return cursor.rowcount


async def cleanup_type_alerts(days: int = 30) -> int:
    cutoff = (datetime.now() - timedelta(days=days)).isoformat()
    async with _connect() as db:
        cursor = await db.execute(
            "DELETE FROM type_alerts WHERE dismissed_at IS NOT NULL AND dismissed_at < ?", (cutoff,)
        )
        await db.commit()
        return cursor.rowcount


_CAT_STATS_TTL = 10.0
_cat_stats_cache: tuple = (0.0, None)


async def get_category_stats() -> dict:
    """Numbers for the dashboard sidebar: per category the device count, how many
    are here right now, open alerts and 24 h of activity. Cached briefly."""
    global _cat_stats_cache
    cached_at, cached = _cat_stats_cache
    if cached is not None and time.monotonic() - cached_at < _CAT_STATS_TTL:
        return cached
    now = datetime.now()
    present_cut = (now - timedelta(seconds=60)).isoformat()
    current_hour = now.replace(minute=0, second=0, microsecond=0)
    hour_keys = [(current_hour - timedelta(hours=23 - i)).strftime("%Y-%m-%dT%H") for i in range(24)]
    idx = {k: i for i, k in enumerate(hour_keys)}
    groups: dict = {}

    def entry(gid):
        return groups.setdefault(str(gid), {"total": 0, "present": 0, "alerts": 0, "activity": [0] * 24})

    async with _connect() as db:
        async with db.execute(
            "SELECT group_id, COUNT(*), SUM(CASE WHEN last_seen >= ? THEN 1 ELSE 0 END) "
            "FROM devices WHERE group_id IS NOT NULL GROUP BY group_id", (present_cut,)
        ) as cursor:
            for gid, total, present in await cursor.fetchall():
                e = entry(gid); e["total"] = total; e["present"] = present or 0
        async with db.execute(
            "SELECT h.hour, d.group_id, COUNT(*) FROM hourly_seen h JOIN devices d ON d.mac = h.mac "
            "WHERE h.hour >= ? AND d.group_id IS NOT NULL GROUP BY h.hour, d.group_id", (hour_keys[0],)
        ) as cursor:
            for hour, gid, n in await cursor.fetchall():
                if hour in idx:
                    entry(gid)["activity"][idx[hour]] = n
        async with db.execute(
            "SELECT d.group_id, COUNT(*) FROM type_alerts a LEFT JOIN devices d ON d.mac = a.mac "
            "WHERE a.dismissed_at IS NULL GROUP BY d.group_id"
        ) as cursor:
            for gid, n in await cursor.fetchall():
                if gid is not None:
                    entry(gid)["alerts"] = n

    result = {"groups": groups}
    _cat_stats_cache = (time.monotonic(), result)
    return result


_radar_cache: dict = {}  # window -> (monotonic time, rows)


async def get_radar_devices(window_seconds: int = 300, limit: int = 500) -> list[dict]:
    """Devices seen within the window with their latest RSSI, for the radar page.
    Cached for 2 s (several open radars must not each hit the database)."""
    window_seconds = max(30, min(int(window_seconds), 3600))
    cached = _radar_cache.get(window_seconds)
    if cached and time.monotonic() - cached[0] < 2.0:
        return cached[1]
    cutoff = (datetime.now() - timedelta(seconds=window_seconds)).isoformat()
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT d.mac, d.friendly_name, d.vendor, COALESCE(d.device_type, d.auto_type) AS type, "
            "d.watched, d.group_id, d.last_seen, d.total_sightings, d.bt_type, "
            "(SELECT s.rssi FROM sightings s WHERE s.mac = d.mac ORDER BY s.timestamp DESC LIMIT 1) AS rssi "
            "FROM devices d WHERE d.ignored = 0 AND d.last_seen >= ? "
            "ORDER BY d.last_seen DESC LIMIT ?",
            (cutoff, limit),
        ) as cursor:
            rows = [dict(r) for r in await cursor.fetchall()]
    _radar_cache[window_seconds] = (time.monotonic(), rows)
    return rows


async def hourly_seen_ready() -> bool:
    return (await get_raw_setting("hourly_seen_backfill")) == "done"


async def backfill_hourly_seen(max_days: int = 3) -> bool:
    """Fill hourly_seen from the existing sightings, a few days per call so the
    write lock is only held briefly. Returns True once everything is done."""
    async with _connect() as db:
        async with db.execute(
            "SELECT DISTINCT substr(timestamp, 1, 10) FROM sightings "
            "WHERE timestamp >= '2020' ORDER BY 1"
        ) as cursor:
            days = [r[0] for r in await cursor.fetchall()]
    done_raw = await get_raw_setting("hourly_seen_backfill_days", "")
    done = set(done_raw.split(",")) if done_raw else set()
    todo = [d for d in days if d not in done]
    for day in todo[:max_days]:
        async with _connect() as db:
            await db.execute(
                "INSERT OR IGNORE INTO hourly_seen (hour, mac) "
                "SELECT substr(timestamp, 1, 13), mac FROM sightings "
                "WHERE timestamp >= ? AND timestamp < ? GROUP BY 1, 2",
                (day, day + "~"),
            )
            await db.commit()
        done.add(day)
    if len(todo) <= max_days:
        await set_setting("hourly_seen_backfill", "done")
        await set_setting("hourly_seen_backfill_days", "")
        return True
    await set_setting("hourly_seen_backfill_days", ",".join(sorted(done)))
    return False


async def get_recent_sightings(mac: str, minutes: int = 15) -> list[dict]:
    """Sightings in the last `minutes` minutes, for the Device Details
    modal's live signal-strength panel (see api_device_live_signal()) --
    a short, cheap window meant to be polled every few seconds while the
    modal is open, deliberately separate from get_rssi_history()'s
    multi-day charting query so a fast poll loop never has to scan a
    large date range just to get the last minute's worth of data.

    Cutoff is computed in Python (datetime.now(), which matches the
    naive-local timestamps actually stored in `sightings`) rather than
    via SQL datetime('now', ...) -- SQLite's datetime('now') returns
    UTC, so comparing it directly against our local-time-naive stored
    values silently shifts the window by the host's UTC offset (harmless
    for a multi-day window elsewhere in this file, but catastrophic for
    a 15-minute one: on this host's UTC+2 offset it was pulling in the
    last ~2h15m instead of 15 minutes -- caught by testing this
    endpoint live against real data before shipping it)."""
    cutoff = (datetime.now() - timedelta(minutes=minutes)).isoformat()
    async with _connect() as db:
        async with db.execute(
            """
            SELECT timestamp, rssi
            FROM sightings
            WHERE mac = ? AND timestamp > ?
            ORDER BY timestamp ASC
            """,
            (mac, cutoff)
        ) as cursor:
            rows = await cursor.fetchall()
            return [{"timestamp": row[0], "rssi": row[1]} for row in rows]


async def get_rssi_history(mac: str, days: int = 7) -> list[dict]:
    """Get RSSI history for a device for charting."""
    async with _connect() as db:
        async with db.execute(
            """
            SELECT timestamp, rssi
            FROM sightings
            WHERE mac = ? AND rssi IS NOT NULL AND timestamp > ?
            ORDER BY timestamp ASC
            """,
            (mac, _days_ago(days))
        ) as cursor:
            rows = await cursor.fetchall()
            return [
                {"timestamp": row[0], "rssi": row[1]}
                for row in rows
            ]


# ============================================================================
# Dwell Time Analysis
# ============================================================================

async def get_dwell_time(mac: str, days: int = 30, gap_minutes: int = 15) -> dict:
    """Calculate dwell time statistics for a device.

    Dwell time is calculated as continuous presence periods, where gaps
    larger than gap_minutes start a new session.

    Returns:
        dict with total_minutes, session_count, avg_session_minutes,
        longest_session_minutes, sessions list
    """
    async with _connect() as db:
        async with db.execute(
            """
            SELECT timestamp FROM sightings
            WHERE mac = ? AND timestamp > ?
            ORDER BY timestamp ASC
            """,
            (mac, _days_ago(days))
        ) as cursor:
            rows = await cursor.fetchall()

    if not rows:
        return {
            "total_minutes": 0,
            "session_count": 0,
            "avg_session_minutes": 0,
            "longest_session_minutes": 0,
            "sessions": []
        }

    # Parse timestamps and calculate sessions
    timestamps = [datetime.fromisoformat(row[0]) for row in rows]
    gap_threshold = gap_minutes * 60  # Convert to seconds

    sessions = []
    session_start = timestamps[0]
    session_end = timestamps[0]

    for i in range(1, len(timestamps)):
        gap = (timestamps[i] - session_end).total_seconds()
        if gap > gap_threshold:
            # End current session, start new one
            duration = (session_end - session_start).total_seconds() / 60
            sessions.append({
                "start": session_start.isoformat(),
                "end": session_end.isoformat(),
                "duration_minutes": round(duration, 1)
            })
            session_start = timestamps[i]
        session_end = timestamps[i]

    # Don't forget the last session
    duration = (session_end - session_start).total_seconds() / 60
    sessions.append({
        "start": session_start.isoformat(),
        "end": session_end.isoformat(),
        "duration_minutes": round(duration, 1)
    })

    total_minutes = sum(s["duration_minutes"] for s in sessions)
    longest = max(s["duration_minutes"] for s in sessions) if sessions else 0

    return {
        "total_minutes": round(total_minutes, 1),
        "session_count": len(sessions),
        "avg_session_minutes": round(total_minutes / len(sessions), 1) if sessions else 0,
        "longest_session_minutes": round(longest, 1),
        "sessions": sessions[-10:]  # Return last 10 sessions
    }


# ============================================================================
# Device Correlation Analysis
# ============================================================================

def _sessions_from_timestamps(timestamps: list[datetime], gap_seconds: float) -> list[tuple[datetime, datetime]]:
    """Collapse a sorted list of sighting timestamps into presence sessions.

    A gap larger than ``gap_seconds`` between consecutive sightings ends the
    current session and starts a new one. Returns a list of (start, end)
    tuples — start is an "arrival" (came online), end is a "departure"
    (went offline).
    """
    if not timestamps:
        return []

    sessions: list[tuple[datetime, datetime]] = []
    start = end = timestamps[0]
    for ts in timestamps[1:]:
        if (ts - end).total_seconds() > gap_seconds:
            sessions.append((start, end))
            start = ts
        end = ts
    sessions.append((start, end))
    return sessions


def _count_aligned_events(
    target_events: list[datetime],
    candidate_events: list[datetime],
    window_seconds: float,
) -> int:
    """Count target events that have a candidate event within ``window_seconds``.

    Both lists must be sorted ascending. Each target event contributes at most
    one match, so the result is in ``[0, len(target_events)]``.
    """
    if not target_events or not candidate_events:
        return 0

    matched = 0
    for event in target_events:
        idx = bisect.bisect_left(candidate_events, event)
        # Nearest candidate event is either at idx or idx-1.
        nearest = None
        if idx < len(candidate_events):
            nearest = (candidate_events[idx] - event).total_seconds()
        if idx > 0:
            prev = (event - candidate_events[idx - 1]).total_seconds()
            nearest = prev if nearest is None else min(nearest, prev)
        if nearest is not None and nearest <= window_seconds:
            matched += 1
    return matched


async def get_correlated_devices(
    mac: str,
    days: int = 30,
    window_minutes: int = 5,
    gap_minutes: int = 15,
    edge_minutes: Optional[int] = None,
) -> list[dict]:
    """Find devices that share presence patterns with the target device.

    Two complementary signals are combined, so this surfaces devices that may
    belong to the same person or group:

    * **Co-occurrence** — how often the two devices are seen at the same time
      (within ``window_minutes``).
    * **Transition sync** — how often they come online and go offline around
      the same time. Sightings are collapsed into presence sessions (a gap
      longer than ``gap_minutes`` starts a new session); a candidate's
      session arrivals/departures are matched against the target's within
      ``edge_minutes``. This distinguishes devices that genuinely arrive and
      leave together from those that merely happen to be around a lot.

    Args:
        mac: Target device MAC address
        days: Number of days to analyze
        window_minutes: Time window for co-occurrence (default 5 minutes)
        gap_minutes: Idle gap that ends a presence session (default 15 minutes)
        edge_minutes: Tolerance for matching arrivals/departures
            (defaults to ``window_minutes``)

    Returns:
        List of correlated devices, each with a combined ``correlation_score``
        plus the ``cooccurrence_score`` and ``transition_score`` components and
        the number of synced arrivals/departures.
    """
    if edge_minutes is None:
        edge_minutes = window_minutes
    edge_seconds = edge_minutes * 60
    gap_seconds = gap_minutes * 60

    async with _connect() as db:
        db.row_factory = aiosqlite.Row

        # Get all sightings of the target device (ordered, for session building).
        async with db.execute(
            """
            SELECT timestamp FROM sightings
            WHERE mac = ? AND timestamp > ?
            ORDER BY timestamp ASC
            """,
            (mac, _days_ago(days))
        ) as cursor:
            target_rows = await cursor.fetchall()

        if not target_rows:
            return []

        target_count = len(target_rows)
        target_ts = [datetime.fromisoformat(row[0]) for row in target_rows]
        target_sessions = _sessions_from_timestamps(target_ts, gap_seconds)
        target_arrivals = [s[0] for s in target_sessions]
        target_departures = [s[1] for s in target_sessions]
        target_edge_count = len(target_arrivals) + len(target_departures)

        # Candidate pool: devices co-occurring with the target. We pull a wider
        # pool than we return so transition sync can re-rank the results.
        #
        # Each window bound is computed from s1 with datetime() and rewritten to
        # the 'T'-separated form that timestamps are stored in, so the bare,
        # indexed s2.timestamp can be range-compared as a raw string. Wrapping
        # the column itself in datetime() (the obvious way to normalize) forces a
        # full scan of the sightings table per target sighting; seeking the index
        # instead turns a ~30s query into single-digit milliseconds on a large
        # database. datetime() truncates to whole seconds, so the upper bound is
        # the next second (exclusive) to keep the boundary second inclusive,
        # exactly matching the previous datetime()-on-both-sides comparison.
        async with db.execute(
            """
            SELECT
                s2.mac,
                d.vendor,
                d.friendly_name,
                d.device_type,
                COUNT(*) as co_occurrences,
                d.total_sightings
            FROM sightings s1
            JOIN sightings s2 ON s2.mac != s1.mac
                AND s2.timestamp >= replace(datetime(s1.timestamp, ?), ' ', 'T')
                AND s2.timestamp <  replace(datetime(s1.timestamp, ?, '+1 second'), ' ', 'T')
            JOIN devices d ON d.mac = s2.mac
            WHERE s1.mac = ?
                AND s1.timestamp > ?
                AND d.ignored = 0
            GROUP BY s2.mac
            HAVING co_occurrences >= 2
            ORDER BY co_occurrences DESC
            LIMIT 50
            """,
            (f"-{window_minutes} minutes", f"+{window_minutes} minutes", mac, _days_ago(days))
        ) as cursor:
            rows = await cursor.fetchall()

        if not rows:
            return []

        # Fetch every candidate's sightings in one pass and group by MAC so we
        # can build their presence sessions in Python.
        candidate_macs = [row["mac"] for row in rows]
        placeholders = ", ".join("?" for _ in candidate_macs)
        async with db.execute(
            f"""
            SELECT mac, timestamp FROM sightings
            WHERE mac IN ({placeholders}) AND timestamp > ?
            ORDER BY mac ASC, timestamp ASC
            """,
            (*candidate_macs, _days_ago(days))
        ) as cursor:
            sighting_rows = await cursor.fetchall()

        sightings_by_mac: dict[str, list[datetime]] = {}
        for row in sighting_rows:
            sightings_by_mac.setdefault(row["mac"], []).append(
                datetime.fromisoformat(row["timestamp"])
            )

        results = []
        for row in rows:
            # Co-occurrence: ratio of co-sightings to the target's sightings.
            cooccurrence_score = min(100, round((row["co_occurrences"] / target_count) * 100))

            # Transition sync: how many of the target's arrivals/departures the
            # candidate matches with one of its own.
            cand_sessions = _sessions_from_timestamps(
                sightings_by_mac.get(row["mac"], []), gap_seconds
            )
            cand_arrivals = [s[0] for s in cand_sessions]
            cand_departures = [s[1] for s in cand_sessions]
            synced_arrivals = _count_aligned_events(target_arrivals, cand_arrivals, edge_seconds)
            synced_departures = _count_aligned_events(target_departures, cand_departures, edge_seconds)
            transition_score = (
                round(((synced_arrivals + synced_departures) / target_edge_count) * 100)
                if target_edge_count else 0
            )

            # Combined score weights co-presence and synchronized transitions
            # equally so co-travellers outrank devices that are merely always around.
            correlation = round(0.5 * cooccurrence_score + 0.5 * transition_score)

            results.append({
                "mac": row["mac"],
                "vendor": row["vendor"],
                "friendly_name": row["friendly_name"],
                "device_type": row["device_type"],
                "co_occurrences": row["co_occurrences"],
                "total_sightings": row["total_sightings"],
                "correlation_score": correlation,
                "cooccurrence_score": cooccurrence_score,
                "transition_score": transition_score,
                "synced_arrivals": synced_arrivals,
                "synced_departures": synced_departures,
            })

        results.sort(key=lambda r: (r["correlation_score"], r["co_occurrences"]), reverse=True)
        return results[:20]


def _median_ping_gap(timestamps: list[datetime]) -> Optional[float]:
    """Median seconds between consecutive sightings (a device's ping cadence).

    The median shrugs off the occasional long absence between presence
    sessions, so it reflects the typical advertising interval.
    """
    if len(timestamps) < 2:
        return None
    gaps = [
        (timestamps[i] - timestamps[i - 1]).total_seconds()
        for i in range(1, len(timestamps))
    ]
    gaps = [g for g in gaps if g > 0]
    return statistics.median(gaps) if gaps else None


async def get_rotation_candidates(
    mac: str,
    days: int = 7,
    rssi_tolerance: int = 6,
    overlap_window_seconds: int = 30,
    max_overlap_ratio: float = 0.1,
    max_handoff_seconds: int = 1800,
    min_sightings: int = 5,
) -> dict:
    """Find devices that are likely the *same physical device* as ``mac``.

    Modern devices rotate their Bluetooth MAC for privacy, so one phone shows
    up as many short-lived randomized identifiers. Two identifiers are flagged
    as likely the same device when they:

    * are both **randomized** (locally-administered) MACs,
    * **coexist in the same overall period** but are essentially never seen at
      the same instant — the old identity goes quiet as the new one appears
      (a handoff rather than two co-present devices),
    * sit at a **similar signal strength** (mean RSSI within ``rssi_tolerance``
      dB), and
    * **ping at a similar cadence**.

    This is a probabilistic heuristic, not proof — RSSI is noisy and devices at
    similar distances can coincide. Returns a dict with the target's own signal
    profile and a confidence-ranked list of candidates.
    """
    empty = {"target": None, "candidates": []}

    async with _connect() as db:
        db.row_factory = aiosqlite.Row

        # The advertised name is a strong same-device signal: some devices keep
        # a constant local name (AirPods, named accessories) while rotating MAC.
        async with db.execute(
            "SELECT friendly_name FROM devices WHERE mac = ?", (mac,)
        ) as cursor:
            name_row = await cursor.fetchone()
        target_name = ((name_row["friendly_name"] if name_row else "") or "").strip()

        async with db.execute(
            """
            SELECT timestamp, rssi FROM sightings
            WHERE mac = ? AND rssi IS NOT NULL AND timestamp > ?
            ORDER BY timestamp ASC
            """,
            (mac, _days_ago(days))
        ) as cursor:
            target_rows = await cursor.fetchall()

        if len(target_rows) < min_sightings:
            return empty

        t_ts = [datetime.fromisoformat(r["timestamp"]) for r in target_rows]
        t_rssi = [r["rssi"] for r in target_rows]
        t_mean = statistics.fmean(t_rssi)
        t_std = statistics.pstdev(t_rssi) if len(t_rssi) > 1 else 0.0
        t_gap = _median_ping_gap(t_ts)
        t_first, t_last = t_ts[0], t_ts[-1]

        # Candidate pool: randomized, non-ignored devices at a comparable mean
        # RSSI, with enough sightings to be meaningful. Filtered in SQL to keep
        # the per-candidate Python work bounded. A device that shares the
        # target's exact advertised name is admitted even when its RSSI falls
        # outside the tolerance — the name is reason enough to evaluate it, and
        # the handoff/non-overlap checks below still gate it on rotation shape.
        #
        # The randomized-MAC check is a GLOB + substr/lower expression that
        # SQLite can't index -- evaluating it against every JOINed sightings
        # row (hundreds of thousands within the window) rather than once per
        # device measured at ~11s on a Pi with a large sightings table. The
        # `candidates` CTE below applies it to the ~20k *devices* rows only
        # (cheap), then the sightings scan is restricted to that pre-filtered
        # MAC set and can use idx_sightings_mac_time properly.
        #
        # CROSS JOIN (not JOIN) is deliberate: it tells SQLite to keep the
        # written join order (iterate the small `candidates` set, then seek
        # into `sightings` per candidate mac+timestamp via
        # idx_sightings_mac_time) instead of letting the query planner
        # choose based on its own row-count estimates. Those estimates
        # went wrong for a wide RSSI tolerance match (a device with ~1400
        # candidates): the planner instead scanned the *entire* sightings
        # table and probed each row against the candidate set, measured at
        # 6-9s versus 0.003s for the forced order -- both correct results,
        # wildly different cost depending on how selective this particular
        # device's candidate pool happens to be.
        randomized = "d.randomized = 1"
        params = [mac, _days_ago(days), min_sightings, t_mean, rssi_tolerance]
        name_having = ""
        if target_name:
            name_having = " OR lower(c.friendly_name) = lower(?)"
            params.append(target_name)
        async with db.execute(
            f"""
            WITH candidates AS MATERIALIZED (
                SELECT mac, friendly_name FROM devices d
                WHERE d.mac != ? AND d.ignored = 0 AND {randomized}
            )
            SELECT s.mac AS mac, AVG(s.rssi) AS mean_rssi, COUNT(*) AS cnt
            FROM candidates c CROSS JOIN sightings s ON s.mac = c.mac
            WHERE s.rssi IS NOT NULL
              AND s.timestamp > ?
            GROUP BY s.mac
            HAVING cnt >= ? AND (ABS(AVG(s.rssi) - ?) <= ?{name_having})
            """,
            params
        ) as cursor:
            cand_rows = await cursor.fetchall()

        if not cand_rows:
            return {"target": _rotation_target_profile(t_mean, t_std, t_gap, len(t_ts)), "candidates": []}

        cand_macs = [r["mac"] for r in cand_rows]
        placeholders = ", ".join("?" for _ in cand_macs)
        async with db.execute(
            f"""
            SELECT mac, timestamp, rssi FROM sightings
            WHERE mac IN ({placeholders}) AND rssi IS NOT NULL
              AND timestamp > ?
            ORDER BY mac ASC, timestamp ASC
            """,
            (*cand_macs, _days_ago(days))
        ) as cursor:
            sighting_rows = await cursor.fetchall()

        async with db.execute(
            f"SELECT mac, vendor, friendly_name, device_type FROM devices WHERE mac IN ({placeholders})",
            cand_macs
        ) as cursor:
            meta = {r["mac"]: r for r in await cursor.fetchall()}

    by_mac: dict[str, list] = {}
    for r in sighting_rows:
        by_mac.setdefault(r["mac"], []).append(
            (datetime.fromisoformat(r["timestamp"]), r["rssi"])
        )

    results = []
    for cmac, pts in by_mac.items():
        if len(pts) < min_sightings:
            continue
        c_ts = [p[0] for p in pts]
        c_rssi = [p[1] for p in pts]
        c_first, c_last = c_ts[0], c_ts[-1]

        # Must belong to the same continuous presence: either the active windows
        # overlap (interleaved rotation) or they sit back-to-back within a
        # handoff gap (old identity goes quiet, new one appears shortly after).
        if c_last < t_first:
            handoff_gap = (t_first - c_last).total_seconds()
        elif t_last < c_first:
            handoff_gap = (c_first - t_last).total_seconds()
        else:
            handoff_gap = 0.0
        if handoff_gap > max_handoff_seconds:
            continue

        # ...but must NOT ping simultaneously: the same physical device only
        # broadcasts one random MAC at a time.
        simultaneous = _count_aligned_events(c_ts, t_ts, overlap_window_seconds)
        overlap_ratio = simultaneous / min(len(c_ts), len(t_ts))
        if overlap_ratio > max_overlap_ratio:
            continue

        c_mean = statistics.fmean(c_rssi)
        c_std = statistics.pstdev(c_rssi) if len(c_rssi) > 1 else 0.0
        c_gap = _median_ping_gap(c_ts)

        rssi_delta = abs(c_mean - t_mean)
        rssi_sim = 1 - min(1.0, rssi_delta / rssi_tolerance)
        cadence_sim = (min(t_gap, c_gap) / max(t_gap, c_gap)) if (t_gap and c_gap) else 0.0
        separation = 1 - overlap_ratio
        base = 0.4 * rssi_sim + 0.3 * separation + 0.3 * cadence_sim

        m = meta[cmac]
        cand_name = ((m["friendly_name"] or "")).strip()
        name_match = bool(target_name) and cand_name.lower() == target_name.lower()
        # A shared advertised name floors confidence at 60 and scales the signal
        # heuristics into the top band; without it, the heuristics stand alone.
        confidence = round(100 * (0.6 + 0.4 * base)) if name_match else round(100 * base)

        results.append({
            "mac": cmac,
            "vendor": m["vendor"],
            "friendly_name": m["friendly_name"],
            "device_type": m["device_type"],
            "name_match": name_match,
            "confidence": confidence,
            "mean_rssi": round(c_mean, 1),
            "rssi_delta": round(rssi_delta, 1),
            "rssi_stddev": round(c_std, 1),
            "ping_interval_seconds": round(c_gap) if c_gap else None,
            "overlap_ratio": round(overlap_ratio, 3),
            "handoff_seconds": round(handoff_gap),
            "sightings": len(c_ts),
            "first_seen": c_first.isoformat(),
            "last_seen": c_last.isoformat(),
        })

    results.sort(key=lambda x: x["confidence"], reverse=True)
    return {
        "target": _rotation_target_profile(t_mean, t_std, t_gap, len(t_ts)),
        "candidates": results[:10],
    }


def _rotation_target_profile(mean: float, std: float, gap: Optional[float], count: int) -> dict:
    """Signal profile for the device being inspected (shown for context)."""
    return {
        "mean_rssi": round(mean, 1),
        "rssi_stddev": round(std, 1),
        "ping_interval_seconds": round(gap) if gap else None,
        "sightings": count,
    }


# ============================================================================
# Name-based Grouping
# ============================================================================

async def get_name_groups(
    min_devices: int = 2,
    include_ignored: bool = False,
) -> list[dict]:
    """Group devices that advertise the same name across different MAC addresses.

    Apple-style MAC randomization makes a single physical device surface as many
    rows that share an identical advertised name. This collapses devices by their
    exact (case-insensitive) ``friendly_name`` and returns only the names carried
    by more than one MAC, so duplicates from rotation are visible at a glance.

    Randomized MACs are intentionally included here — they are the whole point of
    the view. Each group reports how many of its members are randomized so a
    genuine rotating device (mostly randomized) reads differently from several
    distinct devices that merely happen to share a generic name.
    """
    conditions = ["friendly_name IS NOT NULL", "TRIM(friendly_name) != ''"]
    if not include_ignored:
        conditions.append("ignored = 0")
    where_clause = " AND ".join(conditions)
    randomized_count_sql = "randomized = 1"
    safe_min = max(2, min_devices)

    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            f"""
            SELECT
                MIN(friendly_name) AS name,
                COUNT(*) AS device_count,
                SUM(CASE WHEN {randomized_count_sql} THEN 1 ELSE 0 END) AS randomized_count,
                SUM(COALESCE(total_sightings, 0)) AS total_sightings,
                MIN(first_seen) AS first_seen,
                MAX(last_seen) AS last_seen,
                GROUP_CONCAT(mac, '||') AS macs,
                GROUP_CONCAT(COALESCE(vendor, ''), '||') AS vendors,
                GROUP_CONCAT(COALESCE(device_type, ''), '||') AS device_types
            FROM devices
            WHERE {where_clause}
            GROUP BY lower(friendly_name)
            HAVING device_count >= ?
            ORDER BY device_count DESC, last_seen DESC
            """,
            (safe_min,),
        ) as cursor:
            rows = await cursor.fetchall()

    results = []
    for row in rows:
        macs = [m for m in (row["macs"] or "").split("||") if m]
        vendors = [v for v in (row["vendors"] or "").split("||") if v]
        types = [t for t in (row["device_types"] or "").split("||") if t]
        results.append({
            "name": row["name"],
            "device_count": int(row["device_count"] or 0),
            "randomized_count": int(row["randomized_count"] or 0),
            "total_sightings": int(row["total_sightings"] or 0),
            "first_seen": (row["first_seen"] + "Z") if row["first_seen"] else None,
            "last_seen": (row["last_seen"] + "Z") if row["last_seen"] else None,
            "macs": macs,
            "vendor": vendors[0] if vendors else None,
            "device_type": types[0] if types else None,
        })
    return results


# ============================================================================
# Proximity Zone Helpers
# ============================================================================

def rssi_to_proximity_zone(rssi: int) -> str:
    """Convert RSSI value to a proximity zone label.

    RSSI ranges are approximate and vary by device/environment:
    - Immediate: Very close (< 1m)
    - Near: Close proximity (1-3m)
    - Far: Same room/area (3-10m)
    - Remote: Detectable but far (> 10m)
    """
    if rssi is None:
        return "unknown"
    if rssi >= -50:
        return "immediate"
    elif rssi >= -65:
        return "near"
    elif rssi >= -80:
        return "far"
    else:
        return "remote"


async def get_proximity_stats(mac: str, days: int = 7) -> dict:
    """Get proximity zone statistics for a device.

    Returns distribution of sightings across proximity zones.
    """
    async with _connect() as db:
        async with db.execute(
            """
            SELECT rssi FROM sightings
            WHERE mac = ? AND rssi IS NOT NULL AND timestamp > ?
            """,
            (mac, _days_ago(days))
        ) as cursor:
            rows = await cursor.fetchall()

    zones = {"immediate": 0, "near": 0, "far": 0, "remote": 0}
    for row in rows:
        zone = rssi_to_proximity_zone(row[0])
        if zone in zones:
            zones[zone] += 1

    total = sum(zones.values())
    if total > 0:
        zones_pct = {k: round(v / total * 100, 1) for k, v in zones.items()}
    else:
        zones_pct = {k: 0 for k in zones}

    # Determine dominant zone
    dominant = max(zones.items(), key=lambda x: x[1])[0] if total > 0 else "unknown"

    return {
        "zones": zones,
        "zones_percent": zones_pct,
        "total_readings": total,
        "dominant_zone": dominant
    }


async def get_crowd_rows(start: datetime, end: datetime) -> list[tuple[str, float, int, str]]:
    """(mac, unix time, rssi, type) for every sighting in [start, end), for
    crowd.estimate(). Uses the stored automatic type, as the lists do."""
    async with _connect() as db:
        async with db.execute(
            "SELECT s.mac, s.timestamp, s.rssi, COALESCE(d.device_type, d.auto_type, 'unknown')"
            " FROM sightings s JOIN devices d ON d.mac = s.mac"
            " WHERE s.timestamp >= ? AND s.timestamp < ?",
            (start.isoformat(), end.isoformat()),
        ) as cursor:
            rows = await cursor.fetchall()
    out = []
    for mac, ts, rssi, dtype in rows:
        try:
            out.append((mac, datetime.fromisoformat(ts).timestamp(), rssi, dtype))
        except (TypeError, ValueError):
            continue
    return out


async def get_oldest_sighting_time() -> Optional[datetime]:
    async with _connect() as db:
        async with db.execute("SELECT MIN(timestamp) FROM sightings") as cursor:
            row = await cursor.fetchone()
    try:
        return datetime.fromisoformat(row[0]) if row and row[0] else None
    except ValueError:
        return None


async def get_crowd_buckets(minutes: int, since: datetime) -> list[dict]:
    async with _connect() as db:
        async with db.execute(
            "SELECT bucket, people, devices, addresses FROM crowd_buckets"
            " WHERE minutes = ? AND bucket >= ? ORDER BY bucket",
            (minutes, since.isoformat(timespec="minutes")),
        ) as cursor:
            rows = await cursor.fetchall()
    return [{"bucket": b, "people": p, "devices": d, "addresses": a} for b, p, d, a in rows]


async def get_last_crowd_bucket(minutes: int) -> Optional[str]:
    async with _connect() as db:
        async with db.execute("SELECT MAX(bucket) FROM crowd_buckets WHERE minutes = ?", (minutes,)) as cursor:
            row = await cursor.fetchone()
    return row[0] if row else None


async def save_crowd_bucket(minutes: int, bucket: datetime, counts: dict) -> None:
    async with _connect() as db:
        await db.execute(
            "INSERT OR REPLACE INTO crowd_buckets (minutes, bucket, people, devices, addresses) VALUES (?, ?, ?, ?, ?)",
            (minutes, bucket.isoformat(timespec="minutes"), counts["people"], counts["devices"], counts["addresses"]),
        )
        await db.commit()


async def get_recent_named_devices(days: int = 7, limit: int = 20000) -> list[dict]:
    """Devices with a name seen in the last `days` days, newest first (for
    the dashboard's Names to watch for panel)."""
    cutoff = (datetime.now() - timedelta(days=days)).isoformat()
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT mac, friendly_name, bt_type, last_seen FROM devices "
            "WHERE friendly_name IS NOT NULL AND friendly_name != '' AND ignored = 0 AND last_seen >= ? "
            "ORDER BY last_seen DESC LIMIT ?",
            (cutoff, limit),
        ) as cursor:
            return [dict(r) for r in await cursor.fetchall()]


async def get_lorawan_operators(limit: int = 30) -> list[dict]:
    """LoRaWAN operators heard by a LoRa sniffer (lorawan.py), newest first."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT mac, friendly_name, vendor, first_seen, last_seen, rf_state FROM devices "
            "WHERE bt_type = 'lora' ORDER BY last_seen DESC LIMIT ?",
            (limit,),
        ) as cursor:
            rows = [dict(r) for r in await cursor.fetchall()]
    for r in rows:
        try:
            r["rf_state"] = json.loads(r["rf_state"]) if r["rf_state"] else {}
        except ValueError:
            r["rf_state"] = {}
    return rows


async def get_hourly_profile(days: int = 14) -> list[float]:
    """Average number of devices heard in each hour of the day (0-23) over
    the last `days` days, from hourly_seen."""
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%dT%H")
    out = [0.0] * 24
    async with _connect() as db:
        async with db.execute(
            "SELECT substr(hour, 12, 2), COUNT(*) FROM hourly_seen WHERE hour >= ? GROUP BY 1", (cutoff,)
        ) as cursor:
            for h, n in await cursor.fetchall():
                try:
                    out[int(h)] = n / days
                except (TypeError, ValueError, IndexError):
                    pass
    return out


async def delete_excluded_devices() -> int:
    """Remove everything stored about addresses on the never-store list: the
    device, its sightings, hours seen (day ring, statistics), alerts, which
    ears heard it, and its raw rtl_433 decodes. Returns devices removed."""
    if not (EXCLUDE.full or EXCLUDE.prefixes):
        return 0
    async with _connect() as db:
        macs: set = set()
        for table in ("devices", "ear_heard", "hourly_seen", "type_alerts"):
            async with db.execute(f"SELECT DISTINCT mac FROM {table}") as cursor:
                macs.update(r[0] for r in await cursor.fetchall() if EXCLUDE.matches(r[0]))
        async with db.execute("SELECT DISTINCT device_key FROM rf_log WHERE device_key IS NOT NULL "
                              "UNION SELECT DISTINCT device_key FROM rf_readings") as cursor:
            rf_keys = [r[0] for r in await cursor.fetchall() if EXCLUDE.matches(r[0])]
        macs_l = sorted(macs)
        deleted = 0
        for start in range(0, len(macs_l), 400):
            subset = macs_l[start:start + 400]
            ph = ", ".join("?" for _ in subset)
            for table in ("sightings", "hourly_seen", "type_alerts", "ear_heard"):
                await db.execute(f"DELETE FROM {table} WHERE mac IN ({ph})", subset)
            cursor = await db.execute(f"DELETE FROM devices WHERE mac IN ({ph})", subset)
            deleted += cursor.rowcount
        for start in range(0, len(rf_keys), 400):
            subset = rf_keys[start:start + 400]
            await db.execute(f"DELETE FROM rf_log WHERE device_key IN ({', '.join('?' for _ in subset)})", subset)
            await db.execute(f"DELETE FROM rf_readings WHERE device_key IN ({', '.join('?' for _ in subset)})", subset)
        await db.commit()
    return deleted


async def get_ears_report(since: str, hide_apple: bool = False) -> dict:
    """For the /ears page: every (device, ear, listener) heard since `since`,
    with what BlueWatch's own radio heard of the same device in that time
    (ears store sightings without RSSI, so rssi IS NOT NULL means our radio),
    and how many devices only our radio heard."""
    async with _connect() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT h.mac, h.ear_id, h.listener, h.last_heard, h.last_rssi, h.best_rssi, h.hits,"
            " d.friendly_name, d.vendor, d.device_type, d.first_seen,"
            " l.best AS local_best, l.last AS local_last, l.n AS local_hits"
            " FROM ear_heard h LEFT JOIN devices d ON d.mac = h.mac"
            " LEFT JOIN (SELECT mac, MAX(rssi) AS best, MAX(timestamp) AS last, COUNT(*) AS n FROM sightings"
            "   WHERE timestamp >= ? AND rssi IS NOT NULL"
            "   AND mac IN (SELECT mac FROM ear_heard WHERE last_heard >= ?) GROUP BY mac) l ON l.mac = h.mac"
            " WHERE h.last_heard >= ?",
            (since, since, since),
        ) as cursor:
            rows = [dict(row) for row in await cursor.fetchall()]
        local_sql = "SELECT COUNT(DISTINCT s.mac) FROM sightings s"
        if hide_apple:
            local_sql += " LEFT JOIN devices d ON d.mac = s.mac"
        local_sql += " WHERE s.timestamp >= ? AND s.rssi IS NOT NULL"
        if hide_apple:
            local_sql += " AND COALESCE(d.vendor, '') NOT LIKE 'Apple%'"
        async with db.execute(local_sql, (since,)) as cursor:
            local_total = (await cursor.fetchone())[0] or 0
    return {"rows": rows, "local_total": local_total}
