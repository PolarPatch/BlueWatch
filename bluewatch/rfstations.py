"""Weather stations and other sensors heard by rtl_433, for the Weather
stations box on the RF log page.

A station is any rtl_433 device that reports a climate reading
(temperature, humidity, soil moisture, pressure, wind or rain) and is not a
tyre-pressure sensor. Readings are kept as one row per station per
5-minute bucket (the newest reading in the bucket wins) for 8 days, so the
page can draw the day ring and the 24 h / 7 day charts even when the raw
RF log has rolled over.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

BUCKET_MINUTES = 5
KEEP_DAYS = 8
MAX_STATIONS = 200
BACKFILL = "2"   # bump to rebuild rf_readings from the RF log once more

# rtl_433 field -> our name. Values that come in other units are converted below.
FIELDS = {
    "temperature_C": "temperature",
    "humidity": "humidity",
    "moisture": "moisture",
    "pressure_hPa": "pressure",
    "wind_avg_km_h": "wind",
    "wind_max_km_h": "gust",
    "wind_dir_deg": "wind_dir",
    "rain_mm": "rain",
    "light_lux": "light",
    "uv": "uv",
    "battery_ok": "battery_ok",
}
CLIMATE = ("temperature", "humidity", "moisture", "pressure", "wind", "rain")


def _num(v) -> Optional[float]:
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def sensor_values(raw: dict) -> dict:
    """The numeric sensor readings in one rtl_433 decode, in °C, %, hPa, km/h and mm."""
    if is_tyre(raw):
        return {}
    out: dict = {}
    for src, name in FIELDS.items():
        v = _num(raw.get(src))
        if v is not None:
            out[name] = v
    if "temperature" not in out:
        f = _num(raw.get("temperature_F"))
        if f is not None:
            out["temperature"] = (f - 32) * 5 / 9
    if "wind" not in out:
        ms = _num(raw.get("wind_avg_m_s"))
        if ms is not None:
            out["wind"] = ms * 3.6
    if "gust" not in out:
        ms = _num(raw.get("wind_max_m_s"))
        if ms is not None:
            out["gust"] = ms * 3.6
    if "rain" not in out:
        inch = _num(raw.get("rain_in"))
        if inch is not None:
            out["rain"] = inch * 25.4
    for k in ("temperature", "wind", "gust", "pressure"):
        if k in out:
            out[k] = round(out[k], 1)
    # Out-of-range values are decode errors, not weather.
    if "temperature" in out and not -60 <= out["temperature"] <= 80:
        del out["temperature"]
    if "humidity" in out and not 0 < out["humidity"] <= 100:   # 0 % is a broken decode
        del out["humidity"]
    return out


def is_tyre(raw: dict) -> bool:
    """Tyre-pressure sensors also report a temperature. rtl_433 marks most
    with type TPMS (the model is often just the car make); tyre pressure
    comes in kPa or PSI, a weather station's in hPa."""
    return (str(raw.get("type", "")).upper() == "TPMS" or "tpms" in str(raw.get("model", "")).lower()
            or "pressure_kPa" in raw or "pressure_PSI" in raw)


def is_station(model: Optional[str], values: dict) -> bool:
    return "tpms" not in (model or "").lower() and any(k in values for k in CLIMATE)


def bucket(now: datetime) -> datetime:
    return now.replace(minute=now.minute - now.minute % BUCKET_MINUTES, second=0, microsecond=0)


def stored_values(raw: dict) -> dict:
    """What is kept per reading: the sensor values plus the channel switch."""
    values = sensor_values(raw)
    ch = _num(raw.get("channel"))
    if ch is not None:
        values["channel"] = int(ch)
    return values


def describe(key: str) -> dict:
    """Model and id from the device key (RF:<model>:<id>)."""
    parts = key.split(":", 2)
    return {"model": parts[1] if len(parts) > 1 else key, "id": parts[2] if len(parts) > 2 else None}


def summarize(rows: list[dict], now: Optional[datetime] = None) -> list[dict]:
    """One entry per station from rf_readings rows (oldest first), newest station first.

    Each row: {"device_key", "ts" (datetime), "values" (dict), "rssi"}.
    """
    now = now or datetime.now()
    day_ago = now - timedelta(hours=24)
    st: dict[str, dict] = {}
    for r in rows:
        s = st.get(r["device_key"])
        if s is None:
            s = st[r["device_key"]] = {"key": r["device_key"], "first_seen": r["ts"], "values": {},
                                       "readings_24h": 0, "spark": [None] * 24, "_sp": [[0.0, 0] for _ in range(24)],
                                       "t_min": None, "t_max": None, "h_min": None, "h_max": None}
        s["last_seen"] = r["ts"]
        s["values"].update(r["values"])
        if r.get("rssi") is not None:
            s["rssi"] = r["rssi"]
        if r["ts"] >= day_ago:
            s["readings_24h"] += 1
            t, h = r["values"].get("temperature"), r["values"].get("humidity")
            if t is not None:
                s["t_min"] = t if s["t_min"] is None else min(s["t_min"], t)
                s["t_max"] = t if s["t_max"] is None else max(s["t_max"], t)
                slot = min(23, int((r["ts"] - day_ago).total_seconds() // 3600))
                s["_sp"][slot][0] += t
                s["_sp"][slot][1] += 1
            if h is not None:
                s["h_min"] = h if s["h_min"] is None else min(s["h_min"], h)
                s["h_max"] = h if s["h_max"] is None else max(s["h_max"], h)
    out = []
    for s in st.values():
        s["spark"] = [round(a / n, 1) if n else None for a, n in s.pop("_sp")]
        s.update(describe(s["key"]))
        s["channel"] = s["values"].pop("channel", None)
        out.append(s)
    out.sort(key=lambda s: s["last_seen"], reverse=True)
    return out[:MAX_STATIONS]
