"""The /ears page report (earsreport.py)."""

import unittest

from bluewatch import earsreport


def row(mac, ear_id=1, listener="Bedroom", best=-60, local=None, hits=5):
    return {"mac": mac, "ear_id": ear_id, "listener": listener, "last_heard": "2026-11-26T12:00:00",
            "last_rssi": best, "best_rssi": best, "hits": hits, "friendly_name": None, "vendor": "Apple",
            "device_type": "phone", "first_seen": "2026-11-26T11:00:00", "local_best": local,
            "local_last": None, "local_hits": 0 if local is None else 3}


EARS = [{"id": 1, "name": "XIAO", "rssi_offsets": "{}"}, {"id": 2, "name": "HA", "rssi_offsets": '{"": -10}'}]


class EarsReportTest(unittest.TestCase):
    def test_counts(self):
        data = {"rows": [row("A"), row("B", local=-50), row("C", local=-80),
                         row("D", ear_id=2, best=-55), row("D", best=-70)], "local_total": 10}
        r = earsreport.build(data, EARS, 0.0)
        s = r["summary"]
        self.assertEqual((s["ears_total"], s["only_ears"], s["both"], s["only_here"]), (4, 2, 2, 8))
        self.assertEqual((s["nearer_ear"], s["nearer_here"]), (3, 1))
        by = {e["id"]: e for e in r["ears"]}
        self.assertEqual((by[1]["devices"], by[1]["only_this"]), (4, 1))   # D is heard by two ears
        d = {x["mac"]: x for x in r["devices"]}
        # HA hears D louder raw (-55) but its -10 calibration puts XIAO (-70) ... still lower: -65 > -70
        self.assertEqual(d["D"]["listener"], "Bedroom")
        self.assertEqual(d["D"]["ear_best_cal"], -65)
        self.assertEqual(r["only_ear_types"], [("phone", 2)])

    def test_hide_apple(self):
        other = dict(row("B"), vendor="Plejd AB")
        r = earsreport.build({"rows": [row("A"), other], "local_total": 5}, EARS, 0.0, hide_apple=True)
        self.assertEqual([d["mac"] for d in r["devices"]], ["B"])

    def test_unknown_ear_rows_are_skipped(self):
        r = earsreport.build({"rows": [row("A", ear_id=9)], "local_total": 0}, EARS, 0.0)
        self.assertEqual(r["summary"]["ears_total"], 0)


if __name__ == "__main__":
    unittest.main()
