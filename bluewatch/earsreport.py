"""The /ears page: what the extra ears hear, and what they add to what
BlueWatch's own radio hears. Built from ear_heard (per device, ear and
listener) and the sightings our own radio stores with an RSSI."""

from collections import Counter
from typing import Optional

from . import ears
from .classifier import classify_device


def _cal(rssi: Optional[int], offset: float) -> Optional[float]:
    return None if rssi is None else rssi + offset


def build(data: dict, ear_rows: list[dict], local_offset: float, limit: int = 400, hide_apple: bool = False) -> dict:
    """data: db.get_ears_report(); ear_rows: db.list_ears(). hide_apple leaves
    out devices whose vendor is Apple (they are most of what is heard)."""
    names = {e["id"]: e["name"] for e in ear_rows}
    offsets = {e["id"]: ears.parse_offsets(e.get("rssi_offsets")) for e in ear_rows}
    devices: dict[str, dict] = {}
    for r in data["rows"]:
        if r["ear_id"] not in names:
            continue
        if hide_apple and (r["vendor"] or "").lower().startswith("apple"):
            continue
        d = devices.get(r["mac"])
        if d is None:
            d = devices[r["mac"]] = {
                "mac": r["mac"], "name": r["friendly_name"], "vendor": r["vendor"],
                "type": r["device_type"] or classify_device(r["vendor"], r["friendly_name"], mac=r["mac"]),
                "first_seen": r["first_seen"], "local_best": r["local_best"], "local_last": r["local_last"],
                "local_hits": r["local_hits"] or 0, "heard": [],
            }
        off = ears.offset_for(offsets[r["ear_id"]], r["listener"])
        d["heard"].append({"ear_id": r["ear_id"], "ear": names[r["ear_id"]], "listener": r["listener"],
                           "last": r["last_heard"], "last_rssi": r["last_rssi"], "best_rssi": r["best_rssi"],
                           "best_cal": _cal(r["best_rssi"], off), "hits": r["hits"]})
    per_ear = {i: {"id": i, "name": n, "devices": 0, "only_this": 0, "nearer": 0, "hits": 0} for i, n in names.items()}
    only_types: Counter = Counter()
    summary = {"ears_total": len(devices), "only_ears": 0, "both": 0, "nearer_ear": 0, "nearer_here": 0}
    for d in devices.values():
        d["heard"].sort(key=lambda h: h["best_cal"] if h["best_cal"] is not None else -999, reverse=True)
        top = d["heard"][0]
        d["ear_best"], d["ear_best_cal"], d["listener"] = top["best_rssi"], top["best_cal"], top["listener"]
        d["ear_last"] = max(h["last"] for h in d["heard"])
        d["hits"] = sum(h["hits"] for h in d["heard"])
        local_cal = _cal(d["local_best"], local_offset)
        if d["local_best"] is None:
            d["seen_by"] = "ears"
            summary["only_ears"] += 1
            only_types[d["type"] or "unknown"] += 1
            d["nearer"] = "ear"
        else:
            d["seen_by"] = "both"
            summary["both"] += 1
            d["nearer"] = "ear" if (top["best_cal"] or -999) > local_cal else "here"
        summary["nearer_ear" if d["nearer"] == "ear" else "nearer_here"] += 1
        ear_ids = {h["ear_id"] for h in d["heard"]}
        for i in ear_ids:
            per_ear[i]["devices"] += 1
            per_ear[i]["hits"] += sum(h["hits"] for h in d["heard"] if h["ear_id"] == i)
            if d["seen_by"] == "ears" and len(ear_ids) == 1:
                per_ear[i]["only_this"] += 1
        if d["nearer"] == "ear":
            per_ear[top["ear_id"]]["nearer"] += 1
    summary["local_total"] = data["local_total"]
    summary["only_here"] = max(0, data["local_total"] - summary["both"])
    rows = sorted(devices.values(), key=lambda d: (d["seen_by"] != "ears", -(d["ear_best_cal"] or -999)))
    return {"summary": summary, "ears": list(per_ear.values()),
            "only_ear_types": only_types.most_common(), "devices": rows[:limit], "truncated": len(rows) > limit}
