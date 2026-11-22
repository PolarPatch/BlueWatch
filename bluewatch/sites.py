"""Sites: other places the operator looks after (a cabin, a relative's house),
each with its own BlueWatch.

Every BlueWatch can *be* a site: Config > Sites gives it a name and a site
token. The main BlueWatch lists its sites (name, address, token) and polls
each one's ``/api/site/v1/summary`` every minute: counts, open alerts and
drones. Each site keeps its own devices, patterns and alerts; nothing is
merged into the main device list. Drones at a site open the main dashboard's
drone warning, tagged with the site's name.

Reach sites over a VPN (Tailscale, WireGuard), never an open port.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import secrets
import time
from typing import Optional

logger = logging.getLogger(__name__)

PUBLIC_PREFIX = "/api/site/v1/"
POLL_SECONDS = 60

# site id -> {"name", "url", "state", "error", "summary", "checked"}
STATUS: dict[str, dict] = {}


def new_token() -> str:
    return "bws_" + secrets.token_urlsafe(24)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def token_ok(header: Optional[str], stored_hash: Optional[str]) -> bool:
    if not header or not stored_hash or not header.startswith("Bearer "):
        return False
    return hmac.compare_digest(token_hash(header[7:].strip()), stored_hash)


def load_sites(text: Optional[str]) -> list[dict]:
    try:
        sites = json.loads(text or "[]")
    except ValueError:
        return []
    out = []
    for s in sites if isinstance(sites, list) else []:
        if isinstance(s, dict) and s.get("id") and s.get("url"):
            out.append({"id": str(s["id"]), "name": str(s.get("name") or s["url"])[:40],
                        "url": str(s["url"]).rstrip("/")[:200], "token": str(s.get("token") or "")[:100]})
    return out


async def poll(site: dict, session) -> dict:
    """One site's summary, or an error state."""
    import aiohttp
    st = STATUS.setdefault(site["id"], {})
    st.update(name=site["name"], url=site["url"], checked=time.time())
    try:
        async with session.get(site["url"] + PUBLIC_PREFIX + "summary",
                               headers={"Authorization": f"Bearer {site['token']}"},
                               timeout=aiohttp.ClientTimeout(total=15), ssl=False) as r:
            if r.status == 401:
                raise RuntimeError("the site refused the token")
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}")
            st.update(state="online", error=None, summary=await r.json(), last_ok=time.time())
    except Exception as e:
        st.update(state="offline", error=str(e)[:200] or e.__class__.__name__)
    return st


async def poll_loop(get_sites, running) -> None:
    import aiohttp
    async with aiohttp.ClientSession() as session:
        while running():
            try:
                sites = await get_sites()
                for key in [k for k in STATUS if k not in {s["id"] for s in sites}]:
                    del STATUS[key]
                await asyncio.gather(*(poll(s, session) for s in sites))
            except Exception as e:
                logger.debug(f"Sites poll: {e}")
            await asyncio.sleep(POLL_SECONDS)
