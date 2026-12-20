"""Web server for the BlueWatch dashboard."""

import asyncio
import csv
import hashlib
import hmac
import io
import json
import logging
import math
import re
import secrets
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from aiohttp import web

from .. import archive, crowd, db, ears, livesignal, meshlog, rfactivity, rfband, rfstations, rpa, timefmt, __version__
from ..classifier import classify_device, classify_device_detail, get_type_icon, get_type_label, get_all_types, is_randomized_mac, is_macos_uuid, is_mdns_key, get_uuid_names, surveillance_evidence
from ..config import NTFY_SERVER
from ..patterns import generate_hourly_heatmap, generate_daily_heatmap
from .radar_template import RADAR_TEMPLATE
from .rf_template import RF_TEMPLATE
from .crowd_template import CROWD_TEMPLATE
from .mesh_template import MESH_TEMPLATE
from .mesh2_template import MESH2_TEMPLATE
from .ears_template import EARS_TEMPLATE
from .templates import ABOUT_TEMPLATE, HTML_TEMPLATE, LIVE_TEMPLATE, LOGIN_TEMPLATE, SETTINGS_TEMPLATE
from . import ui2, whatsnew

# 2.0 look: every page gets the shared top bar, a glitching title and /ui2.css
# (see ui2.py). Done once at import; the page templates stay as they were.
def category_and_descendants(group_id: int, groups) -> list[int]:
    """The category's id and the ids of all categories below it."""
    ids, frontier = [group_id], [group_id]
    while frontier:
        children = [g.id for g in groups if g.parent_id in frontier and g.id not in ids]
        ids += children
        frontier = children
    return ids


def _raw_adv(device) -> list[dict]:
    """Manufacturer and service data of a device as hex, with the company
    or service name when known."""
    from ..company_identifiers import lookup_company_name
    out = []
    for cid, data in sorted((device.manufacturer_data or {}).items()):
        try:
            out.append({"kind": "manufacturer", "key": f"0x{int(cid):04X}", "name": lookup_company_name(int(cid)),
                        "hex": bytes(data).hex()[:512]})
        except (TypeError, ValueError):
            continue
    for uuid, data in sorted((device.service_data or {}).items()):
        try:
            out.append({"kind": "service", "key": str(uuid)[:40], "name": None, "hex": bytes(data).hex()[:512]})
        except (TypeError, ValueError):
            continue
    return out


def _note(page: str) -> str:
    """A page's own intro line (<p class="note">), shown beside its title."""
    m = re.search(r'<p class="note">(.*?)</p>', page, re.S)
    return m.group(1) if m else ""



LIVE_PAGE = ui2.apply(LIVE_TEMPLATE, "dashboard")  # no glitch title on the dashboard, only on the other pages
ALL_PAGE = ui2.apply(HTML_TEMPLATE, "", "ALL DEVICES", "デバイス",
                     "Every device BlueWatch has heard. Search by address, vendor or name, or by a time range.")
SETTINGS_PAGE = whatsnew.apply(ui2.apply(SETTINGS_TEMPLATE, "config"))
ABOUT_PAGE = whatsnew.apply(ui2.apply(ABOUT_TEMPLATE, "config", "ABOUT", "アバウト"))
# Radar: title left, intro in the middle, counts and controls in a box on the right.
_RADAR_HEAD = re.search(r'\n    <div class="radar-head">.*?\n    </div>\n', RADAR_TEMPLATE, re.S).group(0)
RADAR_PAGE = ui2.apply(RADAR_TEMPLATE.replace(_RADAR_HEAD, "\n"), "radar", "RADAR", "レーダー",
                       "Everything on the air around you, placed by signal strength. Closer to the middle is louder.",
                       tools='<div class="ui2-toolbox">' + _RADAR_HEAD.strip() + '</div>')
# Crowd: title left, intro in the middle, bucket slider and 24 h / 7 days in a box on the right.
_CROWD_CTRL = re.search(r'\n        <div class="controls">.*?\n        </div>\n', CROWD_TEMPLATE, re.S).group(0)
CROWD_PAGE = ui2.apply(CROWD_TEMPLATE.replace(_CROWD_CTRL, "\n"), "crowd", "CROWD", "クラウド", _note(CROWD_TEMPLATE),
                       tools='<div class="ui2-toolbox">' + _CROWD_CTRL.strip() + '</div>')
# Mesh: title left, intro in the middle.
MESH_PAGE = ui2.apply(MESH_TEMPLATE, "mesh", "MESH", "メッシュ", _note(MESH_TEMPLATE))   # no search box (2026-11-25)
# Mesh 2: empty trial page for the next mesh features (not in the menu).
MESH2_PAGE = ui2.apply(MESH2_TEMPLATE, "mesh", "MESH 2", "メッシュ2", _note(MESH2_TEMPLATE))
# Ears: what the extra ears hear (in the menu once an ear is set up).
EARS_PAGE = ui2.apply(EARS_TEMPLATE, "ears", "EARS", "イヤー", _note(EARS_TEMPLATE))
# RF log: title left, intro in the middle, count / Pause / Refresh in a box on the right.
_RF_CTRL = re.search(r'\n        <div class="controls">.*?\n        </div>\n', RF_TEMPLATE, re.S).group(0)
RF_PAGE = ui2.apply(RF_TEMPLATE.replace(_RF_CTRL, "\n"), "rf", "RF LOG", "アールエフ", _note(RF_TEMPLATE),
                    tools='<div class="ui2-toolbox">' + _RF_CTRL.strip() + '</div>')

logger = logging.getLogger(__name__)

# Static assets (logo) ship inside the package (bluewatch/assets), so they
# are present for editable, regular pip, and Docker installs alike.
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

# Routes reachable without a valid session when auth is enabled. Everything
# else is gated by _auth_middleware. /api/auth/setup is allowed through so the
# initial-setup flow works; the handler itself enforces that credentials can
# only be *changed* by an already-authenticated user.
PUBLIC_PATHS = frozenset({
    "/login",
    "/api/auth/login",
    "/api/auth/logout",
    "/api/auth/status",
    "/api/auth/setup",
})

# Remote-ear endpoints (ears.py). Reachable without a dashboard session, but
# every request must carry a valid ear token -- see _ear_from_request.
EARS_PUBLIC_PREFIX = "/api/ears/v1/"

# Import for type hints (will be None at runtime if not used)
try:
    from ..notifications import NotificationManager
except ImportError:
    NotificationManager = None

def json_response(data, **kwargs) -> web.Response:
    """web.json_response with every naive timestamp sent as UTC with Z, so a
    browser in another timezone works out the same age (#10). The
    /api/display* endpoints send preformatted text and keep using
    web.json_response."""
    return web.json_response(timefmt.stamp(data), **kwargs)


def hash_password(password: str) -> str:
    """Hash a password using SHA-256 with salt."""
    salt = secrets.token_hex(16)
    hash_obj = hashlib.sha256((salt + password).encode())
    return f"{salt}:{hash_obj.hexdigest()}"


def _group_path(group, lookup: dict) -> Optional[str]:
    """ "Naboer › IoT" for a category under another one. A child named after
    its parent ("IoT Naboer", "Home - Cellphones") drops the repeated word."""
    if group is None:
        return None
    parts, g, seen = [], group, set()
    while g is not None and g.id not in seen and len(parts) < 4:
        seen.add(g.id)
        parts.append(g.name)
        g = lookup.get(g.parent_id) if g.parent_id else None
    parts.reverse()
    out = [parts[0]]
    for parent, name in zip(parts, parts[1:]):
        short = name
        for sep in (" - ", " – ", " / ", ": ", " "):
            if short.lower().startswith((parent + sep).lower()):
                short = short[len(parent) + len(sep):]
                break
            if short.lower().endswith((sep + parent).lower()):
                short = short[: -len(sep + parent)]
                break
        out.append(short.strip() or name)
    return " › ".join(out)


def _device_to_json(d, group=None, group_path=None) -> dict:
    """Same JSON shape api_devices() has always returned per device --
    factored out so the live-sighting SSE push (broadcast the instant a
    device is upserted, see WebServer.broadcast_sighting) and the
    polled /api/devices response can never drift apart."""
    if d.device_type:
        device_type, confidence = d.device_type, "manual"
    else:
        device_type, confidence, _ = classify_device_detail(
            d.vendor,
            d.friendly_name,
            d.service_uuids,
            d.device_class,
            d.manufacturer_data,
            appearance=d.appearance,
            service_data=d.service_data,
            mac=d.mac,
        )
    if getattr(d, "manual_confidence", None):
        confidence = d.manual_confidence
    return {
        "mac": d.mac,
        "vendor": d.vendor,
        "friendly_name": d.friendly_name,
        "device_type": device_type,
        "confidence": confidence,
        "type_icon": get_type_icon(device_type),
        "type_label": get_type_label(device_type),
        "ignored": d.ignored,
        "watched": d.watched,
        "randomized_mac": is_randomized_mac(d.mac),
        "first_seen": (d.first_seen.isoformat()) if d.first_seen else None,
        "last_seen": (d.last_seen.isoformat()) if d.last_seen else None,
        "total_sightings": d.total_sightings,
        "last_rssi": d.last_rssi,
        "service_uuids": d.service_uuids,
        "uuid_names": get_uuid_names(d.service_uuids),
        "group_id": d.group_id,
        "group_name": group.name if group else None,
        "group_path": group_path or (group.name if group else None),
        "group_color": group.color if group else None,
        "notify_arrive": d.notify_arrive,
        "notify_arrive_expires_at": (d.notify_arrive_expires_at.isoformat()) if d.notify_arrive_expires_at else None,
        "notify_depart": d.notify_depart,
        "notify_depart_expires_at": (d.notify_depart_expires_at.isoformat()) if d.notify_depart_expires_at else None,
        "identity_id": d.identity_id,
        "identity_link_method": d.identity_link_method,
        "identity_mac_count": d.identity_mac_count,
        "identity_total_sightings": d.identity_total_sightings,
        "identity_first_seen": (d.identity_first_seen.isoformat()) if d.identity_first_seen else None,
        "name_conflict_at": (d.name_conflict_at.isoformat()) if d.name_conflict_at else None,
        "name_conflict_name": d.name_conflict_name,
        "live_chip": _live_chip(d),
    }


def _live_chip(d) -> Optional[dict]:
    """Short live state for the list row (door open, tag separated, Matter
    setup...), from the newest decoded advertisement if under 30 min old."""
    if not d.adv_state or not d.adv_state_at:
        return None
    if (datetime.now() - d.adv_state_at).total_seconds() > 1800:
        return None
    for block in d.adv_state:
        if isinstance(block, dict) and block.get("chip"):
            return {"text": block["chip"], "alert": bool(block.get("alert"))}
    return None


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored hash."""
    if not stored_hash or ":" not in stored_hash:
        return False
    salt, hash_value = stored_hash.split(":", 1)
    hash_obj = hashlib.sha256((salt + password).encode())
    return hmac.compare_digest(hash_obj.hexdigest(), hash_value)


def usernames_match(entered: str, stored: Optional[str]) -> bool:
    """Compare a typed username with the stored one ignoring case and
    surrounding spaces: phone keyboards capitalize the first letter of a
    text field ("Steve" for "steve"), which made a correct login fail with
    "Invalid credentials"."""
    if not stored:
        return False
    return hmac.compare_digest(
        (entered or "").strip().casefold().encode(),
        stored.strip().casefold().encode(),
    )


class WebServer:
    """Web server for BlueWatch dashboard."""

    def __init__(self, host: str = "0.0.0.0", port: int = 8080, notifications=None, adapter=None, scanner=None):
        self.host = host
        self.port = port
        self.app = web.Application(middlewares=[self._auth_middleware])
        self._notifications = notifications
        self._adapter = adapter
        self._scanner = scanner
        self._sessions: dict[str, datetime] = {}  # session_token -> expiry
        self._session_duration = timedelta(hours=24)
        self._batch_scan_task: asyncio.Task | None = None
        self._batch_scan_state: dict = {"running": False}
        self._batch_scan_cancel = False
        self._sse_clients: set[web.StreamResponse] = set()
        self._ear_cache: dict[str, tuple[float, Optional[dict]]] = {}  # token hash -> (expires, ear)
        self._ears_busy: set[int] = set()
        self._setup_routes()

    def _setup_routes(self):
        self.app.router.add_get("/", self.live_page)
        self.app.router.add_get("/login", self.login_page)
        self.app.router.add_get("/settings", self.settings_page)
        self.app.router.add_get("/about", self.about_page)
        self.app.router.add_get("/all", self.index)
        self.app.router.add_get("/devices", self.index)  # 2.0 name for the All devices page
        self.app.router.add_get("/radar", self.radar_page)
        self.app.router.add_get("/rf", self.rf_page)
        self.app.router.add_get("/api/rf-log", self.api_rf_log)
        self.app.router.add_get("/api/rf-band", self.api_rf_band)
        self.app.router.add_get("/api/rf-stations", self.api_rf_stations)
        self.app.router.add_get("/api/rf-day", self.api_rf_day)
        self.app.router.add_get("/api/rf-station", self.api_rf_station)
        self.app.router.add_get("/api/radar", self.api_radar)
        self.app.router.add_get("/api/display", self.api_display)
        self.app.router.add_get("/api/display/device", self.api_display_device)
        self.app.router.add_get("/api/display/radar", self.api_display_radar)
        # A missing assets dir must never stop the web UI from starting.
        if ASSETS_DIR.is_dir():
            self.app.router.add_static("/assets/", path=str(ASSETS_DIR), name="assets")
        else:
            logger.warning("Assets directory not found (%s); logo will not be served", ASSETS_DIR)
        self.app.router.add_get("/api/devices", self.api_devices)
        self.app.router.add_get("/api/live-events", self.api_live_events)
        self.app.router.add_get("/api/devices/export", self.api_export_devices)
        self.app.router.add_post("/api/devices/export", self.api_export_devices)
        self.app.router.add_get("/api/device/{mac}", self.api_device)
        self.app.router.add_post("/api/device/{mac}/watch", self.api_toggle_watch)
        self.app.router.add_post("/api/device/{mac}/group", self.api_set_device_group)
        self.app.router.add_post("/api/device/{mac}/notify", self.api_set_device_notify)
        self.app.router.add_post("/api/devices/merge", self.api_merge_devices)
        self.app.router.add_post("/api/device/{mac}/unmerge", self.api_unmerge_device)
        self.app.router.add_get("/api/identity/{identity_id}/macs", self.api_identity_macs)
        self.app.router.add_post("/api/device/{mac}/name", self.api_set_device_name)
        self.app.router.add_post("/api/device/{mac}/scan", self.api_scan_device)
        self.app.router.add_post("/api/scan-unit/batch", self.api_scan_batch_start)
        self.app.router.add_get("/api/scan-unit/batch", self.api_scan_batch_status)
        self.app.router.add_delete("/api/scan-unit/batch", self.api_scan_batch_cancel)
        self.app.router.add_get("/api/device/{mac}/rssi", self.api_device_rssi)
        self.app.router.add_get("/api/device/{mac}/live-signal", self.api_device_live_signal)
        self.app.router.add_get("/api/device/{mac}/live", self.api_device_live)
        self.app.router.add_get("/api/devices/priority", self.api_priority_devices)
        self.app.router.add_get("/api/drone-alerts", self.api_drone_alerts)
        self.app.router.add_get("/api/watch-names", self.api_get_watch_names)
        self.app.router.add_post("/api/watch-names", self.api_set_watch_names)
        self.app.router.add_get("/api/lora-feed", self.api_lora_feed)
        self.app.router.add_get("/api/sdr", self.api_sdr)
        self.app.router.add_get("/api/exclude", self.api_get_exclude)
        self.app.router.add_get("/api/site/v1/summary", self.api_site_summary)
        self.app.router.add_get("/api/sites", self.api_get_sites)
        self.app.router.add_post("/api/sites", self.api_set_sites)
        self.app.router.add_get("/api/perimeter", self.api_get_perimeter)
        self.app.router.add_post("/api/perimeter", self.api_set_perimeter)
        self.app.router.add_get("/api/tls", self.api_get_tls)
        self.app.router.add_post("/api/tls", self.api_set_tls)
        self.app.router.add_get("/api/tls/certificate.crt", self.api_tls_cert)
        self.app.router.add_post("/api/exclude", self.api_set_exclude)
        self.app.router.add_post("/api/sdr/roles", self.api_sdr_roles)
        self.app.router.add_post("/api/sdr/serial", self.api_sdr_serial)
        self.app.router.add_post("/api/priority/alerts/dismiss-all", self.api_dismiss_all_alerts)
        self.app.router.add_post("/api/priority/alerts/{alert_id}/dismiss", self.api_dismiss_alert)
        self.app.router.add_get("/api/device/{mac}/dwell", self.api_device_dwell)
        self.app.router.add_get("/api/device/{mac}/correlation", self.api_device_correlation)
        self.app.router.add_get("/api/device/{mac}/rotation", self.api_device_rotation)
        self.app.router.add_get("/api/device/{mac}/proximity", self.api_device_proximity)
        self.app.router.add_post("/api/device/{mac}/notes", self.api_set_device_notes)
        self.app.router.add_post("/api/device/{mac}/vendor", self.api_set_device_vendor)
        self.app.router.add_post("/api/device/{mac}/type", self.api_set_device_type)
        self.app.router.add_post("/api/device/{mac}/confidence", self.api_set_device_confidence)
        self.app.router.add_get("/api/device-types", self.api_device_types)
        self.app.router.add_get("/api/name-groups", self.api_name_groups)
        self.app.router.add_get("/api/search", self.api_search)
        self.app.router.add_get("/api/stats", self.api_stats)
        self.app.router.add_get("/api/live-stats", self.api_live_stats)
        self.app.router.add_get("/api/stats/overview", self.api_stats_overview)
        self.app.router.add_get("/api/categories/stats", self.api_category_stats)
        self.app.router.add_get("/api/export/auto", self.api_auto_export_get)
        self.app.router.add_post("/api/export/auto", self.api_auto_export_save)
        self.app.router.add_post("/api/export/auto/run", self.api_auto_export_run)
        self.app.router.add_get("/api/export/files/{name}", self.api_auto_export_file)
        # Settings
        self.app.router.add_get("/api/settings", self.api_get_settings)
        self.app.router.add_post("/api/settings", self.api_update_settings)
        # Groups
        self.app.router.add_get("/api/groups", self.api_get_groups)
        self.app.router.add_post("/api/groups", self.api_create_group)
        self.app.router.add_put("/api/groups/{group_id}", self.api_update_group)
        self.app.router.add_post("/api/groups/{group_id}/reparent", self.api_reparent_group)
        self.app.router.add_delete("/api/groups/{group_id}", self.api_delete_group)
        self.app.router.add_get("/api/custom-types", self.api_get_custom_types)
        self.app.router.add_post("/api/custom-types", self.api_create_custom_type)
        self.app.router.add_put("/api/custom-types/{key}", self.api_update_custom_type)
        self.app.router.add_delete("/api/custom-types/{key}", self.api_delete_custom_type)

        self.app.router.add_get("/api/irk-keys", self.api_get_irk_keys)
        self.app.router.add_post("/api/irk-keys", self.api_add_irk_key)
        self.app.router.add_delete("/api/irk-keys/{irk_id}", self.api_delete_irk_key)

        self.app.router.add_get("/api/wigle-settings", self.api_get_wigle_settings)
        self.app.router.add_post("/api/wigle-settings", self.api_set_wigle_settings)
        self.app.router.add_delete("/api/wigle-settings", self.api_delete_wigle_settings)

        self.app.router.add_get("/api/fastpair-settings", self.api_get_fastpair_settings)
        self.app.router.add_post("/api/fastpair-settings", self.api_set_fastpair_settings)
        self.app.router.add_get("/api/wifi", self.api_wifi_status)
        self.app.router.add_get("/crowd", self.crowd_page)
        self.app.router.add_get("/api/dayring", self.api_dayring)
        self.app.router.add_get("/api/device/{mac}/day", self.api_device_day)
        self.app.router.add_get("/ui2.css", self.ui2_css)
        self.app.router.add_get("/ui2.js", self.ui2_js)
        self.app.router.add_get("/api/crowd", self.api_crowd)
        self.app.router.add_get("/mesh", self.mesh_page)
        self.app.router.add_get("/mesh2", self.mesh2_page)
        self.app.router.add_get("/api/mesh2/echoes", self.api_mesh2_echoes)
        self.app.router.add_get("/api/mesh2/health", self.api_mesh2_health)
        self.app.router.add_get("/api/mesh2/lights", self.api_mesh2_lights)
        self.app.router.add_post("/api/mesh2/ask", self.api_mesh2_ask)
        self.app.router.add_get("/api/mesh2/replay", self.api_mesh2_replay)
        self.app.router.add_get("/api/mesh2/movers", self.api_mesh2_movers)
        self.app.router.add_post("/api/mesh2/discover", self.api_mesh2_discover)
        self.app.router.add_get("/api/mesh2/routing", self.api_mesh2_routing)
        self.app.router.add_get("/api/mesh2/repcheck", self.api_mesh2_repcheck)
        self.app.router.add_post("/api/mesh2/repcheck", self.api_mesh2_repcheck_start)
        self.app.router.add_get("/ears", self.ears_page)
        self.app.router.add_get("/api/ears-report", self.api_ears_report)
        self.app.router.add_get("/mesh2/feed.xml", self.mesh2_feed)
        self.app.router.add_get("/api/mesh2", self.api_mesh2)
        self.app.router.add_get("/api/mesh2/node", self.api_mesh2_node)
        self.app.router.add_post("/api/mesh2/favorite", self.api_mesh2_favorite)
        self.app.router.add_get("/api/mesh2/alerts", self.api_mesh2_alerts)
        self.app.router.add_post("/api/mesh2/alerts", self.api_mesh2_alerts)
        self.app.router.add_get("/api/mesh/messages", self.api_mesh_messages)
        self.app.router.add_get("/api/mesh/day", self.api_mesh_day)
        self.app.router.add_get("/api/mesh/radar", self.api_mesh_radar)
        self.app.router.add_post("/api/mesh/radar-position", self.api_mesh_radar_position)
        self.app.router.add_get("/api/mesh/nodes", self.api_mesh_nodes)
        self.app.router.add_get("/api/mesh/settings", self.api_get_mesh_settings)
        self.app.router.add_post("/api/mesh/settings", self.api_set_mesh_settings)
        self.app.router.add_get("/api/mesh/config", self.api_get_mesh_config)
        self.app.router.add_post("/api/mesh/config", self.api_set_mesh_config)
        self.app.router.add_post("/api/mesh/send", self.api_mesh_send)
        self.app.router.add_post("/api/mesh/advert", self.api_mesh_advert)
        self.app.router.add_get("/api/esp32-scanner-settings", self.api_get_esp32_scanner_settings)
        self.app.router.add_post("/api/esp32-scanner-settings", self.api_set_esp32_scanner_settings)
        self.app.router.add_get("/api/ears/v1/hello", self.api_ear_hello)
        self.app.router.add_post("/api/ears/v1/heard", self.api_ear_heard)
        self.app.router.add_get("/api/ears", self.api_list_ears)
        self.app.router.add_post("/api/ears", self.api_create_ear)
        self.app.router.add_put("/api/ears/{ear_id}", self.api_update_ear)
        self.app.router.add_post("/api/ears-local", self.api_ears_local)
        self.app.router.add_delete("/api/ears/{ear_id}", self.api_delete_ear)
        self.app.router.add_get("/api/device/{mac}/ears", self.api_device_ears)
        self.app.router.add_get("/api/rtl433-settings", self.api_get_rtl433_settings)
        self.app.router.add_post("/api/rtl433-settings", self.api_set_rtl433_settings)
        # Authentication
        self.app.router.add_post("/api/auth/login", self.api_login)
        self.app.router.add_post("/api/auth/logout", self.api_logout)
        self.app.router.add_get("/api/auth/status", self.api_auth_status)
        self.app.router.add_post("/api/auth/setup", self.api_auth_setup)

    def _create_session(self) -> str:
        """Create a new session token."""
        token = secrets.token_urlsafe(32)
        self._sessions[token] = datetime.now() + self._session_duration
        return token

    def _validate_session(self, token: str) -> bool:
        """Check if a session token is valid."""
        if not token or token not in self._sessions:
            return False
        if datetime.now() > self._sessions[token]:
            del self._sessions[token]
            return False
        return True

    async def _check_auth(self, request: web.Request) -> bool:
        """Check if request is authenticated (when auth is enabled)."""
        settings = await db.get_settings()
        if not settings.auth_enabled:
            return True  # Auth disabled, allow all

        token = request.cookies.get("session")
        return self._validate_session(token)

    @web.middleware
    async def _auth_middleware(self, request: web.Request, handler):
        """Default-deny: every route requires a valid session unless listed in PUBLIC_PATHS."""
        if request.path in PUBLIC_PATHS:
            return await handler(request)
        if request.path.startswith("/api/site/v1/"):
            return await handler(request)  # sites authenticate with their own site token
        if request.path.startswith(EARS_PUBLIC_PREFIX):
            # Remote ears authenticate with their own bearer token (checked
            # in the handler), never with a dashboard session.
            return await handler(request)
        if not await self._check_auth(request):
            if request.path.startswith("/api/"):
                return json_response({"error": "Unauthorized"}, status=401)
            raise web.HTTPFound("/login")
        return await handler(request)

    async def index(self, request: web.Request) -> web.Response:
        """Serve the main dashboard."""
        return web.Response(text=ALL_PAGE, content_type="text/html")

    async def login_page(self, request: web.Request) -> web.Response:
        """Serve the login page."""
        # If already authenticated, redirect to home
        if await self._check_auth(request):
            settings = await db.get_settings()
            if settings.auth_enabled:
                raise web.HTTPFound("/")
        return web.Response(text=LOGIN_TEMPLATE, content_type="text/html")

    async def settings_page(self, request: web.Request) -> web.Response:
        """Serve the settings page."""
        return web.Response(text=SETTINGS_PAGE, content_type="text/html")

    async def live_page(self, request: web.Request) -> web.Response:
        """Serve the "nearby now" live view (devices seen within the last
        minute), separate from the main triage dashboard."""
        return web.Response(text=LIVE_PAGE, content_type="text/html")

    async def about_page(self, request: web.Request) -> web.Response:
        """Serve the about page."""
        return web.Response(text=ABOUT_PAGE, content_type="text/html")

    async def api_live_events(self, request: web.Request) -> web.StreamResponse:
        """Server-Sent Events stream: pushes a device's JSON the instant
        it's upserted from a scan (see broadcast_sighting, called from
        daemon.py's scan loops right after db.upsert_device()), so a
        newly-seen device appears on screen without waiting for the
        dashboard's next poll tick. Purely additive -- the existing
        periodic refreshDevices() poll stays as-is, as the source of
        truth for pagination/stats/filter reconciliation; this only
        makes *new* sightings show up sooner than that poll interval."""
        resp = web.StreamResponse(
            status=200,
            headers={
                "Content-Type": "text/event-stream",
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )
        try:
            await resp.prepare(request)
            self._sse_clients.add(resp)
            # Nothing to send from this end -- broadcast_sighting() writes
            # to `resp` directly from elsewhere. Just hold the connection
            # open until the client disconnects, with a periodic comment
            # ping so idle proxies/browsers don't time it out.
            while True:
                await asyncio.sleep(20)
                await resp.write(b": ping\n\n")
        except (ConnectionResetError, ConnectionError, asyncio.CancelledError):
            # Covers both the builtin ConnectionResetError and aiohttp's
            # own ClientConnectionResetError (a ConnectionError subclass)
            # -- a client that disconnects mid-prepare or mid-ping must
            # never surface as an unhandled exception in the daemon log.
            pass
        finally:
            self._sse_clients.discard(resp)
        return resp

    async def broadcast_sighting(self, device_json: dict) -> None:
        """Push one device's JSON to every connected dashboard immediately
        -- called from daemon.py right after db.upsert_device() for each
        sighting, not batched to end-of-scan-cycle, so it's on screen as
        close to real-time as the radio itself allows. A dead/slow client
        is dropped rather than allowed to block the others."""
        if not self._sse_clients:
            return
        payload = f"data: {json.dumps(timefmt.stamp(device_json))}\n\n".encode("utf-8")
        dead = set()
        for resp in self._sse_clients:
            try:
                await resp.write(payload)
            except (ConnectionResetError, RuntimeError):
                dead.add(resp)
        self._sse_clients -= dead

    async def api_devices(self, request: web.Request) -> web.Response:
        """Get paginated devices and dashboard stats."""
        def _safe_int(value: str, default: int) -> int:
            try:
                return int(value)
            except (TypeError, ValueError):
                return default

        page = max(1, _safe_int(request.query.get("page", "1"), 1))
        page_size = max(10, min(_safe_int(request.query.get("page_size", "50"), 50), 250))
        device_filter = request.query.get("filter", "all")
        search = request.query.get("search")
        sort_column = request.query.get("sort", "last_seen")
        sort_direction = request.query.get("direction", "desc")

        groups = await db.get_groups()
        group_lookup = {g.id: g for g in groups}

        # A category filter includes the category itself and every category
        # below it, at any depth: "Home" lists Home, Home / IoT and anything
        # under those; "Home / IoT" lists only IoT and what is under it.
        group_ids = None
        show_all = False
        raw_group_id = request.query.get("group_id")
        if raw_group_id == "__all__":
            show_all = True
        elif raw_group_id:
            try:
                target_group_id = int(raw_group_id)
                group_ids = category_and_descendants(target_group_id, groups)
            except ValueError:
                pass

        hide_classified = request.query.get("hide_classified") == "1"
        hide_grouped = request.query.get("hide_grouped") == "1"
        hide_nameless = request.query.get("hide_nameless") == "1"
        hide_apple = request.query.get("hide_apple") == "1"

        first_seen_filter = request.query.get("first_seen") or None
        if first_seen_filter not in ("6h", "12h", "24h", "48h", "7d", "30d"):
            first_seen_filter = None

        active_within_seconds = None
        raw_active_within = request.query.get("active_within")
        if raw_active_within:
            try:
                active_within_seconds = max(1, int(raw_active_within))
            except ValueError:
                pass

        # The live/"nearby now" view (active_within set) is a real-time
        # presence radar -- most of what's actually broadcasting around you
        # at any moment uses a randomized address, so unlike the main
        # dashboard's curated persistent-identity list, it's included here.
        # Over a long window (hours) the rotating random addresses would drown
        # everything, so they are left out there, like on the All devices page.
        exclude_randomized = not active_within_seconds or active_within_seconds > 3600

        devices, total = await db.get_devices_page(
            page=page,
            page_size=page_size,
            show_all=show_all,
            include_ignored=True,
            device_filter=device_filter,
            search=search,
            sort_column=sort_column,
            sort_direction=sort_direction,
            exclude_randomized=exclude_randomized,
            group_ids=group_ids,
            hide_classified=hide_classified,
            hide_grouped=hide_grouped,
            active_within_seconds=active_within_seconds,
            first_seen_filter=first_seen_filter,
            hide_nameless=hide_nameless,
            hide_apple=hide_apple,
        )
        stats = await db.get_dashboard_stats(include_ignored=True)

        total_pages = max(1, math.ceil(total / page_size)) if total else 1
        if total > 0 and page > total_pages:
            page = total_pages
            devices, total = await db.get_devices_page(
                page=page,
                page_size=page_size,
                include_ignored=True,
                device_filter=device_filter,
                search=search,
                sort_column=sort_column,
                sort_direction=sort_direction,
                group_ids=group_ids,
                show_all=show_all,
                hide_classified=hide_classified,
                hide_grouped=hide_grouped,
                active_within_seconds=active_within_seconds,
                exclude_randomized=exclude_randomized,
                first_seen_filter=first_seen_filter,
                hide_nameless=hide_nameless,
                hide_apple=hide_apple,
            )

        device_list = [
            _device_to_json(d, group_lookup.get(d.group_id) if d.group_id else None,
                            _group_path(group_lookup.get(d.group_id), group_lookup) if d.group_id else None)
            for d in devices
        ]

        total_pages = max(1, math.ceil(total / page_size)) if total else 1
        return json_response({
            "devices": device_list,
            "total": stats["total"],
            "randomized_count": stats["randomized_count"],
            "active_today": stats["active_today"],
            "new_past_hour": stats["new_past_hour"],
            "filter_counts": stats["filter_counts"],
            "page": page,
            "page_size": page_size,
            "page_count": len(device_list),
            "total_pages": total_pages,
            "total_matching": total,
            "has_prev": page > 1,
            "has_next": page < total_pages,
        })

    async def api_export_devices(self, request: web.Request) -> web.Response:
        """Stream a CSV export (one row per sighting) for the matching devices.

        The CSV is generated and streamed server-side so the browser downloads
        straight to disk. Building it client-side meant pulling every sighting
        into one giant JSON response (hundreds of MB on a busy sensor) and then
        concatenating an even larger string in the page — which simply never
        finished. Sightings are read in MAC batches so memory stays bounded
        regardless of history size.

        Accepts either GET query params or POST form fields. ``macs`` (a
        comma-separated allow-list) pins the export to a specific selection or
        date-filtered set; ``screenshot=1`` mirrors the dashboard's privacy
        obfuscation. POST is used for large selections that would overflow a URL.
        """
        if request.method == "POST":
            params = await request.post()
        else:
            params = request.query

        device_filter = params.get("filter", "all")
        search = params.get("search") or None
        sort_column = params.get("sort", "last_seen")
        sort_direction = params.get("direction", "desc")
        screenshot = str(params.get("screenshot", "")).lower() in ("1", "true", "yes")
        macs_param = params.get("macs")
        explicit_macs = (
            [m for m in macs_param.split(",") if m] if macs_param else None
        )

        # Export everything that matches the query, including randomized-MAC and
        # ignored devices that the dashboard hides by default.
        devices = await db.get_devices_export(
            include_ignored=True,
            device_filter=device_filter,
            search=search,
            sort_column=sort_column,
            sort_direction=sort_direction,
            exclude_randomized=False,
        )

        # A selection or date filter scopes the export to specific MACs, kept in
        # the order the client supplied them.
        if explicit_macs is not None:
            order = {m: i for i, m in enumerate(explicit_macs)}
            wanted = set(explicit_macs)
            devices = [d for d in devices if d.mac in wanted]
            devices.sort(key=lambda d: order.get(d.mac, len(order)))

        groups = await db.get_groups()
        group_lookup = {g.id: g for g in groups}

        # Leave out chosen categories and their subcategories (your own gear,
        # Fieldwatch's "exports without Mine").
        skip = {int(x) for x in str(params.get("exclude_groups") or "").split(",") if x.strip().isdigit()}
        if skip:
            skip |= {g.id for g in groups if g.parent_id in skip}
            devices = [d for d in devices if d.group_id not in skip]

        export_format = "json" if str(params.get("format", "csv")).lower() == "json" else "csv"

        def _obfuscate_mac(mac: str) -> str:
            if not screenshot or not mac:
                return mac
            if is_macos_uuid(mac):
                return mac[:8] + "-XXXX-XXXX-XXXX-XXXXXXXXXXXX"
            parts = mac.split(":")
            if len(parts) == 6:
                return parts[0] + ":" + parts[1] + ":XX:XX:XX:XX"
            return mac[:5] + ":XX:XX:XX:XX"

        def _obfuscate_name(name: str) -> str:
            if not screenshot or not name:
                return name
            if len(name) <= 2:
                return "**"
            return name[:2] + "*" * min(len(name) - 2, 8)

        filename = (
            "bluewatch-export-" + datetime.now().strftime("%Y-%m-%d") + "." + export_format
        )
        content_type = (
            "application/json; charset=utf-8"
            if export_format == "json"
            else "text/csv; charset=utf-8"
        )
        response = web.StreamResponse(
            status=200,
            headers={
                "Content-Type": content_type,
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )
        await response.prepare(request)

        if export_format == "json":
            await self._stream_devices_json(
                response, devices, group_lookup, _obfuscate_mac, _obfuscate_name
            )
        else:
            await self._stream_devices_csv(
                response, devices, group_lookup, _obfuscate_mac, _obfuscate_name
            )

        await response.write_eof()
        return response

    async def _stream_devices_csv(
        self, response, devices, group_lookup, obfuscate_mac, obfuscate_name
    ) -> None:
        """Write the device export as CSV (one row per sighting) to the stream."""
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")

        def _flush() -> bytes:
            data = buffer.getvalue().encode("utf-8")
            buffer.seek(0)
            buffer.truncate(0)
            return data

        writer.writerow([
            "MAC", "Vendor", "Identifier", "Type", "BT_Type", "Device_Class",
            "Watched", "Ignored", "First_Seen", "Last_Seen", "Total_Sightings",
            "Group", "Service_UUIDs", "UUID_Names", "Notes",
            "Sighting_Time", "RSSI", "Proximity_Zone",
        ])
        await response.write(_flush())

        # Walk the devices in MAC batches, pulling each batch's raw sightings as
        # we go so the full history never has to live in memory at once.
        chunk = 400
        for start in range(0, len(devices), chunk):
            subset = devices[start:start + chunk]
            sightings = await db.get_sightings_for_export([d.mac for d in subset])
            sightings_by_mac: dict[str, list[dict]] = {}
            for s in sightings:
                sightings_by_mac.setdefault(s["mac"], []).append(s)

            for d in subset:
                device_type = d.device_type or classify_device(
                    d.vendor, d.friendly_name, d.service_uuids, d.device_class, d.manufacturer_data,
                    appearance=d.appearance, service_data=d.service_data, mac=d.mac,
                )
                group = group_lookup.get(d.group_id) if d.group_id else None
                uuids = "; ".join(d.service_uuids) if d.service_uuids else ""
                uuid_names = "; ".join(get_uuid_names(d.service_uuids) or [])
                base = [
                    obfuscate_mac(d.mac),
                    d.vendor or "",
                    obfuscate_name(d.friendly_name) if d.friendly_name else "",
                    get_type_label(device_type) or device_type or "",
                    d.bt_type or "",
                    d.device_class if d.device_class is not None else "",
                    "Yes" if d.watched else "No",
                    "Yes" if d.ignored else "No",
                    timefmt.to_iso(d.first_seen) if d.first_seen else "",
                    timefmt.to_iso(d.last_seen) if d.last_seen else "",
                    d.total_sightings if d.total_sightings is not None else "",
                    group.name if group else "",
                    uuids,
                    uuid_names,
                    d.notes or "",
                ]
                device_sightings = sightings_by_mac.get(d.mac)
                if not device_sightings:
                    # Keep the device even if it has no stored sightings.
                    writer.writerow(base + ["", "", ""])
                    continue
                for s in device_sightings:
                    rssi = s.get("rssi")
                    writer.writerow(base + [
                        timefmt.to_iso(s.get("timestamp")) or "",
                        rssi if rssi is not None else "",
                        db.rssi_to_proximity_zone(rssi),
                    ])
            await response.write(_flush())

    async def _stream_devices_json(
        self, response, devices, group_lookup, obfuscate_mac, obfuscate_name
    ) -> None:
        """Write the device export as a JSON array (sightings nested per device).

        Streamed device-by-device behind a single top-level array so the whole
        history never has to be assembled in memory, mirroring the CSV path.
        """
        await response.write(b"[")
        first = True
        chunk = 400
        for start in range(0, len(devices), chunk):
            subset = devices[start:start + chunk]
            sightings = await db.get_sightings_for_export([d.mac for d in subset])
            sightings_by_mac: dict[str, list[dict]] = {}
            for s in sightings:
                sightings_by_mac.setdefault(s["mac"], []).append(s)

            for d in subset:
                device_type = d.device_type or classify_device(
                    d.vendor, d.friendly_name, d.service_uuids, d.device_class, d.manufacturer_data,
                    appearance=d.appearance, service_data=d.service_data,
                )
                group = group_lookup.get(d.group_id) if d.group_id else None
                record = {
                    "mac": obfuscate_mac(d.mac),
                    "vendor": d.vendor,
                    "identifier": obfuscate_name(d.friendly_name) if d.friendly_name else None,
                    "type": get_type_label(device_type) or device_type,
                    "device_type": device_type,
                    "bt_type": d.bt_type,
                    "device_class": d.device_class,
                    "watched": bool(d.watched),
                    "ignored": bool(d.ignored),
                    "first_seen": (d.first_seen.isoformat()) if d.first_seen else None,
                    "last_seen": (d.last_seen.isoformat()) if d.last_seen else None,
                    "total_sightings": d.total_sightings,
                    "group": group.name if group else None,
                    "service_uuids": d.service_uuids or [],
                    "uuid_names": get_uuid_names(d.service_uuids) or [],
                    "notes": d.notes or None,
                    "sightings": [
                        {
                            "timestamp": s.get("timestamp"),
                            "rssi": s.get("rssi"),
                            "proximity_zone": db.rssi_to_proximity_zone(s.get("rssi")),
                        }
                        for s in sightings_by_mac.get(d.mac, [])
                    ],
                }
                prefix = b"" if first else b","
                first = False
                await response.write(prefix + json.dumps(timefmt.stamp(record)).encode("utf-8"))

        await response.write(b"]")

    async def api_device(self, request: web.Request) -> web.Response:
        """Get detailed info for a single device."""
        mac = request.match_info["mac"]
        device = await db.get_device(mac)

        if not device:
            return json_response({"error": "Device not found"}, status=404)

        hourly = await db.get_hourly_distribution(mac, 30)
        daily = await db.get_daily_distribution(mac, 30)
        sightings = await db.get_sightings(mac, 30)
        daily_timeline = await db.get_daily_sightings(mac, 30)
        auto_type, confidence, confidence_reason = classify_device_detail(device.vendor, device.friendly_name, device.service_uuids, device.device_class, device.manufacturer_data, appearance=device.appearance, service_data=device.service_data, mac=device.mac)
        device_type = device.device_type or auto_type
        auto_confidence = "manual" if device.device_type else confidence
        if device.device_type:
            confidence, confidence_reason = "manual", "type set by hand"
        if device.manual_confidence:
            confidence, confidence_reason = device.manual_confidence, "set by hand"

        # Calculate pattern summary
        pattern = self._analyze_pattern(hourly, daily, len(sightings))

        # Calculate average RSSI from recent sightings
        rssi_values = [s.rssi for s in sightings if s.rssi is not None]
        avg_rssi = round(sum(rssi_values) / len(rssi_values)) if rssi_values else None

        # Get proximity zone from latest RSSI
        latest_rssi = rssi_values[0] if rssi_values else None
        proximity_zone = db.rssi_to_proximity_zone(latest_rssi) if latest_rssi else "unknown"

        return json_response({
            "device": {
                "mac": device.mac,
                "vendor": device.vendor,
                "friendly_name": device.friendly_name,
                "device_type": device_type,
                "confidence": confidence,
                "confidence_reason": confidence_reason,
                "confidence_manual": bool(device.manual_confidence),
                "auto_confidence": auto_confidence,
                "ignored": device.ignored,
                "watched": device.watched,
                "first_seen": (device.first_seen.isoformat()) if device.first_seen else None,
                "last_seen": (device.last_seen.isoformat()) if device.last_seen else None,
                "total_sightings": device.total_sightings,
                "service_uuids": device.service_uuids,
                # Raw advertising data as hex (OnAir's idea): what the
                # decoders above did not explain can still be read by eye.
                "raw_adv": _raw_adv(device),
                "notes": device.notes,
                "group_id": device.group_id,
                "identity_mac_count": device.identity_mac_count,
                "identity_first_seen": (device.identity_first_seen.isoformat()) if device.identity_first_seen else None,
                "identity_link_method": device.identity_link_method,
                "name_conflict_at": (device.name_conflict_at.isoformat()) if device.name_conflict_at else None,
                "name_conflict_name": device.name_conflict_name,
                "apple_activity": device.apple_activity,
                "apple_activity_at": (device.apple_activity_at.isoformat()) if device.apple_activity_at else None,
                "samsung_status": device.samsung_status,
                "samsung_status_at": (device.samsung_status_at.isoformat()) if device.samsung_status_at else None,
                "fastpair_battery": device.fastpair_battery,
                "fastpair_battery_at": (device.fastpair_battery_at.isoformat()) if device.fastpair_battery_at else None,
                "drone_state": device.drone_state,
                "drone_state_at": (device.drone_state_at.isoformat()) if device.drone_state_at else None,
                "rf_state": device.rf_state,
                "rf_state_at": (device.rf_state_at.isoformat()) if device.rf_state_at else None,
                "bt_type": device.bt_type,
                "dult_state": device.dult_state,
                "dult_state_at": (device.dult_state_at.isoformat()) if device.dult_state_at else None,
                "adv_state": device.adv_state,
                "adv_state_at": (device.adv_state_at.isoformat()) if device.adv_state_at else None,
                "surveillance": surveillance_evidence(device.mac, device.friendly_name, device.manufacturer_data, device.service_uuids, device.service_data),
                "address_run": await db.get_address_run(device.mac),
            },
            "type_label": get_type_label(device_type),
            "uuid_names": get_uuid_names(device.service_uuids),
            "pattern": pattern,
            "avg_rssi": avg_rssi,
            "proximity_zone": proximity_zone,
            "hourly_heatmap": generate_hourly_heatmap(hourly),
            "daily_heatmap": generate_daily_heatmap(daily),
            "hourly_data": {str(k): v for k, v in hourly.items()},
            "daily_data": {str(k): v for k, v in daily.items()},
            "timeline": daily_timeline,
        })

    async def api_toggle_watch(self, request: web.Request) -> web.Response:
        """Toggle watched status for a device."""
        mac = request.match_info["mac"]
        device = await db.get_device(mac)

        if not device:
            return json_response({"error": "Device not found"}, status=404)

        # Toggle the watched status
        new_status = not device.watched
        await db.set_watched(mac, new_status)

        # Update notifications manager state
        if self._notifications:
            self._notifications.update_watched_state(mac, new_status)

        return json_response({
            "mac": mac,
            "watched": new_status,
        })

    async def api_set_device_group(self, request: web.Request) -> web.Response:
        """Set the group for a device."""
        mac = request.match_info["mac"]
        device = await db.get_device(mac)

        if not device:
            return json_response({"error": "Device not found"}, status=404)

        try:
            data = await request.json()
            group_id = data.get("group_id")  # Can be None to remove from group
            await db.set_device_group(mac, group_id)
            return json_response({"mac": mac, "group_id": group_id})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_set_device_notify(self, request: web.Request) -> web.Response:
        """Set a per-device arrive/depart notification override.

        Body: {"event": "arrive"|"depart", "mode": null|"off"|"always"|"temp",
        "hours": <required when mode is "temp">}

        Works even for a MAC never actually sighted yet -- db.set_device_notify
        creates a bare placeholder row, so a known device's address can be
        pre-armed for an arrival alert ahead of its first appearance.
        """
        mac = request.match_info["mac"]

        try:
            data = await request.json()
            event = data.get("event")
            mode = data.get("mode")
            hours = data.get("hours")
            await db.set_device_notify(mac, event, mode, hours)
            return json_response({"mac": mac, "event": event, "mode": mode, "hours": hours})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_merge_devices(self, request: web.Request) -> web.Response:
        """Merge several MAC addresses (believed to be one physical device
        rotating its BLE address) into a single identity, shown as one row
        in the device list. Reuses an existing identity of the same name if
        one already exists rather than creating a duplicate cluster.

        Body: {"macs": ["AA:BB:...", ...], "name": "P mesh"}
        """
        try:
            data = await request.json()
            macs = data.get("macs") or []
            name = (data.get("name") or "").strip()
            if not macs or not name:
                return json_response({"error": "macs (non-empty list) and name are required"}, status=400)
            identity_id = await db.merge_devices_into_identity(macs, name)
            return json_response({"identity_id": identity_id, "name": name, "macs": macs})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_unmerge_device(self, request: web.Request) -> web.Response:
        """Detach one MAC from its identity cluster (it goes back to being
        its own row)."""
        mac = request.match_info["mac"]
        try:
            await db.unmerge_device(mac)
            return json_response({"mac": mac, "status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_identity_macs(self, request: web.Request) -> web.Response:
        """Every MAC address (with its own first/last-seen and sighting
        count) ever clustered under this identity -- the "click to see all
        MACs" drill-down."""
        try:
            identity_id = int(request.match_info["identity_id"])
        except ValueError:
            return json_response({"error": "invalid identity id"}, status=400)
        members = await db.get_identity_members(identity_id)
        return json_response({
            "identity_id": identity_id,
            "macs": [
                {
                    "mac": m.mac,
                    "vendor": m.vendor,
                    "first_seen": (m.first_seen.isoformat()) if m.first_seen else None,
                    "last_seen": (m.last_seen.isoformat()) if m.last_seen else None,
                    "total_sightings": m.total_sightings,
                }
                for m in members
            ],
        })

    async def api_set_device_name(self, request: web.Request) -> web.Response:
        """Set the friendly name for a device."""
        mac = request.match_info["mac"]
        device = await db.get_device(mac)

        if not device:
            return json_response({"error": "Device not found"}, status=404)

        try:
            data = await request.json()
            name = data.get("name", "")
            await db.set_friendly_name(mac, name)
            return json_response({"mac": mac, "friendly_name": name})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_scan_device(self, request: web.Request) -> web.Response:
        """On-demand active poll of one device ("Scan Unit") -- BLE GATT
        service/characteristic discovery or Classic SDP browsing,
        whichever matches the device's known bt_type. Unlike everything
        else in BlueWatch, this actively connects to the target device
        rather than only listening -- only ever triggered manually, one
        device (or an operator-selected batch -- see api_scan_batch_start)
        at a time, from the UI."""
        mac = request.match_info["mac"]
        device = await db.get_device(mac)
        if not device:
            return json_response({"error": "Device not found"}, status=404)
        if is_mdns_key(mac):
            return json_response({"error": "Scan Unit only works on Bluetooth devices"}, status=400)

        try:
            result = await self._scan_one_device(mac, device)
        except Exception as e:
            return json_response({"error": str(e)}, status=500)

        return json_response(result)

    async def _scan_one_device(self, mac: str, device, timeout: float | None = None) -> dict:
        """The actual Scan Unit work for one device -- GATT/SDP poll, then
        Fast Pair verification/model read alongside it. Factored out of
        api_scan_device() so the batch job (api_scan_batch_start) can
        reuse the exact same logic against a whole list of devices.
        `timeout` (seconds) overrides poll_ble_device()/poll_classic_device()'s
        own default when given -- the batch job passes a short one so a
        run full of non-responders (iPhones, out-of-range devices) stays
        fast; a single manually-triggered scan leaves it at None for the
        more patient default."""
        from ..active_scan import poll_ble_device, poll_classic_device

        ble_kwargs = {"adapter": self._adapter}
        classic_kwargs = {}
        if timeout is not None:
            ble_kwargs["timeout"] = timeout
            classic_kwargs["timeout"] = timeout

        bt_type = device.bt_type or "ble"
        if bt_type == "classic":
            result = await poll_classic_device(mac, **classic_kwargs)
        elif bt_type == "both":
            # Try BLE first (faster, more commonly useful), fall back
            # to classic SDP if the BLE connection itself fails.
            result = await poll_ble_device(mac, **ble_kwargs)
            if not result.get("ok"):
                result = await poll_classic_device(mac, **classic_kwargs)
        else:
            result = await poll_ble_device(mac, **ble_kwargs)

        result["bt_type"] = bt_type
        if result.get("ok"):
            applied = await self._apply_scan_unit_results(mac, device, result)
            result["applied"] = applied

        # Fast Pair anti-spoof verification, run alongside (not instead of)
        # the GATT enumeration above -- only for BLE devices advertising a
        # Fast Pair Model ID, and only when the operator has turned this on
        # in Config, since it's a distinct crypto challenge/response step
        # beyond generic Device Information reads.
        if bt_type in ("ble", "both"):
            from .. import fastpair
            from ..fastpair_models import identify_fastpair_device as identify_fastpair_passive

            fastpair_enabled = await db.get_fastpair_settings()
            model_id_hex = fastpair.model_id_from_service_data(device.service_data)
            if fastpair_enabled and model_id_hex:
                fp_result = await fastpair.verify_fastpair_device(mac, model_id_hex, adapter=self._adapter)
                result["fastpair"] = fp_result
                if fp_result.get("ok") and fp_result.get("verified"):
                    if not device.device_type:
                        await db.set_device_type(mac, "phone")
            elif model_id_hex and not fastpair_enabled:
                result["fastpair"] = {"ok": False, "error": "Fast Pair verification is disabled in Config."}

            # Active Fast Pair Model ID read (plain, unauthenticated GATT
            # characteristic read -- unrelated to the crypto verification
            # above). Once a Fast Pair accessory is already paired to its
            # owner's phone it typically stops broadcasting the Model ID
            # passively, but the GATT characteristic keeps answering it --
            # only worth attempting when we don't already have it passively
            # and the device actually advertises the Fast Pair service.
            fastpair_uuid_present = any("fe2c" in (u or "").lower() for u in (device.service_uuids or []))
            if not identify_fastpair_passive(device.service_data) and (model_id_hex or fastpair_uuid_present):
                fp_model = await fastpair.read_fastpair_model_id(mac, adapter=self._adapter)
                if fp_model:
                    result["fastpair_model"] = fp_model
                    applied = result.setdefault("applied", {})
                    if not device.vendor and fp_model.get("manufacturer"):
                        await db.set_device_vendor(mac, fp_model["manufacturer"])
                        applied["vendor"] = fp_model["manufacturer"]
                    if not device.friendly_name and fp_model.get("name"):
                        await db.set_friendly_name(mac, fp_model["name"])
                        applied["identifier"] = fp_model["name"]
                    if not device.device_type:
                        from ..classifier import FASTPAIR_DEVICE_TYPE_MAP
                        guessed_type = FASTPAIR_DEVICE_TYPE_MAP.get(fp_model.get("device_type_raw"))
                        if guessed_type:
                            await db.set_device_type(mac, guessed_type)
                            applied["device_type"] = guessed_type

        return result

    async def api_scan_batch_start(self, request: web.Request) -> web.Response:
        """Start a batch Scan Unit run against an operator-chosen list of
        devices -- e.g. "scan every currently-visible Unknown device" --
        one at a time, in the background. Still fundamentally the same
        manually-triggered active poll as api_scan_device(), just queued
        up for several devices instead of clicked one at a time; never
        runs on its own without this being called. Only one batch can be
        in flight; the frontend is expected to disable the trigger while
        api_scan_batch_status reports running: true."""
        if self._batch_scan_state.get("running"):
            return json_response({"error": "A batch scan is already running"}, status=409)

        try:
            data = await request.json()
            macs = [m for m in (data.get("macs") or []) if isinstance(m, str) and not is_mdns_key(m)]
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

        if not macs:
            return json_response({"error": "No MAC addresses given"}, status=400)
        if len(macs) > 200:
            return json_response({"error": "Too many devices for one batch (max 200)"}, status=400)

        self._batch_scan_cancel = False
        self._batch_scan_state = {
            "running": True,
            "total": len(macs),
            "completed": 0,
            "current_mac": None,
            "results": [],
        }
        self._batch_scan_task = asyncio.create_task(self._run_batch_scan(macs))
        return json_response({"status": "started", "total": len(macs)})

    # Deliberately much shorter than a single manually-triggered scan's
    # default (BLE_TIMEOUT=12s onboard / up to 25s over the ESP32): a
    # batch run is expected to spend most of its time on devices that
    # simply never answer (an iPhone ignoring the connection, or
    # something that's since drifted out of range), and burning the full
    # patient timeout on each one would make a 30-device batch take the
    # better part of an hour for little gain -- a real device usually
    # answers within a second or two if it's going to at all.
    _BATCH_SCAN_TIMEOUT = 6.0

    async def _run_batch_scan(self, macs: list[str]) -> None:
        state = self._batch_scan_state
        try:
            for mac in macs:
                if self._batch_scan_cancel:
                    break
                state["current_mac"] = mac
                device = await db.get_device(mac)
                if not device:
                    entry = {"mac": mac, "ok": False, "error": "Device not found"}
                else:
                    try:
                        result = await self._scan_one_device(mac, device, timeout=self._BATCH_SCAN_TIMEOUT)
                    except Exception as e:
                        result = {"ok": False, "error": str(e)}
                    entry = {
                        "mac": mac,
                        "ok": result.get("ok", False),
                        "error": result.get("error"),
                        "applied": result.get("applied"),
                    }
                state["results"].append(entry)
                state["completed"] += 1
        finally:
            state["running"] = False
            state["current_mac"] = None

    async def api_scan_batch_status(self, request: web.Request) -> web.Response:
        """Poll-based progress for the running (or just-finished) batch
        scan -- simple GET polling rather than a websocket, since this is
        a one-at-a-time, operator-watched foreground action, not a
        continuous stream."""
        return json_response(self._batch_scan_state)

    async def api_scan_batch_cancel(self, request: web.Request) -> web.Response:
        """Stop a running batch scan before its next device -- does not
        abort a poll already in flight, just skips the rest of the list."""
        self._batch_scan_cancel = True
        return json_response({"status": "ok"})

    async def _apply_scan_unit_results(self, mac: str, device, result: dict) -> dict:
        """Fill in vendor/identifier/type from a successful Scan Unit poll,
        but only fields the operator hasn't already set by hand -- this
        never overwrites an existing vendor, identifier, or type, it only
        fills gaps that active probing can answer more precisely than
        passive advertisement data ever could."""
        applied = {}

        vendor_hint = None
        name_hint = None

        device_info = result.get("device_info") or {}
        if device_info:
            manufacturer = device_info.get("Manufacturer Name")
            model = device_info.get("Model Number")
            if manufacturer:
                vendor_hint = manufacturer
            if manufacturer and model:
                name_hint = f"{manufacturer} {model}"
            elif model:
                name_hint = model
        elif result.get("records"):
            # Classic/SDP: less structured, but "Service Provider" is
            # sometimes populated with the vendor name.
            for rec in result["records"]:
                provider = rec.get("Service Provider")
                if provider:
                    vendor_hint = provider
                    break

        if vendor_hint and not device.vendor:
            await db.set_device_vendor(mac, vendor_hint)
            applied["vendor"] = vendor_hint

        if name_hint and not device.friendly_name:
            await db.set_friendly_name(mac, name_hint)
            applied["identifier"] = name_hint

        if not device.device_type:
            guessed_type = classify_device(
                vendor_hint or device.vendor,
                name_hint or device.friendly_name,
                device.service_uuids,
                device.device_class,
                device.manufacturer_data,
                service_data=device.service_data,
                mac=mac,
            )
            if guessed_type and guessed_type != "unknown":
                await db.set_device_type(mac, guessed_type)
                applied["device_type"] = guessed_type

        return applied

    async def api_device_rssi(self, request: web.Request) -> web.Response:
        """Get RSSI history for a device."""
        mac = request.match_info["mac"]
        days = int(request.query.get("days", "7"))

        rssi_history = await db.get_rssi_history(mac, days)
        return json_response({"mac": mac, "rssi_history": rssi_history})

    async def api_device_live(self, request: web.Request) -> web.Response:
        """Every advertisement/frame heard from this device in the last 60 s,
        per radio path, while Device Details is open (livesignal.py). The
        first call starts recording, so the panel fills from then on."""
        mac = request.match_info["mac"].upper()
        livesignal.LIVE.watch(mac)
        snap = livesignal.LIVE.snapshot(mac)
        names = None
        for p in snap["paths"]:
            if p["path"].startswith("ear:"):
                if names is None:
                    names = {row["id"]: row["name"] for row in await db.list_ears()}
                _, ear_id, listener = p["path"].split(":", 2)
                ear = names.get(int(ear_id), "ear") if ear_id.isdigit() else "ear"
                p["label"] = listener if listener and listener != ear else ear
                p["ear"] = ear
            else:
                p["label"] = {"ble": "This unit (Bluetooth)", "wifi": "This unit (Wi-Fi ears)",
                              "rf": "This unit (RTL-SDR)"}.get(p["path"], p["path"])
        return json_response(snap)

    async def api_device_live_signal(self, request: web.Request) -> web.Response:
        """Live signal-strength snapshot for the Device Details modal --
        polled every few seconds while the modal is open (see
        showDevice()'s startLiveSignalPolling() in templates.py), inspired
        by Fieldwatch's "Signal trend" + "Presence" panel (OffGridPete/
        Fieldwatch, MIT licensed -- reimplemented against BlueWatch's own
        sightings data, no code copied). Returns the last `minutes` of
        sightings for a live sparkline, plus a presence_pct: the window
        split into 10-second buckets, presence_pct is the percentage of
        buckets with at least one sighting -- a device advertising every
        few seconds fills most buckets (near 100%); one seen once and
        gone reads near 0%, independent of its actual advertising
        interval (which varies a lot device to device)."""
        mac = request.match_info["mac"]
        minutes = max(1, min(int(request.query.get("minutes", "15")), 60))

        sightings = await db.get_recent_sightings(mac, minutes)

        bucket_seconds = 10
        total_buckets = max(1, (minutes * 60) // bucket_seconds)
        now = datetime.now()
        window_start = now - timedelta(minutes=minutes)
        filled_buckets = set()
        for s in sightings:
            try:
                ts = datetime.fromisoformat(s["timestamp"])
            except (ValueError, TypeError):
                continue
            bucket_index = int((ts - window_start).total_seconds() // bucket_seconds)
            if 0 <= bucket_index < total_buckets:
                filled_buckets.add(bucket_index)
        presence_pct = round(100 * len(filled_buckets) / total_buckets, 1)

        last_seen_seconds_ago = None
        current_rssi = None
        if sightings:
            last = sightings[-1]
            current_rssi = last["rssi"]
            try:
                last_ts = datetime.fromisoformat(last["timestamp"])
                last_seen_seconds_ago = round((now - last_ts).total_seconds(), 1)
            except (ValueError, TypeError):
                pass

        # Prefer the continuous scanner's own in-memory last-advertisement
        # state over the DB-derived value above when it's available -- the
        # radio hears every advertisement in real time regardless of
        # SCAN_INTERVAL (that only governs how often accumulated results
        # get written to SQLite), so this is what actually gets this panel
        # down to sub-second freshness instead of occasionally being up to
        # SCAN_INTERVAL seconds behind. Falls back to the DB-derived
        # reading above for the ESP32 second-radio path (no continuous
        # in-memory feed) or if this MAC hasn't been heard since the
        # scanner last (re)started.
        if self._scanner is not None:
            live = self._scanner.get_live_rssi(mac)
            if live is not None:
                current_rssi = live["rssi"]
                last_seen_seconds_ago = round(live["seconds_ago"], 1)

        return json_response({
            "mac": mac,
            "minutes": minutes,
            "sightings": sightings,
            "presence_pct": presence_pct,
            "current_rssi": current_rssi,
            "last_seen_seconds_ago": last_seen_seconds_ago,
        })

    async def api_priority_devices(self, request: web.Request) -> web.Response:
        """Devices that must always surface regardless of the main table's
        active filters: everything explicitly watched (gold star), plus any
        device whose type is on the operator's Type-Based Alerts list
        (Config > Alerts, e.g. "drone") seen within the last 30 minutes --
        so a brand-new drone MAC that was never individually watched still
        jumps out the moment it's seen, not just returning devices."""
        # Watchlist and type alerts are sticky: they stay until someone
        # acknowledges them (the cross), so nothing is missed.
        alerts = await db.get_open_type_alerts()
        now = datetime.now()

        device_list = []
        for a in alerts:
            device_type = a["type"] or "unknown"
            try:
                present = (now - datetime.fromisoformat(a["last_seen"])).total_seconds() <= 60
            except (TypeError, ValueError):
                present = False
            device_list.append({
                "mac": a["mac"],
                "vendor": a["vendor"],
                "friendly_name": a["friendly_name"],
                "device_type": device_type,
                "type_icon": get_type_icon(device_type),
                "type_label": get_type_label(device_type),
                "watched": bool(a["watched"]),
                "first_seen": a["first_seen"],
                "last_seen": a["last_seen"],
                "present": present,
                "alert_id": a["id"],
                "reason": "watched" if a["reason"] == "watched" else "type_alert",
            })

        return json_response({"devices": device_list})

    async def api_drone_alerts(self, request: web.Request) -> web.Response:
        """Open (not dismissed) drone alerts with what each drone says about
        itself, for the dashboard's drone warning pop-up."""
        now = datetime.now()
        out = []
        for a in await db.get_open_drone_alerts():
            try:
                present = (now - datetime.fromisoformat(a["last_seen"])).total_seconds() <= 60
            except (TypeError, ValueError):
                present = False
            out.append({
                "alert_id": a["id"], "mac": a["mac"],
                "name": a["friendly_name"] or a["vendor"] or "Drone",
                "vendor": a["vendor"], "radio": a["bt_type"], "rssi": a["rssi"],
                "first_seen": a["first_seen"], "last_seen": a["last_seen"], "present": present,
                "state": a["state"],
            })
        if request.path == "/api/drone-alerts":
            # Drones at other sites (sites.py), tagged with the site's name.
            from .. import sites
            for sid, st in sites.STATUS.items():
                for d in ((st.get("summary") or {}).get("drones") or [])[:10]:
                    if isinstance(d, dict):
                        out.append({**d, "alert_id": f"site:{sid}:{d.get('alert_id')}", "site": st.get("name"),
                                    "name": f"[{st.get('name')}] {d.get('name') or 'Drone'}"})
        return json_response({"drones": out})

    async def api_get_watch_names(self, request: web.Request) -> web.Response:
        """The names to watch for, each with the devices that matched it in
        the last 7 days (newest first, at most 5 per name)."""
        from ..watchnames import compile_names, match
        settings = await db.get_settings()
        names = compile_names(settings.watch_names)
        hits: dict[str, list] = {line: [] for line, _ in names}
        if names:
            for d in await db.get_recent_named_devices(7):
                line = match(d["friendly_name"], names)
                if line and len(hits[line]) < 5:
                    hits[line].append({"mac": d["mac"], "name": d["friendly_name"],
                                       "radio": d["bt_type"], "last_seen": d["last_seen"]})
        return json_response({"text": settings.watch_names or "",
                              "names": [{"line": line, "hits": hits[line]} for line, _ in names]})

    async def api_set_watch_names(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        text = "\n".join(x.strip() for x in str(data.get("names") or "").splitlines() if x.strip())[:1000]
        await db.set_setting("watch_names", text)
        return await self.api_get_watch_names(request)

    async def api_lora_feed(self, request: web.Request) -> web.Response:
        """Latest public mesh messages and LoRaWAN operators, for the
        dashboard's LoRa mini chat."""
        rows = await db.get_mesh_messages(None, None, None, 25)
        operators = await db.get_lorawan_operators(15)
        return json_response({"messages": rows, "lorawan": operators, "status": dict(meshlog.STATUS)})

    async def api_get_tls(self, request: web.Request) -> web.Response:
        from .. import tls
        mode = await db.get_raw_setting("https_mode") or "off"
        port = int(await db.get_raw_setting("https_port") or tls.DEFAULT_PORT)
        return json_response({"mode": mode, "port": port, "running": getattr(self, "_tls_site", None) is not None,
                              "certificate": tls.describe(mode), "secure": request.secure})

    async def api_set_tls(self, request: web.Request) -> web.Response:
        from .. import tls
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        mode = data.get("mode")
        if mode not in ("off", "self-signed", "own"):
            return json_response({"error": "Choose off, self-signed or own"}, status=400)
        try:
            port = int(data.get("port") or tls.DEFAULT_PORT)
            if not 1 <= port <= 65535 or port == self.port:
                raise ValueError
        except (TypeError, ValueError):
            return json_response({"error": "The HTTPS port must be 1-65535 and differ from the HTTP port"}, status=400)
        try:
            if mode == "own" and data.get("cert") and data.get("key"):
                await asyncio.to_thread(tls.save_own, str(data["cert"]), str(data["key"]))
            if mode == "self-signed" and data.get("renew"):
                await asyncio.to_thread(tls.make_self_signed)
        except ValueError as e:
            return json_response({"error": str(e)}, status=400)
        # Try first, save only what worked: a failed change keeps the HTTPS
        # site that was running and the settings it runs with.
        err = await self.apply_tls(mode, port)
        if err:
            return json_response({"error": err}, status=400)
        await db.set_setting("https_mode", mode)
        await db.set_setting("https_port", str(port))
        return await self.api_get_tls(request)

    async def api_tls_cert(self, request: web.Request) -> web.Response:
        """The self-signed certificate, to install as trusted on a phone or PC."""
        from .. import tls
        if not tls.SELF_CERT.exists():
            return json_response({"error": "No self-signed certificate"}, status=404)
        return web.Response(body=tls.SELF_CERT.read_bytes(), content_type="application/x-x509-ca-cert",
                            headers={"Content-Disposition": 'attachment; filename="bluewatch.crt"'})

    async def api_get_perimeter(self, request: web.Request) -> web.Response:
        from .. import perimeter
        w = perimeter.WATCH
        return json_response({"main_zone": await db.get_raw_setting("perimeter_main_zone") or "House",
                              "quiet": await db.get_raw_setting("perimeter_quiet") or "auto", "quiet_now": w.quiet,
                              "active": w.active,
                              "zones": list(w.snapshot().values()),
                              "ears": [{"id": k, "zone": z, "ring": r} for k, (z, r) in w.zones.items()]})

    async def api_set_perimeter(self, request: web.Request) -> web.Response:
        from .. import perimeter
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        main = " ".join(str(data.get("main_zone") or "House").split())[:30] or "House"
        quiet = str(data.get("quiet") or "auto").strip().lower()
        if quiet == "auto":
            resolved = perimeter.learn_quiet(await db.get_hourly_profile())
        else:
            hours = perimeter.parse_quiet(quiet)
            if hours is None:
                return json_response({"error": "Quiet hours: pick a start and an end hour that differ."}, status=400)
            quiet = resolved = f"{hours[0]:02d}-{hours[1]:02d}"
        await db.set_setting("perimeter_main_zone", main)
        await db.set_setting("perimeter_quiet", quiet)
        perimeter.WATCH.set_zones(await db.list_ears(), main, resolved)
        return await self.api_get_perimeter(request)

    async def api_site_summary(self, request: web.Request) -> web.Response:
        """This BlueWatch as a site: counts, open alerts and drones, for the
        main BlueWatch (site token required)."""
        from .. import sites, __version__
        if not sites.token_ok(request.headers.get("Authorization"), await db.get_raw_setting("site_token_hash")):
            return json_response({"error": "Unauthorized"}, status=401)
        stats = await db.get_global_stats(include_ignored=True)
        alerts = await db.get_open_type_alerts(20)
        drones = (await self.api_drone_alerts(request)).text
        return json_response({
            "name": await db.get_raw_setting("site_name") or "BlueWatch", "version": __version__,
            "total_devices": stats["total_devices"], "active_today": stats["active_today"],
            "alerts": [{"type": a["type"], "name": a["friendly_name"] or a["vendor"] or a["mac"], "mac": a["mac"],
                        "last_seen": a["last_seen"]} for a in alerts],
            "drones": json.loads(drones).get("drones", []),
        })

    async def api_get_sites(self, request: web.Request) -> web.Response:
        from .. import sites
        listed = sites.load_sites(await db.get_raw_setting("sites"))
        return json_response({
            "site_name": await db.get_raw_setting("site_name") or "",
            "token_set": bool(await db.get_raw_setting("site_token_hash")),
            "sites": [{**{k: v for k, v in s.items() if k != "token"}, **{k: v for k, v in sites.STATUS.get(s["id"], {}).items()
                       if k in ("state", "error", "summary", "checked", "last_ok")}} for s in listed],
        })

    async def api_set_sites(self, request: web.Request) -> web.Response:
        """Config > Sites: this site's name, a new site token (shown once),
        and the list of other sites to poll."""
        from .. import sites
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        out = {}
        if isinstance(data.get("site_name"), str):
            await db.set_setting("site_name", " ".join(data["site_name"].split())[:40])
        if data.get("new_token"):
            token = sites.new_token()
            await db.set_setting("site_token_hash", sites.token_hash(token))
            out["token"] = token
        if isinstance(data.get("sites"), list):
            old = {s["id"]: s for s in sites.load_sites(await db.get_raw_setting("sites"))}
            new = []
            for s in data["sites"][:20]:
                if not isinstance(s, dict) or not str(s.get("url") or "").startswith(("http://", "https://")):
                    continue
                sid = str(s.get("id") or secrets.token_hex(4))
                token = str(s.get("token") or "") or old.get(sid, {}).get("token", "")
                fp = str(s.get("fingerprint") or old.get(sid, {}).get("fingerprint", ""))[:100]
                new.append({"id": sid, "name": str(s.get("name") or "")[:40], "url": str(s["url"]).rstrip("/")[:200],
                            "token": token, "fingerprint": fp})
            await db.set_setting("sites", json.dumps(new))
        res = json.loads((await self.api_get_sites(request)).text)
        res.update(out)
        return json_response(res)

    async def api_get_exclude(self, request: web.Request) -> web.Response:
        return json_response({"text": await db.get_raw_setting("exclude_list") or ""})

    async def api_set_exclude(self, request: web.Request) -> web.Response:
        """Never store these addresses or address blocks. With purge, the
        ones already stored are removed too."""
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        text = "\n".join(x.strip() for x in str(data.get("text") or "").splitlines() if x.strip())[:20000]
        await db.set_setting("exclude_list", text)
        db.EXCLUDE.load(text)
        removed = await db.delete_excluded_devices() if data.get("purge") else 0
        return json_response({"ok": True, "full": len(db.EXCLUDE.full), "blocks": len(db.EXCLUDE.prefixes), "removed": removed})

    async def api_sdr(self, request: web.Request) -> web.Response:
        """Plugged-in SDRs and the job each one has."""
        from .. import sdr
        devices = [dict(v) for v in sdr.STATUS.values()]
        return json_response({"devices": devices,
                              "roles": [{"role": r, "label": sdr.ROLE_LABELS[r]} for r in sdr.ROLES]})

    async def api_sdr_roles(self, request: web.Request) -> web.Response:
        from .. import sdr
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        roles = sdr.load_roles(await db.get_raw_setting("sdr_roles"))
        for key, role in (data or {}).items():
            if isinstance(key, str) and role in sdr.ROLES and len(key) < 80:
                roles[key] = role
        await db.set_setting("sdr_roles", json.dumps(roles))
        for key, role in roles.items():
            if key in sdr.STATUS:
                sdr.STATUS[key]["role"] = role
        return json_response({"ok": True, "roles": roles, "note": "Applied within 30 seconds."})

    async def api_sdr_serial(self, request: web.Request) -> web.Response:
        """Give an RTL-SDR that shares its serial with another one a serial of
        its own (rtl_eeprom), so their jobs can never swap."""
        from .. import sdr
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        devices = sdr.discover()
        dev = next((d for d in devices if d.key == data.get("key")), None)
        if dev is None:
            return json_response({"error": "That radio is not plugged in any more."}, status=404)
        ok, message = await sdr.write_serial(dev, sdr.free_serial(devices))
        return json_response({"ok": ok, "message": message}, status=200 if ok else 500)

    async def api_dismiss_alert(self, request: web.Request) -> web.Response:
        try:
            alert_id = int(request.match_info["alert_id"])
        except ValueError:
            return json_response({"error": "Invalid alert id"}, status=400)
        return json_response({"dismissed": await db.dismiss_type_alert(alert_id)})

    async def api_dismiss_all_alerts(self, request: web.Request) -> web.Response:
        return json_response({"dismissed": await db.dismiss_type_alert(None)})

    async def api_device_dwell(self, request: web.Request) -> web.Response:
        """Get dwell time analysis for a device."""
        mac = request.match_info["mac"]
        days = int(request.query.get("days", "30"))
        gap_minutes = int(request.query.get("gap", "15"))

        dwell_data = await db.get_dwell_time(mac, days, gap_minutes)
        return json_response({"mac": mac, **dwell_data})

    async def api_device_correlation(self, request: web.Request) -> web.Response:
        """Get correlated devices for a device."""
        mac = request.match_info["mac"]
        days = int(request.query.get("days", "30"))
        window_minutes = int(request.query.get("window", "5"))
        gap_minutes = int(request.query.get("gap", "15"))
        edge_raw = request.query.get("edge")
        edge_minutes = int(edge_raw) if edge_raw not in (None, "") else None

        correlated = await db.get_correlated_devices(
            mac, days, window_minutes, gap_minutes, edge_minutes
        )
        return json_response({"mac": mac, "correlated_devices": correlated})

    async def api_device_rotation(self, request: web.Request) -> web.Response:
        """Find devices likely to be the same physical device (MAC rotation)."""
        mac = request.match_info["mac"]
        days = int(request.query.get("days", "7"))
        tolerance = int(request.query.get("tolerance", "6"))

        rotation = await db.get_rotation_candidates(mac, days, rssi_tolerance=tolerance)
        return json_response({"mac": mac, **rotation})

    async def api_device_proximity(self, request: web.Request) -> web.Response:
        """Get proximity zone statistics for a device."""
        mac = request.match_info["mac"]
        days = int(request.query.get("days", "7"))

        proximity = await db.get_proximity_stats(mac, days)
        return json_response({"mac": mac, **proximity})

    async def api_set_device_notes(self, request: web.Request) -> web.Response:
        """Set notes for a device."""
        mac = request.match_info["mac"]
        device = await db.get_device(mac)

        if not device:
            return json_response({"error": "Device not found"}, status=404)

        try:
            data = await request.json()
            notes = data.get("notes", "")
            await db.set_device_notes(mac, notes if notes else None)
            return json_response({"mac": mac, "notes": notes})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_set_device_vendor(self, request: web.Request) -> web.Response:
        """Manually set (or clear) a device's vendor label, overriding the
        automatic OUI lookup. Applies to the whole identity cluster if the
        device is merged with others."""
        mac = request.match_info["mac"]
        device = await db.get_device(mac)
        if not device:
            return json_response({"error": "Device not found"}, status=404)

        try:
            data = await request.json()
            vendor = data.get("vendor", "")
            await db.set_device_vendor(mac, vendor if vendor else None)
            return json_response({"mac": mac, "vendor": vendor})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_set_device_type(self, request: web.Request) -> web.Response:
        """Manually set a device's classification, overriding whatever the
        automatic vendor/name/service-UUID classifier guessed."""
        mac = request.match_info["mac"]
        device = await db.get_device(mac)
        if not device:
            return json_response({"error": "Device not found"}, status=404)

        valid_types = {t for t, _, _ in get_all_types()}
        try:
            data = await request.json()
            device_type = data.get("device_type", "")
            if device_type not in valid_types:
                return json_response({"error": "Unknown device type"}, status=400)
            await db.set_device_type(mac, device_type)
            return json_response({"mac": mac, "device_type": device_type})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_set_device_confidence(self, request: web.Request) -> web.Response:
        """Set a device's confidence by hand. Body: {"confidence": "high" |
        "medium" | "low" | null}; null goes back to the automatic grade."""
        mac = request.match_info["mac"]
        if not await db.get_device(mac):
            return json_response({"error": "Device not found"}, status=404)
        try:
            data = await request.json()
            value = data.get("confidence") or None
            await db.set_device_confidence(mac, value)
            return json_response({"mac": mac, "confidence": value})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_device_types(self, request: web.Request) -> web.Response:
        """All selectable device classification types, for the Type dropdown."""
        return json_response({
            "types": [{"value": t, "icon": icon, "label": label} for t, icon, label in get_all_types()]
        })

    def _analyze_pattern(self, hourly: dict, daily: dict, sighting_count: int) -> str:
        """Simple pattern analysis from hourly/daily data."""
        if sighting_count < 5:
            return "Insufficient data"

        parts = []

        # Frequency
        avg_per_day = sighting_count / 30
        if avg_per_day >= 5:
            parts.append("Constant")
        elif avg_per_day >= 2:
            parts.append("Very frequent")
        elif avg_per_day >= 1:
            parts.append("Daily")
        elif avg_per_day >= 0.5:
            parts.append("Regular")
        elif avg_per_day >= 0.15:
            parts.append("Occasional")
        else:
            parts.append("Rare")

        # Time pattern
        if hourly:
            total = sum(hourly.values())
            morning = sum(hourly.get(h, 0) for h in range(6, 12))
            afternoon = sum(hourly.get(h, 0) for h in range(12, 18))
            evening = sum(hourly.get(h, 0) for h in range(18, 24))
            night = sum(hourly.get(h, 0) for h in range(0, 6))

            if total > 0:
                dominant = max([(morning, "mornings"), (afternoon, "afternoons"),
                               (evening, "evenings"), (night, "nights")], key=lambda x: x[0])
                if dominant[0] / total > 0.5:
                    parts.append(dominant[1])

        # Day pattern
        if daily:
            total = sum(daily.values())
            weekday = sum(daily.get(d, 0) for d in range(5))
            weekend = sum(daily.get(d, 0) for d in range(5, 7))

            if total > 0:
                if weekday / total > 0.85:
                    parts.append("weekdays only")
                elif weekend / total > 0.7:
                    parts.append("weekends only")

        return ", ".join(parts) if parts else "No clear pattern"

    async def api_name_groups(self, request: web.Request) -> web.Response:
        """List names shared by more than one MAC (MAC-randomization duplicates)."""
        include_ignored = str(request.query.get("include_ignored", "")).lower() in ("1", "true", "yes")
        groups = await db.get_name_groups(min_devices=2, include_ignored=include_ignored)
        for g in groups:
            device_type = g.get("device_type") or classify_device(g.get("vendor"), g.get("name"))
            g["device_type"] = device_type
            g["type_icon"] = get_type_icon(device_type)
            g["type_label"] = get_type_label(device_type)
        return json_response({"groups": groups, "total": len(groups)})

    async def api_search(self, request: web.Request) -> web.Response:
        """Search for devices seen within a datetime range."""
        start_str = request.query.get("start")
        end_str = request.query.get("end")

        start_dt = None
        end_dt = None

        try:
            if start_str:
                start_dt = timefmt.from_client(start_str)
            if end_str:
                end_dt = timefmt.from_client(end_str)
        except ValueError:
            return json_response({"error": "Invalid datetime format"}, status=400)

        # Search for devices with sightings in the range
        results = await db.search_devices(None, start_dt, end_dt)

        device_list = []
        for r in results:
            device_type = r.get("device_type") or classify_device(r.get("vendor"), r.get("friendly_name"), device_class=r.get("device_class"), mac=r.get("mac"))
            device_list.append({
                "mac": r["mac"],
                "vendor": r.get("vendor"),
                "friendly_name": r.get("friendly_name"),
                "device_type": device_type,
                "type_icon": get_type_icon(device_type),
                "type_label": get_type_label(device_type),
                "ignored": r.get("ignored", False),
                "first_seen": r.get("range_first"),
                "last_seen": r.get("range_last"),
                "total_sightings": r.get("range_sightings", 0),
            })

        return json_response({
            "devices": device_list,
            "total": len(device_list),
            "query": {
                "start": start_str,
                "end": end_str,
            }
        })

    async def api_stats(self, request: web.Request) -> web.Response:
        """Get overall stats."""
        global_stats = await db.get_global_stats(include_ignored=True)

        return json_response({
            "total_devices": global_stats["total_devices"],
            "active_today": global_stats["active_today"],
            "total_sightings": global_stats["total_sightings"],
        })

    async def _auto_export_status(self) -> dict:
        files = archive.list_files()
        last_result = None
        raw = await db.get_raw_setting("auto_export_last_result")
        if raw:
            try:
                last_result = json.loads(raw)
            except ValueError:
                pass
        return {
            "enabled": (await db.get_raw_setting("auto_export_enabled", "0")) == "1",
            "days": int(await db.get_raw_setting("auto_export_days", "14")),
            "directory": str(archive.EXPORT_DIR),
            "last_run": await db.get_raw_setting("auto_export_last_run"),
            "last_result": last_result,
            "running": archive.is_running(),
            "files": files,
            "total_bytes": sum(f["size"] for f in files),
            "free_bytes": archive.free_bytes(),
        }

    async def api_auto_export_get(self, request: web.Request) -> web.Response:
        return json_response(await self._auto_export_status())

    async def api_auto_export_save(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            days = int(data.get("days", 14))
            if not 1 <= days <= 3650:
                return json_response({"error": "Days must be between 1 and 3650"}, status=400)
            await db.set_setting("auto_export_enabled", "1" if data.get("enabled") else "0")
            await db.set_setting("auto_export_days", str(days))
        except (ValueError, TypeError):
            return json_response({"error": "Invalid request"}, status=400)
        return json_response(await self._auto_export_status())

    async def api_auto_export_run(self, request: web.Request) -> web.Response:
        """Start an export now (runs in the background; poll the status)."""
        if archive.is_running():
            return json_response({"error": "An export is already running"}, status=409)
        days = max(1, int(await db.get_raw_setting("auto_export_days", "14")))
        asyncio.get_running_loop().create_task(archive.run_export(days))
        return json_response({"status": "started"})

    async def api_auto_export_file(self, request: web.Request) -> web.StreamResponse:
        path = archive.file_path(request.match_info["name"])
        if path is None:
            return json_response({"error": "File not found"}, status=404)
        return web.FileResponse(
            path,
            headers={"Content-Disposition": f'attachment; filename="{path.name}"'},
        )

    async def api_category_stats(self, request: web.Request) -> web.Response:
        """Counts, presence and 24 h activity for the dashboard sidebar."""
        return json_response(await db.get_category_stats())

    async def radar_page(self, request: web.Request) -> web.Response:
        """Serve the radar view."""
        return web.Response(text=RADAR_PAGE, content_type="text/html")

    async def ui2_css(self, request: web.Request) -> web.Response:
        return web.Response(text=ui2.UI2_CSS, content_type="text/css", headers={"Cache-Control": "no-cache"})

    async def ui2_js(self, request: web.Request) -> web.Response:
        return web.Response(text=ui2.UI2_JS, content_type="application/javascript", headers={"Cache-Control": "no-cache"})

    async def mesh_page(self, request: web.Request) -> web.Response:
        return web.Response(text=MESH_PAGE, content_type="text/html")

    async def mesh2_page(self, request: web.Request) -> web.Response:
        return web.Response(text=MESH2_PAGE, content_type="text/html")

    async def api_mesh2_echoes(self, request: web.Request) -> web.Response:
        from .. import meshpackets
        return json_response({"echoes": meshpackets.LOG.echoes()})

    async def api_mesh2_health(self, request: web.Request) -> web.Response:
        from .. import meshnodes, meshpackets
        return json_response(meshpackets.LOG.health(meshnodes.BOOK.rows()))

    async def api_mesh2_lights(self, request: web.Request) -> web.Response:
        """Status lights: each node against its own usual gap (7 days of hits)."""
        from .. import meshnodes, meshpackets
        now = datetime.now()
        cached = getattr(self, "_mesh2_hits", None)
        if cached is None or (now - cached[0]).total_seconds() > 120:
            cached = self._mesh2_hits = (now, await db.get_mesh_hit_times(now - timedelta(days=7)))
        rows = [r for r in meshnodes.BOOK.rows() if (r.get("last_seen") or "") >= (now - timedelta(days=14)).isoformat()]
        return json_response({"nodes": meshpackets.lights(cached[1], rows, now)})

    async def api_mesh2_replay(self, request: web.Request) -> web.Response:
        """The last 24 hours of nodes heard, in 10-minute slots."""
        from .. import meshnodes, meshpackets
        now = datetime.now()
        hits = await db.get_mesh_hit_times(now - timedelta(hours=24))
        out = meshpackets.replay(hits, meshnodes.BOOK.rows(), await self._mesh_here(), now)
        return json_response(out)

    async def api_mesh2_movers(self, request: web.Request) -> web.Response:
        """Nodes that moved in the last 24 hours, for the zone watch."""
        from .. import meshnodes, meshpackets
        here = await self._mesh_here()
        positions = await db.get_mesh_positions(datetime.now() - timedelta(hours=24))
        return json_response({"here": bool(here), "nodes": meshpackets.movers(positions, meshnodes.BOOK.rows(), here)})

    async def api_mesh2_discover(self, request: web.Request) -> web.Response:
        """Who hears me: one MeshCore discover request from the own node;
        the neighbours answer with how well they heard it."""
        from .. import meshnodes, meshtx
        if meshlog.MANAGER is None:
            return json_response({"error": "The mesh log is not running"}, status=503)
        if getattr(self, "_mesh2_asking", False):
            return json_response({"error": "Another question is still waiting for its answer"}, status=429)
        cfg = await db.get_mesh_config()
        radio = meshtx.radio_settings(cfg).get(meshlog.NETWORK_MESHCORE)
        ms = meshtx.airtime_ms(20, radio) if radio else 500
        if not hasattr(self, "_tx_budget"):
            self._tx_budget = meshtx.TxBudget(10.0)
        why = self._tx_budget.check(ms)
        if why:
            return json_response({"error": why}, status=429)
        self._mesh2_asking = True
        self._tx_budget.spend(ms)
        try:
            found = await meshlog.MANAGER.discover()
        except Exception as e:
            return json_response({"error": str(e) or type(e).__name__}, status=502)
        finally:
            self._mesh2_asking = False
        for f in found:
            row = meshnodes.BOOK.nodes.get((meshlog.NETWORK_MESHCORE, f["public_key"][:16])) or {}
            f["name"] = row.get("name")
            f["role"] = f.get("role") or row.get("role")
        found.sort(key=lambda f: -(f.get("snr_there") if isinstance(f.get("snr_there"), (int, float)) else -99))
        return json_response({"ok": True, "nodes": found})

    async def api_mesh2_routing(self, request: web.Request) -> web.Response:
        """Routing views (meshroutes.py): flaps, depth, backbone, flooders,
        message paths, home repeaters and hash clashes. window: seconds for
        backbone and flooders (5 min to 24 h)."""
        from .. import meshnodes, meshroutes
        try:
            window = min(max(int(request.query.get("window", 3600)), 300), 86400)
        except ValueError:
            window = 3600
        return json_response(meshroutes.summary(meshroutes.LOG.rows(), meshnodes.BOOK.rows(), window_s=window))

    async def api_mesh2_repcheck(self, request: web.Request) -> web.Response:
        return json_response(getattr(self, "_repcheck", None) or {"running": False, "total": 0, "rows": []})

    async def api_mesh2_repcheck_start(self, request: web.Request) -> web.Response:
        """Repeater check (wadamesh's Rep Check idea): a trace to each
        MeshCore repeater heard in the last 3 days, one after another, each
        under the airtime budget. Up to 12. Optional {nodes: [...]}."""
        from .. import meshnodes, meshtx
        try:
            data = await request.json()
        except Exception:
            data = {}
        if meshlog.MANAGER is None:
            return json_response({"error": "The mesh log is not running"}, status=503)
        if (getattr(self, "_repcheck", None) or {}).get("running"):
            return json_response({"error": "A repeater check is already running"}, status=429)
        cut = (datetime.now() - timedelta(days=3)).isoformat()
        reps = [r for r in meshnodes.BOOK.rows(meshlog.NETWORK_MESHCORE)
                if r.get("role") == "repeater" and r.get("public_key") and (r.get("last_seen") or "") >= cut]
        want = data.get("nodes") if isinstance(data, dict) else None
        if isinstance(want, list) and want:
            reps = [r for r in reps if r.get("node") in {str(x) for x in want}]
        reps.sort(key=lambda r: r.get("last_seen") or "", reverse=True)
        reps = reps[:12]
        if not reps:
            return json_response({"error": "No MeshCore repeater heard in the last 3 days"}, status=404)
        state = self._repcheck = {"running": True, "started": time.time(), "total": len(reps), "rows": []}
        cfg = await db.get_mesh_config()
        radio = meshtx.radio_settings(cfg).get(meshlog.NETWORK_MESHCORE)
        ms = 2 * meshtx.airtime_ms(40, radio) if radio else 1000
        if not hasattr(self, "_tx_budget"):
            self._tx_budget = meshtx.TxBudget(10.0)

        async def run():
            try:
                for r in reps:
                    row = {"node": r["node"], "name": r.get("name"), "ok": False}
                    for _ in range(60):
                        if not self._tx_budget.check(ms) and not getattr(self, "_mesh2_asking", False):
                            break
                        await asyncio.sleep(2)
                    else:
                        row["error"] = "the airtime budget did not allow it"
                        state["rows"].append(row)
                        continue
                    self._mesh2_asking = True
                    self._tx_budget.spend(ms)
                    t0 = time.monotonic()
                    try:
                        a = await meshlog.MANAGER.ask(meshlog.NETWORK_MESHCORE, r["node"], "trace",
                                                      r.get("role") or "", r.get("public_key") or "")
                        path, plan = a.get("path") or [], a.get("plan") or []
                        way = (len(plan) - 1) // 2
                        row.update(ok=True, rtt_ms=round((time.monotonic() - t0) * 1000), hops=way + 1,
                                   at_target=path[way].get("snr") if len(path) > way else None,
                                   back_here=path[-1].get("snr") if path else None, path=path)
                    except Exception as e:
                        row["error"] = str(e) or type(e).__name__
                    finally:
                        self._mesh2_asking = False
                    state["rows"].append(row)
            finally:
                state["running"] = False

        asyncio.create_task(run())
        return json_response({"ok": True, "total": len(reps)})

    async def api_mesh2_ask(self, request: web.Request) -> web.Response:
        """Ask one node through the own node: {network, node, what}. what is
        trace, position or telemetry (Meshtastic) or status, telemetry or
        trace (MeshCore). Sends one short request, under the airtime budget."""
        from .. import meshnodes, meshtx
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        network, node, what = data.get("network"), str(data.get("node") or "")[:80], data.get("what")
        allowed = {meshlog.NETWORK_MESHTASTIC: ("trace", "position", "telemetry"),
                   meshlog.NETWORK_MESHCORE: ("status", "telemetry", "trace")}
        if what not in allowed.get(network, ()) or not node:
            return json_response({"error": "Unknown question"}, status=400)
        if meshlog.MANAGER is None:
            return json_response({"error": "The mesh log is not running"}, status=503)
        row = meshnodes.BOOK.nodes.get((network, node)) or {}
        if getattr(self, "_mesh2_asking", False):
            return json_response({"error": "Another question is still waiting for its answer"}, status=429)
        cfg = await db.get_mesh_config()
        radio = meshtx.radio_settings(cfg).get(network)
        ms = 2 * meshtx.airtime_ms(60, radio) if radio else 1000
        if not hasattr(self, "_tx_budget"):
            self._tx_budget = meshtx.TxBudget(10.0)
        why = self._tx_budget.check(ms)
        if why:
            return json_response({"error": why}, status=429)
        self._mesh2_asking = True
        self._tx_budget.spend(ms)
        try:
            answer = await meshlog.MANAGER.ask(network, node, what, row.get("role") or "", row.get("public_key") or "")
        except Exception as e:
            return json_response({"error": str(e) or type(e).__name__}, status=502)
        finally:
            self._mesh2_asking = False
        return json_response({"ok": True, "answer": answer})

    async def ears_page(self, request: web.Request) -> web.Response:
        return web.Response(text=EARS_PAGE, content_type="text/html")

    async def api_ears_report(self, request: web.Request) -> web.Response:
        from .. import earsreport
        try:
            hours = min(max(int(request.query.get("hours", 24)), 1), 24 * 30)
        except ValueError:
            hours = 24
        since = (datetime.now() - timedelta(hours=hours)).isoformat(timespec="seconds")
        hide_apple = request.query.get("hide_apple") == "1"
        ear_rows = await db.list_ears()
        report = earsreport.build(await db.get_ears_report(since, hide_apple), ear_rows,
                                  await self._local_rssi_offset(), hide_apple=hide_apple)
        for e in report["ears"]:
            e["wifi_rssi"] = ears.HUB.ear_status(e["id"]).get("wifi_rssi")
        report["hours"] = hours
        return json_response(report)

    async def _mesh_here(self):
        from .. import meshradar
        set_pos = meshradar.parse_position(await db.get_raw_setting("mesh_radar_position"))
        if set_pos:
            return (set_pos[0], set_pos[1], "set on the Mesh page")
        return meshlog.MANAGER.own_position() if meshlog.MANAGER is not None else None

    async def _mesh_favorites(self) -> set:
        try:
            value = json.loads(await db.get_raw_setting("mesh_favorites") or "[]")
            return {str(x) for x in value if isinstance(x, str)} if isinstance(value, list) else set()
        except ValueError:
            return set()

    async def api_mesh2(self, request: web.Request) -> web.Response:
        """Mesh 2: nodes, links, routes, hops, solar nodes and stats."""
        from .. import meshmap, meshnodes
        rows = meshnodes.BOOK.rows()
        out = meshmap.build(await self._mesh_here(), rows, await db.get_mesh_links(),
                            await db.get_mesh_messages(meshlog.NETWORK_MESHCORE, None, None, 120),
                            await db.get_mesh_telemetry(datetime.now() - timedelta(days=7)),
                            await self._mesh_favorites(),
                            positions=await db.get_mesh_positions(datetime.now() - timedelta(days=7)))
        out["own_name"] = await self._mesh_own_name()
        out["alerts"] = {k: (await db.get_raw_setting(f"mesh_alert_{k}")) == "1" for k in ("new", "back", "msg")}
        return json_response(out)

    async def api_mesh2_node(self, request: web.Request) -> web.Response:
        """One node's telemetry over 7 days and when it is heard (?network=&node=)."""
        from .. import meshmap
        network, node = request.query.get("network", ""), request.query.get("node", "")
        if network not in (meshlog.NETWORK_MESHTASTIC, meshlog.NETWORK_MESHCORE) or not node or len(node) > 80:
            raise web.HTTPBadRequest(text="network and node expected")
        rows = await db.get_mesh_telemetry(datetime.now() - timedelta(days=7))
        hours = await db.get_mesh_hours(datetime.now() - timedelta(days=7), network, node)
        return json_response({"history": meshmap.node_history(rows, network, node), "hours": meshmap.node_hours(hours)})

    async def api_mesh2_favorite(self, request: web.Request) -> web.Response:
        """Star or unstar a node: {"key": "network|node", "on": true}."""
        try:
            body = await request.json()
        except Exception:
            raise web.HTTPBadRequest(text="JSON body expected")
        key = str(body.get("key") or "")
        if "|" not in key or len(key) > 100:
            raise web.HTTPBadRequest(text="key expected")
        favs = await self._mesh_favorites()
        (favs.add if body.get("on") else favs.discard)(key)
        await db.set_setting("mesh_favorites", json.dumps(sorted(favs)[:500]))
        return json_response({"ok": True, "favorites": sorted(favs)})

    async def api_mesh2_alerts(self, request: web.Request) -> web.Response:
        """Mesh alerts (ntfy): {"new": bool, "back": bool, "msg": bool}."""
        if request.method == "POST":
            try:
                body = await request.json()
            except Exception:
                raise web.HTTPBadRequest(text="JSON body expected")
            for k in ("new", "back", "msg"):
                if k in body:
                    await db.set_setting(f"mesh_alert_{k}", "1" if body[k] else "0")
        return json_response({k: (await db.get_raw_setting(f"mesh_alert_{k}")) == "1" for k in ("new", "back", "msg")})

    async def mesh2_feed(self, request: web.Request) -> web.Response:
        """RSS 2.0: new mesh nodes and public messages (needs a login, like
        every page)."""
        from email.utils import format_datetime
        from xml.sax.saxutils import escape
        from .. import meshmap, meshnodes
        items = meshmap.feed(meshnodes.BOOK.rows(), await db.get_mesh_messages(None, None, None, 50))
        def rfc822(ts):
            try:
                return format_datetime(datetime.fromisoformat(str(ts)).astimezone())
            except (TypeError, ValueError):
                return ""
        base = f"{request.scheme}://{request.host}"
        body = "".join(
            f"<item><title>{escape(i['title'])}</title><description>{escape(i['text'])}</description>"
            f"<link>{escape(base)}/mesh</link><guid isPermaLink=\"false\">{escape(i['guid'])}</guid>"
            f"<pubDate>{rfc822(i['ts'])}</pubDate></item>" for i in items)
        xml = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>BlueWatch mesh</title>'
               f"<link>{escape(base)}/mesh</link><description>New mesh nodes and public channel messages</description>"
               f"{body}</channel></rss>")
        return web.Response(text=xml, content_type="application/rss+xml")

    async def api_mesh_messages(self, request: web.Request) -> web.Response:
        """Mesh log rows, newest first (?network=meshtastic|meshcore, ?q=text,
        ?before=<id> for the next page), plus 24 h counts and link status."""
        network = request.query.get("network") or None
        if network not in (None, meshlog.NETWORK_MESHTASTIC, meshlog.NETWORK_MESHCORE):
            network = None
        try:
            before = int(request.query.get("before", "0")) or None
        except ValueError:
            before = None
        query = (request.query.get("q") or "").strip()[:100] or None
        rows = await db.get_mesh_messages(network, query, before, 200)
        counts = await db.get_mesh_counts(datetime.now() - timedelta(hours=24))
        return json_response({"messages": rows, "counts": counts, "status": dict(meshlog.STATUS)})

    async def api_mesh_nodes(self, request: web.Request) -> web.Response:
        """Mesh nodes heard by a LoRa sniffer (meshnodes.py), newest first
        (?network=meshtastic|meshcore)."""
        from .. import meshnodes
        network = request.query.get("network") or None
        if network not in (None, meshlog.NETWORK_MESHTASTIC, meshlog.NETWORK_MESHCORE):
            network = None
        rows = meshnodes.BOOK.rows(network)
        return json_response({"nodes": rows[:2000], "total": len(rows)})

    async def api_get_mesh_settings(self, request: web.Request) -> web.Response:
        out = await db.get_mesh_settings()
        # The keys stay on the server: the browser gets "(saved)" instead.
        out["private"] = [f"{'mt' if e.get('network') == meshlog.NETWORK_MESHTASTIC else 'mc'} {e.get('name')} (saved)"
                          for e in out.get("private") or []]
        return json_response(out)

    @staticmethod
    def _private_channels(lines, saved: list) -> list:
        """Mesh settings: one private channel per line, "mc|mt name key";
        key "(saved)" keeps the stored one. Raises ValueError on a bad line."""
        from .. import lorasniff
        if isinstance(lines, str):
            lines = lines.splitlines()
        out = []
        for line in lines or []:
            line = str(line).strip()
            if not line:
                continue
            if line.endswith(" (saved)"):
                line = line[:-len(" (saved)")] + " \0"
            parts = line.split()
            if len(parts) < 3 or parts[0].lower() not in ("mc", "mt", "meshcore", "meshtastic"):
                raise ValueError(f"Private channel: write \"mc|mt name key\", not: {line[:60]}")
            net = meshlog.NETWORK_MESHTASTIC if parts[0].lower() in ("mt", "meshtastic") else meshlog.NETWORK_MESHCORE
            name, key = " ".join(parts[1:-1])[:40], parts[-1]
            if key == "\0":
                old = next((e for e in saved if e.get("network") == net and e.get("name") == name), None)
                if old is None:
                    raise ValueError(f"Private channel {name}: no saved key, type it in")
                key = str(old.get("key") or "")
            lorasniff.parse_channel_key(key, (16, 32) if net == meshlog.NETWORK_MESHTASTIC else (16,))
            out.append({"network": net, "name": name, "key": key})
        return out

    async def api_set_mesh_settings(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            sniffers = data.get("sniffers") or []
            if isinstance(sniffers, str):
                sniffers = sniffers.splitlines()
            hashtags = data.get("hashtags") or []
            if isinstance(hashtags, str):
                hashtags = hashtags.replace(",", " ").split()
            for value in [str(data.get("meshtastic") or ""), str(data.get("meshcore") or "")] + [str(x) for x in sniffers]:
                value = value.strip()
                if value and meshlog.parse_target(value, 1) is None:
                    return json_response({"error": f"Not a serial port or tcp:host[:port]: {value}"}, status=400)
            private = None
            if "private" in data:
                saved = (await db.get_mesh_settings()).get("private") or []
                private = self._private_channels(data.get("private"), saved)
            await db.set_mesh_settings(str(data.get("meshtastic") or ""), str(data.get("meshcore") or ""),
                                       int(data.get("keep_days", db.MESH_KEEP_DAYS_DEFAULT)),
                                       sniffers, hashtags, private)
            return json_response({"status": "ok"})
        except (ValueError, TypeError) as e:
            return json_response({"error": str(e)}, status=400)

    async def api_get_mesh_config(self, request: web.Request) -> web.Response:
        from .. import meshtx
        cfg = await db.get_mesh_config()
        radios = {k: vars(v) for k, v in meshtx.radio_settings(cfg).items()}
        out = {k: v for k, v in cfg.items() if k != "tx_key"}
        out["tx_key_set"] = bool(cfg.get("tx_key"))
        out["node_id_text"] = f"!{int(cfg['node_id']):08x}"
        return json_response({"config": out, "radios": radios,
                              "regions": [{"id": k, "label": v} for k, v in (("EU", "Europe (868 MHz)"), ("US", "USA / Canada (915 MHz)"),
                                                                              ("ANZ", "Australia / New Zealand"), ("OTHER", "Rest of the world: own frequencies"))],
                              "presets": list(meshtx.MESHTASTIC_PRESETS)})

    async def api_set_mesh_config(self, request: web.Request) -> web.Response:
        from .. import meshtx
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        cfg = await db.get_mesh_config()
        if data.get("region") in meshtx.REGIONS:
            cfg["region"] = data["region"]
        if data.get("meshtastic_preset") in meshtx.MESHTASTIC_PRESETS:
            cfg["meshtastic_preset"] = data["meshtastic_preset"]
        for key, n in (("node_name", 30), ("short_name", 4), ("meshtastic_channel", 11)):
            if isinstance(data.get(key), str) and data[key].strip():
                cfg[key] = data[key].strip()[:n]
        if isinstance(data.get("tx_key"), str):
            cfg["tx_key"] = data["tx_key"].strip()[:40]
        for net in ("meshtastic", "meshcore"):
            c = data.get(f"custom_{net}")
            if isinstance(c, dict):
                try:
                    cfg[f"custom_{net}"] = {"freq": float(c["freq"]), "bw": float(c["bw"]), "sf": int(c["sf"]), "cr": int(c["cr"])}
                except (KeyError, TypeError, ValueError):
                    return json_response({"error": f"Fill in frequency, bandwidth, SF and CR for {net}"}, status=400)
        await db.set_mesh_config(cfg)
        # The MeshCore node takes the same name (a setting on the node; the
        # mesh hears it with the node's next advert).
        node = meshlog.MANAGER.meshcore_node() if meshlog.MANAGER is not None else None
        if node is not None and cfg.get("node_name") and node.node_name != cfg["node_name"]:
            try:
                await node.set_name(cfg["node_name"])
                meshlog.MANAGER.refresh_status(meshlog.NETWORK_MESHCORE)
            except Exception as e:
                logger.warning(f"Mesh: could not rename the MeshCore node: {e}")
        return await self.api_get_mesh_config(request)

    async def api_mesh_advert(self, request: web.Request) -> web.Response:
        """One advert from the operator's MeshCore node (its name and key),
        under the same airtime budget as replies."""
        from .. import meshtx
        node = meshlog.MANAGER.meshcore_node() if meshlog.MANAGER is not None else None
        if node is None:
            return json_response({"error": "No MeshCore node connected"}, status=503)
        cfg = await db.get_mesh_config()
        radio = meshtx.radio_settings(cfg).get(meshlog.NETWORK_MESHCORE)
        ms = meshtx.airtime_ms(140, radio) if radio else 1000
        if not hasattr(self, "_tx_budget"):
            self._tx_budget = meshtx.TxBudget(10.0)
        why = self._tx_budget.check(ms)
        if why:
            return json_response({"error": why}, status=429)
        try:
            via = await node.advert(flood=True)
        except Exception as e:
            return json_response({"error": str(e)}, status=502)
        self._tx_budget.spend(ms)
        return json_response({"ok": True, "via": via, "name": node.node_name})

    async def api_mesh_send(self, request: web.Request) -> web.Response:
        """The only transmit in BlueWatch: a short reply on a public mesh
        channel (meshtx.py), through the operator's LoRa board or node."""
        from .. import meshtx
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "Invalid JSON"}, status=400)
        network = data.get("network")
        text = " ".join(str(data.get("text") or "").split())
        channel = str(data.get("channel") or "").strip()[:30]
        if network not in (meshlog.NETWORK_MESHTASTIC, meshlog.NETWORK_MESHCORE) or not text:
            return json_response({"error": "Choose Meshtastic or MeshCore and write a message"}, status=400)
        if len(text.encode("utf-8")) > meshtx.MAX_TEXT[network]:
            return json_response({"error": f"At most {meshtx.MAX_TEXT[network]} bytes"}, status=400)
        if meshlog.MANAGER is None:
            return json_response({"error": "The mesh log is not running"}, status=503)
        cfg = await db.get_mesh_config()
        radio = meshtx.radio_settings(cfg).get(network)
        ms = meshtx.airtime_ms(len(text) + 40, radio) if radio else 1000
        if not hasattr(self, "_tx_budget"):
            self._tx_budget = meshtx.TxBudget(10.0)
        why = self._tx_budget.check(ms)
        if why:
            return json_response({"error": why}, status=429)
        try:
            via = await meshlog.MANAGER.send(network, channel, text, cfg)
        except Exception as e:
            return json_response({"error": str(e)}, status=502)
        self._tx_budget.spend(ms)
        try:
            node_name = (cfg.get("node_name") or "BlueWatch").strip()[:30]
            sent = meshlog.MeshMessage(
                network=network, channel=channel or ("LongFast" if network == meshlog.NETWORK_MESHTASTIC else "Public"),
                channel_idx=-1, text=text, sender_id=f"!{int(cfg['node_id']):08x}" if network == meshlog.NETWORK_MESHTASTIC else None,
                sender_name=node_name + " (sent)")
            meshlog.MANAGER.note_sent(sent, await db.add_mesh_message(sent), node_name)
        except Exception as e:
            logger.debug(f"Could not log the sent message: {e}")
        return json_response({"ok": True, "via": via})

    async def crowd_page(self, request: web.Request) -> web.Response:
        return web.Response(text=CROWD_PAGE, content_type="text/html")

    async def api_crowd(self, request: web.Request) -> web.Response:
        """Crowd page data for one bucket length (?minutes=1|5|10): the last
        bucket's worth live, the stored buckets for the range, and what is
        usual for each time of day (median of the 7 days before today)."""
        days = 7 if request.query.get("range") == "7d" else 1
        try:
            minutes = int(request.query.get("minutes", crowd.DEFAULT_BUCKET))
        except ValueError:
            minutes = crowd.DEFAULT_BUCKET
        if minutes not in crowd.BUCKET_CHOICES:
            minutes = crowd.DEFAULT_BUCKET
        now = datetime.now()
        step = timedelta(minutes=minutes)
        live = crowd.estimate(await db.get_crowd_rows(now - step, now + timedelta(seconds=1)))
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        rows = await db.get_crowd_buckets(minutes, min(now - timedelta(days=days), midnight - timedelta(days=7)))
        today_from = midnight.isoformat(timespec="minutes")
        by_time: dict[str, list[int]] = {}
        for r in rows:
            if r["bucket"] < today_from:
                by_time.setdefault(r["bucket"][11:16], []).append(r["people"])
        usual = {t: sorted(v)[len(v) // 2] for t, v in by_time.items() if len(v) >= 2}
        since = (now - timedelta(days=days)).isoformat(timespec="minutes")
        series = [r for r in rows if r["bucket"] >= since]
        if days == 7 and minutes == 1:
            # A week of minutes is more points than a chart can show; keep
            # each 5-minute stretch's highest minute, so peaks survive.
            peaks: dict[str, dict] = {}
            for r in series:
                key = r["bucket"][:15] + str(int(r["bucket"][15]) // 5 * 5)
                if key not in peaks or r["people"] > peaks[key]["people"]:
                    peaks[key] = dict(r, bucket=key)
            series = list(peaks.values())
        today = [r["people"] for r in rows if r["bucket"] >= today_from]
        slot_start = now.replace(minute=now.minute - now.minute % minutes, second=0, microsecond=0)
        slot = slot_start.strftime("%H:%M")
        # The usual line as instants: slots are server-local times of day,
        # which a browser in another timezone cannot line up by itself.
        # A week of 1-minute slots is drawn as 5-minute peaks, so 5 minutes
        # is fine enough there.
        usual_series = []
        usual_step = step if days == 1 else max(step, timedelta(minutes=5))
        t = slot_start - timedelta(days=days)
        t = t.replace(minute=t.minute - t.minute % (usual_step.seconds // 60))
        while t <= slot_start:
            u = usual.get(t.strftime("%H:%M"))
            if u is not None:
                usual_series.append({"t": t.isoformat(timespec="minutes"), "v": u})
            t += usual_step
        return json_response({
            "now": live,
            "usual_now": usual.get(slot),
            "peak_today": max(today) if today else None,
            "series": series,
            "usual": usual,
            "usual_series": usual_series,
            "range": "7d" if days == 7 else "24h",
            "rssi_floor": crowd.RSSI_FLOOR,
            "bucket_minutes": minutes,
            "bucket_choices": list(crowd.BUCKET_CHOICES),
        })

    async def rf_page(self, request: web.Request) -> web.Response:
        """Serve the temporary /rf raw sub-GHz firehose view."""
        return web.Response(text=RF_PAGE, content_type="text/html")

    async def api_rf_band(self, request: web.Request) -> web.Response:
        """Band monitor for the /rf page: noise floor, normal level and
        decodes per hopped frequency, 24 h of 5-minute buckets, and the
        periods a band looked jammed."""
        snap = rfband.BAND.snapshot(datetime.now())
        try:
            snap["events"] = await db.get_rf_band_events(30)
        except Exception:
            pass  # keep the in-memory list
        return json_response(snap)

    async def api_mesh_radar(self, request: web.Request) -> web.Response:
        """Nodes with a position, by distance and bearing from here."""
        from .. import meshnodes, meshradar
        set_pos = meshradar.parse_position(await db.get_raw_setting("mesh_radar_position"))
        here = (set_pos[0], set_pos[1], "set on this page") if set_pos else (
            meshlog.MANAGER.own_position() if meshlog.MANAGER is not None else None)
        out = meshradar.radar(here, meshnodes.BOOK.rows())
        out["position_text"] = f"{set_pos[0]}, {set_pos[1]}" if set_pos else ""
        out["own_name"] = await self._mesh_own_name()
        return json_response(out)

    async def _mesh_own_name(self) -> Optional[str]:
        node = meshlog.MANAGER.meshcore_node() if meshlog.MANAGER is not None else None
        if node is not None and node.node_name:
            return node.node_name
        try:
            return (await db.get_mesh_config()).get("node_name") or None
        except Exception:
            return None

    async def api_mesh_radar_position(self, request: web.Request) -> web.Response:
        """Set (or clear, with an empty text) the radar's own position."""
        from .. import meshradar
        try:
            body = await request.json()
        except Exception:
            raise web.HTTPBadRequest(text="JSON body expected")
        text = str(body.get("position") or "").strip()
        if text and meshradar.parse_position(text) is None:
            return json_response({"ok": False, "error": "Write it as latitude, longitude, for example 69.6492, 18.9553"}, status=400)
        await db.set_setting("mesh_radar_position", text)
        return json_response({"ok": True})

    async def api_mesh_day(self, request: web.Request) -> web.Response:
        """The Mesh page's day ring: messages, companions, repeaters and other
        nodes heard and packets, by hour for 24 h, with the 7 days before.
        back: 0 to 6, whole days back (the archive arrows in the ring)."""
        from .. import meshactivity, meshnodes
        try:
            back = min(max(int(request.query.get("back", 0)), 0), 6)
        except ValueError:
            back = 0
        now = datetime.now() - timedelta(days=back)
        activity = await db.get_mesh_activity(now - timedelta(days=8))
        return json_response(meshactivity.day(activity, meshnodes.BOOK.rows(), now))

    async def api_rf_day(self, request: web.Request) -> web.Response:
        """The RF day ring: last 24 h by hour and category, the 7 days before,
        car passes and remote presses at their minute, cars that come back."""
        now = datetime.now()
        rows = await db.get_rf_hits(now - timedelta(days=rfactivity.KEEP_DAYS))
        return json_response(rfactivity.day(rows, now))

    async def api_rf_stations(self, request: web.Request) -> web.Response:
        """Weather stations heard in the last 7 days, newest first, with the
        latest value of each reading and 24 h min/max for the RF log page."""
        now = datetime.now()
        rows = await db.get_rf_readings(now - timedelta(days=7))
        stations = rfstations.summarize(rows, now)
        names = await db.get_device_note_titles([s["key"] for s in stations]) if stations else {}
        for s in stations:
            s["name"] = names.get(s["key"])
        return json_response({"stations": stations})

    async def api_rf_station(self, request: web.Request) -> web.Response:
        """One station's readings for the last 7 days (5-minute buckets)."""
        key = request.query.get("key", "")
        if not key.startswith("RF:"):
            raise web.HTTPBadRequest(text="key must be an RF device key")
        now = datetime.now()
        rows = await db.get_rf_readings(now - timedelta(days=7), key)
        return json_response({
            "key": key, "now": now,
            "readings": [{"ts": r["ts"], "rssi": r["rssi"], **{k: v for k, v in r["values"].items() if k != "channel"}}
                         for r in rows],
        })

    async def api_rf_log(self, request: web.Request) -> web.Response:
        """Raw, un-deduplicated rtl_433 events for the /rf page -- every
        decode logged, independent of the devices table."""
        limit = int(request.query.get("limit", "200"))
        limit = max(1, min(limit, 1000))
        events = await db.get_rf_log(limit=limit)
        return json_response(events)

    async def api_radar(self, request: web.Request) -> web.Response:
        """Compact device list for the radar: what was seen within the window,
        with latest RSSI, type and how long ago."""
        try:
            window = int(request.query.get("window", "300"))
        except ValueError:
            window = 300
        settings = await db.get_settings()
        alert_types = set(settings.type_alert_types or [])
        now = datetime.now()
        out = []
        for r in await db.get_radar_devices(window):
            try:
                age = (now - datetime.fromisoformat(r["last_seen"])).total_seconds()
            except (TypeError, ValueError):
                age = window
            device_type = r["type"] or "unknown"
            out.append({
                "mac": r["mac"],
                "name": r["friendly_name"],
                "vendor": r["vendor"],
                "type": device_type,
                "type_label": get_type_label(device_type),
                "watched": bool(r["watched"]),
                "grouped": r["group_id"] is not None,
                "alert": device_type in alert_types,
                "rssi": r["rssi"],
                "age": round(max(age, 0)),
                "sightings": r["total_sightings"],
                "lan": r["bt_type"] == "lan",
                "rf": r["bt_type"] == "rf",
                "wifi": r["bt_type"] == "wifi",
                "random": is_randomized_mac(r["mac"]),
            })
        return json_response({"window": window, "devices": out})

    async def api_display(self, request: web.Request) -> web.Response:
        """Very compact device list for small displays (e.g. an ESP32 screen).

        Same filters as the dashboard (hide_classified, hide_grouped,
        hide_nameless), newest first, at most `limit` rows (default 100).
        Short keys keep the response small enough for a microcontroller.

        `active_within` (seconds) restricts this to devices seen within that
        window -- a small board is a "what's around right now" glance, not
        a browsable archive of everything ever seen, so the display sends
        one (see LIST_WINDOW_SECONDS in its config.h). Omitted, this shows
        the full history, same as before. A short window also includes
        randomized addresses (there's often nothing else nearby to show),
        the same rule the dashboard's own "Seen within"/live view uses."""
        def _flag(name: str) -> bool:
            return request.query.get(name) == "1"

        try:
            limit = max(1, min(int(request.query.get("limit", "100")), 100))
        except ValueError:
            limit = 100
        active_within_seconds = None
        raw_active_within = request.query.get("active_within")
        if raw_active_within:
            try:
                active_within_seconds = max(1, int(raw_active_within))
            except ValueError:
                pass
        exclude_randomized = not active_within_seconds or active_within_seconds > 3600
        devices, total = await db.get_devices_page(
            page=1,
            page_size=limit,
            include_ignored=True,
            device_filter="all",
            sort_column="last_seen",
            sort_direction="desc",
            exclude_randomized=exclude_randomized,
            active_within_seconds=active_within_seconds,
            hide_classified=_flag("hide_classified"),
            hide_grouped=_flag("hide_grouped"),
            hide_nameless=_flag("hide_nameless"),
            hide_apple=_flag("hide_apple"),
        )
        settings = await db.get_settings()
        alert_types = set(settings.type_alert_types or [])
        now = datetime.now()
        rows = []
        for d in devices:
            device_type = d.device_type or d.auto_type or "unknown"
            age = int((now - d.last_seen).total_seconds()) if d.last_seen else 0
            rows.append({
                "m": d.mac,
                "n": (d.friendly_name or d.vendor or d.mac)[:28],
                "t": device_type,
                "r": d.last_rssi,
                "a": max(age, 0),
                "w": 1 if d.watched else 0,
                "l": 1 if device_type in alert_types else 0,
            })
        return web.json_response({"total": total, "d": rows})

    async def api_display_radar(self, request: web.Request) -> web.Response:
        """Radar dots for small displays: MAC (the display derives the angle from
        it, like the web radar), type, latest RSSI, age and alert flag.

        get_radar_devices() has no SQL-level filters of its own (unlike
        get_devices_page(), which the other display/dashboard endpoints go
        through), so hide_classified/hide_grouped/hide_nameless/hide_apple
        are applied here in Python instead -- same meaning as everywhere
        else: hide_classified keeps only devices with no known type,
        hide_apple matches by vendor or identifier (no manufacturer_data
        here to check, unlike the dashboard's own version of this filter)."""
        try:
            window = max(30, min(int(request.query.get("window", "300")), 3600))
        except ValueError:
            window = 300
        hide_classified = request.query.get("hide_classified") == "1"
        hide_grouped = request.query.get("hide_grouped") == "1"
        hide_nameless = request.query.get("hide_nameless") == "1"
        hide_apple = request.query.get("hide_apple") == "1"
        settings = await db.get_settings()
        alert_types = set(settings.type_alert_types or [])
        now = datetime.now()
        rows = []
        for r in await db.get_radar_devices(window):
            if r["rssi"] is None or r["bt_type"] in ("lan", "rf", "wifi"):
                continue
            device_type = r["type"] or "unknown"
            if hide_classified and device_type != "unknown":
                continue
            if hide_grouped and r["group_id"] is not None:
                continue
            if hide_nameless and device_type == "unknown" and not r["friendly_name"] and not r["vendor"] and not r["watched"] and r["group_id"] is None:
                continue
            if hide_apple and not r["watched"] and r["group_id"] is None:
                if (r["vendor"] or "").startswith("Apple") or (r["friendly_name"] or "").startswith("Apple"):
                    continue
            try:
                age = (now - datetime.fromisoformat(r["last_seen"])).total_seconds()
            except (TypeError, ValueError):
                age = window
            rows.append({
                "m": r["mac"],
                "n": (r["friendly_name"] or r["vendor"] or "")[:16],
                "t": device_type,
                "r": r["rssi"],
                "a": round(max(age, 0)),
                "l": 1 if device_type in alert_types else 0,
                "w": 1 if r["watched"] else 0,
            })
            if len(rows) >= 150:
                break
        return web.json_response({"d": rows})

    async def api_display_device(self, request: web.Request) -> web.Response:
        """Compact device details for small displays: the fields of the
        Device Details card plus the Live Signal (last 15 min) and Signal
        History (7 days) graphs, already reduced to a few dozen points."""
        mac = request.query.get("mac", "")
        device = await db.get_device(mac)
        if not device:
            return web.json_response({"error": "not found"}, status=404)
        now = datetime.now()

        def _bucketed(samples, start, seconds, count):
            """samples: [(datetime, rssi)] -> per bucket [min, max] (0 = no data)."""
            out = [[0, 0] for _ in range(count)]
            span = seconds / count
            for ts, rssi in samples:
                i = int((ts - start).total_seconds() // span)
                if 0 <= i < count:
                    lo, hi = out[i]
                    out[i] = [rssi if lo == 0 else min(lo, rssi), rssi if hi == 0 else max(hi, rssi)]
            return out

        def _parse(rows):
            parsed = []
            for r in rows:
                try:
                    parsed.append((datetime.fromisoformat(r["timestamp"]), int(r["rssi"])))
                except (KeyError, TypeError, ValueError):
                    continue
            return parsed

        recent = _parse(await db.get_recent_sightings(mac, 15))
        history = _parse(await db.get_rssi_history(mac, 7))
        live = [round((lo + hi) / 2) for lo, hi in _bucketed(recent, now - timedelta(minutes=15), 900, 60)]
        # Like the web chart, the history is spread by sample, not by clock time,
        # so a device seen only a few times still gets a readable graph.
        hist = []
        if history:
            groups = min(80, len(history))
            for g in range(groups):
                chunk = [r for _, r in history[g * len(history) // groups:(g + 1) * len(history) // groups]]
                hist.append([min(chunk), max(chunk)])
        current = (recent or history or [(None, None)])[-1][1]

        groups = {g.id: g.name for g in await db.get_groups()}
        device_type = device.device_type or device.auto_type or "unknown"

        def _fmt(ts):
            return ts.strftime("%d.%m %H:%M") if ts else ""

        return web.json_response({
            "m": device.mac,
            "n": device.friendly_name or "",
            "v": device.vendor or "",
            "ty": get_type_label(device_type),
            "g": groups.get(device.group_id, "") if device.group_id else "",
            "nt": (device.notes or "")[:80],
            "fs": _fmt(device.first_seen),
            "ls": _fmt(device.last_seen),
            "sg": device.total_sightings,
            "rs": current,
            "px": db.rssi_to_proximity_zone(current) if current else "unknown",
            "w": 1 if device.watched else 0,
            "live": live,
            "hist": hist,
        })

    async def api_stats_overview(self, request: web.Request) -> web.Response:
        """Graph data for the statistics section (cached for a few minutes)."""
        return json_response(await db.get_stats_overview(stale_ok=True))

    async def api_live_stats(self, request: web.Request) -> web.Response:
        """Stats for the "nearby now" live view."""
        window = 60
        raw_window = request.query.get("window")
        if raw_window:
            try:
                window = max(1, int(raw_window))
            except ValueError:
                pass
        stats = await db.get_live_stats(window)
        return json_response(stats)

    async def api_device_day(self, request: web.Request) -> web.Response:
        """Device Details' 24 h ring: per hour of the day, the days this
        device was around in the last 30 and its signal (db.get_device_day_profile)."""
        return json_response(await db.get_device_day_profile(request.match_info["mac"]))

    async def api_dayring(self, request: web.Request) -> web.Response:
        """The dashboard's 24 h ring (2.0): per-hour devices, usual, new and
        people today, the most-seen devices' hours, and today's alerts."""
        live = await db.get_live_stats(300)
        most = live.get("most_seen", [])[:5]
        ring = await db.get_day_ring([m["mac"] for m in most])
        ring["most_seen"] = [{
            "mac": m["mac"], "name": m.get("friendly_name") or m.get("vendor") or m["mac"],
            "sightings": m.get("total_sightings"), "hours": ring["presence"].get(m["mac"], [False] * 24),
        } for m in most]
        del ring["presence"]
        for a in ring["alerts"]:
            t = a.get("device_type") or "unknown"
            a["icon"] = get_type_icon(t).strip("[]")
            a["label"] = get_type_label(t) if a.get("reason") != "watched" else "Watched"
            a["name"] = a.get("friendly_name") or a.get("vendor") or a["mac"]
        return json_response(ring)

    # ========================================================================
    # Settings API
    # ========================================================================

    async def api_get_settings(self, request: web.Request) -> web.Response:
        """Get all settings."""
        settings = await db.get_settings()
        return json_response({
            "ntfy_topic": settings.ntfy_topic or "",
            "ntfy_enabled": settings.ntfy_enabled,
            "ntfy_server": settings.ntfy_server or "",
            "ntfy_server_default": NTFY_SERVER,
            # The token itself never leaves the server, only whether one is set.
            "ntfy_token_set": bool(settings.ntfy_token),
            "notify_new_device": settings.notify_new_device,
            "type_alert_types": list(settings.type_alert_types),
            "new_device_threshold_minutes": settings.new_device_threshold_minutes,
            "notify_watched_return": settings.notify_watched_return,
            "notify_watched_leave": settings.notify_watched_leave,
            "notify_watched_approach": settings.notify_watched_approach,
            "watched_absence_minutes": settings.watched_absence_minutes,
            "watched_return_minutes": settings.watched_return_minutes,
            "heartbeat_url": settings.heartbeat_url or "",
            "heartbeat_interval": settings.heartbeat_interval,
            "prune_days": settings.prune_days,
            "prune_min_sightings": settings.prune_min_sightings,
            "device_retention_days": settings.device_retention_days,
            "web_port": settings.web_port or "",
            "ble_spam_alert_enabled": settings.ble_spam_alert_enabled,
            "ble_spam_threshold": settings.ble_spam_threshold,
            "ble_spam_window_seconds": settings.ble_spam_window_seconds,
            "tracker_follow_alert_enabled": settings.tracker_follow_alert_enabled,
            "drone_alert_enabled": settings.drone_alert_enabled,
            "min_alert_confidence": settings.min_alert_confidence,
            "watch_names": settings.watch_names,
            "tracker_follow_min_sightings": settings.tracker_follow_min_sightings,
            "tracker_follow_min_minutes": settings.tracker_follow_min_minutes,
            "tracker_follow_max_gap_minutes": settings.tracker_follow_max_gap_minutes,
            "trusted_ssids": settings.trusted_ssids,
            "trusted_learn_days": settings.trusted_learn_days,
            "rf_jam_alert_enabled": settings.rf_jam_alert_enabled,
            "rf_jam_threshold_db": settings.rf_jam_threshold_db,
            "rf_jam_minutes": settings.rf_jam_minutes,
        })

    async def api_update_settings(self, request: web.Request) -> web.Response:
        """Update settings."""
        try:
            data = await request.json()
            heartbeat_url = data.get("heartbeat_url", "").strip() or None
            raw_web_port = str(data.get("web_port", "") or "").strip()
            web_port = None
            if raw_web_port:
                web_port = int(raw_web_port)
                if not (1 <= web_port <= 65535):
                    return json_response({"error": "Web port must be between 1 and 65535"}, status=400)
            ntfy_server = str(data.get("ntfy_server") or "").strip().rstrip("/") or None
            if ntfy_server and not ntfy_server.lower().startswith(("http://", "https://")):
                return json_response({"error": "ntfy server must start with http:// or https://"}, status=400)
            # Blank token field = keep the saved one; ntfy_token_clear removes it.
            current = await db.get_settings()
            ntfy_token = current.ntfy_token
            if data.get("ntfy_token_clear"):
                ntfy_token = None
            elif str(data.get("ntfy_token") or "").strip():
                ntfy_token = str(data["ntfy_token"]).strip()
            elif ntfy_server != current.ntfy_server:
                # The saved token belongs to the old server; never send it to
                # a new one unless it is typed in again.
                ntfy_token = None
            settings = db.Settings(
                ntfy_topic=data.get("ntfy_topic"),
                ntfy_enabled=data.get("ntfy_enabled", False),
                ntfy_server=ntfy_server,
                ntfy_token=ntfy_token,
                notify_new_device=data.get("notify_new_device", False),
                type_alert_types=tuple(data.get("type_alert_types") or []),
                new_device_threshold_minutes=int(data.get("new_device_threshold_minutes", 0)),
                notify_watched_return=data.get("notify_watched_return", True),
                notify_watched_leave=data.get("notify_watched_leave", True),
                notify_watched_approach=bool(data.get("notify_watched_approach", False)),
                watched_absence_minutes=int(data.get("watched_absence_minutes", 30)),
                watched_return_minutes=int(data.get("watched_return_minutes", 5)),
                heartbeat_url=heartbeat_url,
                heartbeat_interval=int(data.get("heartbeat_interval", 300)),
                prune_days=int(data.get("prune_days", 0)),
                prune_min_sightings=int(data.get("prune_min_sightings", 0)),
                device_retention_days=max(0, int(data.get("device_retention_days", 0))),
                web_port=web_port,
                ble_spam_alert_enabled=data.get("ble_spam_alert_enabled", True),
                ble_spam_threshold=int(data.get("ble_spam_threshold", 40)),
                ble_spam_window_seconds=int(data.get("ble_spam_window_seconds", 15)),
                tracker_follow_alert_enabled=data.get("tracker_follow_alert_enabled", True),
                drone_alert_enabled=data.get("drone_alert_enabled", True),
                min_alert_confidence=data.get("min_alert_confidence") if data.get("min_alert_confidence") in ("low", "medium", "high") else "low",
                watch_names="\n".join(x.strip() for x in str(data.get("watch_names") or "").splitlines() if x.strip())[:1000],
                tracker_follow_min_sightings=int(data.get("tracker_follow_min_sightings", 30)),
                tracker_follow_min_minutes=int(data.get("tracker_follow_min_minutes", 20)),
                tracker_follow_max_gap_minutes=max(1, int(data.get("tracker_follow_max_gap_minutes", 20))),
                trusted_ssids="\n".join(x.strip() for x in str(data.get("trusted_ssids") or "").splitlines() if x.strip())[:2000],
                trusted_learn_days=max(0, min(60, int(data.get("trusted_learn_days", 3)))),
                rf_jam_alert_enabled=data.get("rf_jam_alert_enabled", True),
                rf_jam_threshold_db=max(3, min(40, int(data.get("rf_jam_threshold_db", 10)))),
                rf_jam_minutes=max(1, min(60, int(data.get("rf_jam_minutes", 2)))),
            )
            await db.update_settings(settings)

            # Reload settings in notification manager
            if self._notifications:
                await self._notifications.reload_settings()

            return json_response({"status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    # ========================================================================
    # Groups API
    # ========================================================================

    async def api_get_groups(self, request: web.Request) -> web.Response:
        """Get all device groups (top-level categories and subcategories --
        subcategories carry a non-null parent_id)."""
        groups = await db.get_groups()
        return json_response({
            "groups": [
                {"id": g.id, "name": g.name, "color": g.color, "icon": g.icon, "parent_id": g.parent_id}
                for g in groups
            ]
        })

    async def api_create_group(self, request: web.Request) -> web.Response:
        """Create a new device group. Pass parent_id to create it as a
        subcategory of an existing top-level category."""
        try:
            data = await request.json()
            name = data.get("name")
            if not name:
                return json_response({"error": "Name is required"}, status=400)

            group = await db.create_group(
                name=name,
                color=data.get("color", "#3b82f6"),
                icon=data.get("icon", "📁"),
                parent_id=data.get("parent_id"),
            )
            return json_response({
                "id": group.id,
                "name": group.name,
                "color": group.color,
                "icon": group.icon,
                "parent_id": group.parent_id,
            })
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_update_group(self, request: web.Request) -> web.Response:
        """Update a device group, including re-parenting it (pass
        parent_id: null to promote a subcategory to top-level)."""
        try:
            group_id = int(request.match_info["group_id"])
            data = await request.json()

            await db.update_group(
                group_id=group_id,
                name=data.get("name", ""),
                color=data.get("color", "#3b82f6"),
                icon=data.get("icon", "📁"),
                parent_id=data.get("parent_id"),
            )
            return json_response({"status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_reparent_group(self, request: web.Request) -> web.Response:
        """Move a category under a different parent (or promote it to
        top-level with parent_id: null) without needing to resend its
        name/color/icon."""
        try:
            group_id = int(request.match_info["group_id"])
            data = await request.json()
            new_parent_id = data.get("parent_id")

            if new_parent_id == group_id:
                return json_response({"error": "A category cannot be its own parent"}, status=400)

            # Guard against creating a cycle (parent_id pointing into its
            # own subtree) -- only one level of nesting is intended, but
            # walk up anyway in case that assumption changes later.
            if new_parent_id is not None:
                cursor_id = new_parent_id
                seen = set()
                while cursor_id is not None:
                    if cursor_id == group_id or cursor_id in seen:
                        return json_response({"error": "That would create a cycle"}, status=400)
                    seen.add(cursor_id)
                    parent = await db.get_group(cursor_id)
                    cursor_id = parent.parent_id if parent else None

            group = await db.get_group(group_id)
            if not group:
                return json_response({"error": "Category not found"}, status=404)

            await db.update_group(
                group_id=group_id, name=group.name, color=group.color,
                icon=group.icon, parent_id=new_parent_id,
            )
            return json_response({"status": "ok", "id": group_id, "parent_id": new_parent_id})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_delete_group(self, request: web.Request) -> web.Response:
        """Delete a device group."""
        try:
            group_id = int(request.match_info["group_id"])
            await db.delete_group(group_id)
            return json_response({"status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def _resync_custom_types(self) -> None:
        """Reloads classifier.py's in-process custom-type cache after any
        Config > Classes mutation, so get_type_icon()/get_type_label()/
        classify_device() see the change immediately (same process as
        the daemon -- no restart needed)."""
        from ..classifier import set_custom_types
        custom_types = await db.get_custom_types()
        set_custom_types([(t["key"], t["icon"], t["label"]) for t in custom_types])

    async def api_get_custom_types(self, request: web.Request) -> web.Response:
        """User-defined device classification types (Config > Classes),
        e.g. a "Lawnmower" category for a robotic mower -- on top of the
        built-in types classify_device() already knows about."""
        custom_types = await db.get_custom_types()
        return json_response({"types": custom_types})

    async def api_create_custom_type(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            label = (data.get("label") or "").strip()
            icon = (data.get("icon") or "").strip() or "[???]"
            if not label:
                return json_response({"error": "Label is required"}, status=400)

            slug = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
            if not slug:
                return json_response({"error": "Label must contain at least one letter or digit"}, status=400)

            valid_types = {t for t, _, _ in get_all_types()}
            if slug in valid_types:
                return json_response({"error": f'A type "{slug}" already exists'}, status=400)

            await db.add_custom_type(slug, icon, label)
            await self._resync_custom_types()
            return json_response({"key": slug, "icon": icon, "label": label})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_update_custom_type(self, request: web.Request) -> web.Response:
        try:
            key = request.match_info["key"]
            existing = {t["key"] for t in await db.get_custom_types()}
            if key not in existing:
                return json_response({"error": "Class not found"}, status=404)

            data = await request.json()
            label = (data.get("label") or "").strip()
            icon = (data.get("icon") or "").strip() or "[???]"
            if not label:
                return json_response({"error": "Label is required"}, status=400)

            await db.update_custom_type(key, icon, label)
            await self._resync_custom_types()
            return json_response({"key": key, "icon": icon, "label": label})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_delete_custom_type(self, request: web.Request) -> web.Response:
        try:
            key = request.match_info["key"]
            await db.delete_custom_type(key)
            await self._resync_custom_types()
            return json_response({"status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_get_irk_keys(self, request: web.Request) -> web.Response:
        """List configured Identity Resolving Keys. The raw key is masked
        (first/last 4 hex chars only) -- it never needs to round-trip back
        to the browser once saved."""
        keys = await db.get_irk_keys()
        return json_response({
            "irk_keys": [
                {
                    "id": k["id"],
                    "label": k["label"],
                    "irk_masked": k["irk_hex"][:4] + "..." + k["irk_hex"][-4:],
                    "created_at": k["created_at"],
                }
                for k in keys
            ]
        })

    async def api_add_irk_key(self, request: web.Request) -> web.Response:
        """Add a new Identity Resolving Key under a human-readable label."""
        try:
            data = await request.json()
            label = (data.get("label") or "").strip()
            irk_raw = (data.get("irk") or "").strip()
            if not label:
                return json_response({"error": "Label is required"}, status=400)
            if not irk_raw:
                return json_response({"error": "IRK is required"}, status=400)
            try:
                irk_bytes = rpa.parse_irk_hex(irk_raw)
            except ValueError as e:
                return json_response({"error": str(e)}, status=400)
            irk_id = await db.add_irk_key(label, irk_bytes.hex())
            return json_response({"id": irk_id, "label": label})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_delete_irk_key(self, request: web.Request) -> web.Response:
        try:
            irk_id = int(request.match_info["irk_id"])
            await db.delete_irk_key(irk_id)
            return json_response({"status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_get_wigle_settings(self, request: web.Request) -> web.Response:
        """Whether WiGLE vendor lookup is configured. The token is never
        sent back to the browser once saved -- only a masked preview."""
        credentials = await db.get_wigle_credentials()
        if not credentials:
            return json_response({"configured": False})
        api_name, api_token = credentials
        mask = lambda s: s[:4] + "..." + s[-4:] if len(s) > 8 else "***"
        return json_response({
            "configured": True,
            "api_name_masked": mask(api_name),
            "api_token_masked": mask(api_token),
        })

    async def api_set_wigle_settings(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            api_name = (data.get("api_name") or "").strip()
            api_token = (data.get("api_token") or "").strip()
            if not api_name or not api_token:
                return json_response({"error": "API Name and API Token are both required"}, status=400)
            await db.set_wigle_credentials(api_name, api_token)
            return json_response({"status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_delete_wigle_settings(self, request: web.Request) -> web.Response:
        await db.clear_wigle_credentials()
        return json_response({"status": "ok"})

    async def api_get_fastpair_settings(self, request: web.Request) -> web.Response:
        """Whether Fast Pair verification is enabled in Scan Unit."""
        enabled = await db.get_fastpair_settings()
        return json_response({"enabled": enabled})

    async def api_set_fastpair_settings(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            enabled = bool(data.get("enabled"))
            await db.set_fastpair_settings(enabled)
            return json_response({"status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def api_wifi_status(self, request: web.Request) -> web.Response:
        """Wi-Fi ears status: source, channel, frame counts, recent attack alerts."""
        from .. import wifi_sniffer
        return json_response(wifi_sniffer.STATUS)

    async def api_get_esp32_scanner_settings(self, request: web.Request) -> web.Response:
        """Whether the optional ESP32-S3 (blesploit firmware) second BLE
        radio is enabled, and the host/IP it's reached on."""
        enabled, host = await db.get_esp32_scanner_settings()
        return json_response({"enabled": enabled, "host": host})

    async def api_set_esp32_scanner_settings(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            enabled = bool(data.get("enabled"))
            host = (data.get("host") or "").strip() or "192.168.5.1"
            await db.set_esp32_scanner_settings(enabled, host)
            return json_response({"status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    # --- Remote ears (ears.py) -------------------------------------------

    async def _ear_from_request(self, request: web.Request) -> tuple[Optional[dict], Optional[web.Response]]:
        token = ears.bearer_token(request.headers.get("Authorization"))
        if token is None:
            return None, json_response({"error": "missing or malformed ear token"}, status=401)
        token_hash = ears.hash_token(token)
        now = asyncio.get_event_loop().time()
        cached = self._ear_cache.get(token_hash)
        if cached and cached[0] > now:
            ear = cached[1]
        else:
            ear = await db.get_ear_by_token_hash(token_hash)
            if len(self._ear_cache) > 256:
                self._ear_cache.clear()
            self._ear_cache[token_hash] = (now + 30, ear)
        if ear is None:
            return None, json_response({"error": "unknown ear token"}, status=401)
        if not ear["enabled"]:
            return None, json_response({"error": "this ear is paused in BlueWatch"}, status=403)
        return ear, None

    async def api_ear_hello(self, request: web.Request) -> web.Response:
        """Lets an ear check its token and learn the limits before sending."""
        ear, error = await self._ear_from_request(request)
        if error:
            return error
        return json_response({
            "bluewatch": __version__,
            "protocol": ears.PROTOCOL_VERSION,
            "ear": {"id": ear["id"], "name": ear["name"]},
            "server_time": datetime.now().timestamp(),
            "limits": {
                "max_body_bytes": ears.MAX_BODY_BYTES,
                "max_heard_per_batch": ears.MAX_HEARD_PER_BATCH,
                "max_age_seconds": ears.MAX_AGE_SECONDS,
                "suggested_interval_seconds": 5,
            },
        })

    async def api_ear_heard(self, request: web.Request) -> web.Response:
        """Accept one batch of passively heard advertisements from an ear."""
        ear, error = await self._ear_from_request(request)
        if error:
            return error
        if request.content_length is None or request.content_length > ears.MAX_BODY_BYTES:
            return json_response({"error": f"body must have a length of at most {ears.MAX_BODY_BYTES} bytes"}, status=413)
        if ear["id"] in self._ears_busy:
            return json_response({"error": "previous batch still being processed"}, status=429,
                                     headers={"Retry-After": "2"})
        self._ears_busy.add(ear["id"])
        try:
            try:
                body = json.loads(await request.read())
            except (ValueError, UnicodeDecodeError):
                return json_response({"error": "body is not valid JSON"}, status=400)
            heard, skipped, problem = ears.parse_batch(body)
            if problem:
                return json_response({"error": problem}, status=400)
            ears.HUB.take(ear["id"], heard)
            ears.HUB.note_wifi(ear["id"], body.get("wifi_rssi"))
            software = body.get("software") if isinstance(body.get("software"), str) else None
            await db.note_ear_contact(ear["id"], request.remote, software[:64] if software else None, len(heard))
            return json_response({"taken": len(heard), "skipped": skipped,
                                      "server_time": datetime.now().timestamp()})
        finally:
            self._ears_busy.discard(ear["id"])

    async def api_list_ears(self, request: web.Request) -> web.Response:
        rows = await db.list_ears()
        for row in rows:
            row["enabled"] = bool(row["enabled"])
            row["status"] = ears.HUB.ear_status(row["id"])
            row["rssi_offsets"] = ears.parse_offsets(row.get("rssi_offsets"))
        return json_response({"ears": rows, "protocol": ears.PROTOCOL_VERSION,
                              "local_rssi_offset": await self._local_rssi_offset()})

    async def _local_rssi_offset(self) -> float:
        return ears.parse_offsets({"": await db.get_raw_setting("local_rssi_offset") or 0}).get("", 0.0)

    async def api_ears_local(self, request: web.Request) -> web.Response:
        """Calibration of BlueWatch's own radio for "nearest ear": {"offset": dB}."""
        try:
            data = await request.json()
        except Exception:
            return json_response({"error": "bad request"}, status=400)
        value = ears.parse_offsets({"": data.get("offset")}).get("", 0.0)
        await db.set_setting("local_rssi_offset", str(value))
        return json_response({"status": "ok", "local_rssi_offset": value})

    async def api_create_ear(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
        except Exception:
            data = {}
        name = " ".join(str(data.get("name") or "").split())[:40]
        if not name:
            return json_response({"error": "Give the ear a name"}, status=400)
        token = ears.new_token()
        ear_id = await db.create_ear(name, ears.hash_token(token), token[-4:])
        # The token is only ever returned here; BlueWatch keeps just its hash.
        return json_response({"id": ear_id, "name": name, "token": token})

    async def api_update_ear(self, request: web.Request) -> web.Response:
        try:
            ear_id = int(request.match_info["ear_id"])
            data = await request.json()
        except Exception:
            return json_response({"error": "bad request"}, status=400)
        name = data.get("name")
        if name is not None:
            name = " ".join(str(name).split())[:40] or None
        enabled = data.get("enabled")
        zone = data.get("zone")
        if zone is not None:
            zone = " ".join(str(zone).split())[:30]
        ring = data.get("ring")
        if ring is not None:
            ring = str(ring)
        offsets = None
        if "rssi_offsets" in data:
            offsets = json.dumps(ears.parse_offsets(data.get("rssi_offsets")))
        ok = await db.update_ear(ear_id, name=name, enabled=None if enabled is None else bool(enabled), zone=zone, ring=ring,
                                 rssi_offsets=offsets)
        self._ear_cache.clear()
        return json_response({"status": "ok"} if ok else {"error": "not found"}, status=200 if ok else 404)

    async def api_delete_ear(self, request: web.Request) -> web.Response:
        try:
            ear_id = int(request.match_info["ear_id"])
        except ValueError:
            return json_response({"error": "bad request"}, status=400)
        ok = await db.delete_ear(ear_id)
        self._ear_cache.clear()
        ears.HUB.forget_ear(ear_id)
        return json_response({"status": "ok"} if ok else {"error": "not found"}, status=200 if ok else 404)

    async def api_device_ears(self, request: web.Request) -> web.Response:
        """Who hears this device: the built-in radio and every remote ear,
        live (last 10 minutes) plus the stored per-listener history."""
        mac = request.match_info["mac"].upper()
        ear_rows = await db.list_ears()
        names = {row["id"]: row["name"] for row in ear_rows}
        offsets = {row["id"]: ears.parse_offsets(row.get("rssi_offsets")) for row in ear_rows}
        live = []
        if self._scanner is not None:
            local = self._scanner.get_live_rssi(mac)
            if local is not None and local["seconds_ago"] <= 600:
                live.append({"ear": "BlueWatch", "listener": "this unit", "local": True,
                             "rssi": local["rssi"], "seconds_ago": round(local["seconds_ago"], 1),
                             "offset": await self._local_rssi_offset()})
        for row in ears.HUB.live_for(mac):
            live.append({"ear": names.get(row["ear_id"], "ear"), "listener": row["listener"],
                         "local": False, "rssi": row["rssi"], "seconds_ago": row["seconds_ago"],
                         "offset": ears.offset_for(offsets.get(row["ear_id"], {}), row["listener"])})
        for r in live:
            # "nearest" compares calibrated levels (Config > Ears)
            r["rssi_cal"] = round(r["rssi"] + r["offset"], 1)
        recent = [r for r in live if r["seconds_ago"] <= 60]
        nearest = max(recent, key=lambda r: r["rssi_cal"]) if len(recent) > 1 else None
        history = await db.get_ear_heard_for_device(mac)
        return json_response({
            "mac": mac,
            "has_ears": bool(names),
            "live": live,
            "nearest": nearest,
            "history": history,
        })

    async def api_get_rtl433_settings(self, request: web.Request) -> web.Response:
        """Whether optional sub-GHz (433/868 MHz) discovery via rtl_433 and
        an RTL-SDR dongle is enabled, and which frequencies it hops."""
        enabled, frequencies = await db.get_rtl433_settings()
        meters = await db.get_rtl433_meters()
        return json_response({"enabled": enabled, "frequencies": frequencies, "meters": meters})

    async def api_set_rtl433_settings(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
            enabled = bool(data.get("enabled"))
            frequencies = (data.get("frequencies") or "").strip() or "433.92M,868.3M"
            await db.set_rtl433_settings(enabled, frequencies)
            if "meters" in data:
                await db.set_rtl433_meters(data["meters"])
            return json_response({"status": "ok"})
        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    # ========================================================================
    # Authentication API
    # ========================================================================

    async def api_login(self, request: web.Request) -> web.Response:
        """Handle login request."""
        try:
            data = await request.json()
            username = data.get("username", "")
            password = data.get("password", "")

            settings = await db.get_settings()

            # Check if auth is enabled and credentials match
            if not settings.auth_enabled:
                return json_response({"error": "Auth not enabled"}, status=400)

            if (usernames_match(username, settings.auth_username) and
                verify_password(password, settings.auth_password_hash)):
                # Create session
                token = self._create_session()
                response = json_response({"status": "ok"})
                response.set_cookie(
                    "session", token,
                    max_age=int(self._session_duration.total_seconds()),
                    httponly=True,
                    samesite="Lax"
                )
                return response
            else:
                # Say which part failed in the log (never the values), to make
                # "Invalid credentials" reports diagnosable.
                reason = "username" if not usernames_match(username, settings.auth_username) else "password"
                logger.warning(f"Login failed from {request.remote}: {reason} did not match")
                return json_response({"error": "Invalid credentials"}, status=401)

        except Exception as e:
            logger.warning(f"Login request from {request.remote} failed: {e}")
            return json_response({"error": str(e)}, status=400)

    async def api_logout(self, request: web.Request) -> web.Response:
        """Handle logout request."""
        token = request.cookies.get("session")
        if token and token in self._sessions:
            del self._sessions[token]

        response = json_response({"status": "ok"})
        response.del_cookie("session")
        return response

    async def api_auth_status(self, request: web.Request) -> web.Response:
        """Get authentication status."""
        settings = await db.get_settings()
        authenticated = await self._check_auth(request)

        return json_response({
            "auth_enabled": settings.auth_enabled,
            "authenticated": authenticated,
            "username": settings.auth_username if authenticated else None,
        })

    async def api_auth_setup(self, request: web.Request) -> web.Response:
        """Setup or update authentication credentials."""
        # Only allow if already authenticated or auth is disabled
        settings = await db.get_settings()
        if settings.auth_enabled and not await self._check_auth(request):
            return json_response({"error": "Unauthorized"}, status=401)

        try:
            data = await request.json()
            enabled = data.get("enabled", False)
            username = str(data.get("username", "")).strip()
            password = data.get("password", "")

            if enabled:
                if not username or not password:
                    return json_response(
                        {"error": "Username and password required"},
                        status=400
                    )
                password_hash = hash_password(password)
            else:
                password_hash = None

            await db.update_auth_settings(
                enabled=enabled,
                username=username if enabled else None,
                password_hash=password_hash
            )

            return json_response({"status": "ok"})

        except Exception as e:
            return json_response({"error": str(e)}, status=400)

    async def start(self) -> web.AppRunner:
        """Start the web server."""
        self._runner = web.AppRunner(self.app)
        await self._runner.setup()
        site = web.TCPSite(self._runner, self.host, self.port)
        await site.start()
        logger.info(f"Web dashboard available at http://{self.host}:{self.port}")
        await self.apply_tls()
        return self._runner

    async def apply_tls(self, mode: Optional[str] = None, port: Optional[int] = None) -> Optional[str]:
        """Start, restart or stop the HTTPS site: to `mode`/`port`, or to the
        saved settings when not given. Returns an error text, or None. The
        new certificate is loaded before anything is stopped, and if the new
        site does not start, the old one is started again."""
        from .. import tls
        if mode is None:
            mode = await db.get_raw_setting("https_mode") or "off"
        if port is None:
            try:
                port = int(await db.get_raw_setting("https_port") or tls.DEFAULT_PORT)
            except ValueError:
                port = tls.DEFAULT_PORT
        ctx = None
        if mode != "off":
            try:
                ctx = await asyncio.to_thread(tls.context_for, mode)
            except Exception as e:
                return f"The certificate does not load: {e}"
            if ctx is None:
                return "No certificate yet: paste a certificate and key first."
        old, old_conf = getattr(self, "_tls_site", None), getattr(self, "_tls_conf", None)
        if old is not None:
            await old.stop()
            self._tls_site = None
        if mode == "off":
            self._tls_conf = None
            return None
        try:
            site = web.TCPSite(self._runner, self.host, port, ssl_context=ctx)
            await site.start()
            self._tls_site, self._tls_conf = site, (port, ctx)
            logger.info(f"HTTPS dashboard available on port {port} ({mode})")
            return None
        except Exception as e:
            logger.warning(f"HTTPS not started on port {port}: {e}")
            if old_conf is not None:
                try:
                    back = web.TCPSite(self._runner, self.host, old_conf[0], ssl_context=old_conf[1])
                    await back.start()
                    self._tls_site, self._tls_conf = back, old_conf
                except Exception as e2:
                    logger.warning(f"HTTPS: could not restart the previous site: {e2}")
            return str(e)

    async def stop(self) -> None:
        """Stop the web server."""
        if hasattr(self, '_runner') and self._runner:
            await self._runner.cleanup()
            logger.info("Web server stopped")
