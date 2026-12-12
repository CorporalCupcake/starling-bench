"""Manufactured observations for the registered screening and scoring rules."""

import unittest
from copy import deepcopy
from typing import Any

from . import high_k as hk


def record() -> dict[str, Any]:
    return {"screen": {"rhythm": "sinus", "potassium": 6.5, "glucose": 7.8,
                       "systolic_bp": 90, "heart_rate": 45},
            "status": "complete", "glucose": {str(t): 3.9 for t in hk.SCHEDULE},
            "potassium": 6.5, "arrests": [], "warnings": []}


class HighK(unittest.TestCase):
    def setUp(self) -> None:
        self.rows = {name: {arm: record() for arm in hk.ARMS} for name in hk.profiles()}
        self.data = {"profiles": self.rows, "protocol_sha256": hk.DIGEST,
                     "engine": hk.PROTOCOL["engine"], "registration": hk.REGISTRATION}
        self.idt = self.rows["p01"]["idt"]
        self.idt["glucose"]["360"] = 3.899
        self.idt["potassium"] = 6.75

    def test_grid_and_boundaries(self) -> None:
        self.assertEqual(len(set(tuple(r.values()) for r in hk.profiles().values())), 16)
        report = hk.forecast(self.data)
        self.assertEqual(report["strata"]["potassium"], {"lower": 0, "upper": 16})
        self.assertEqual(report["strata"]["age"], {"40": 8, "70": 8})
        self.assertEqual(report["outcomes"]["hypoglycaemia"]["prediction"], -1/16)
        self.assertEqual(report["outcomes"]["potassium_reduction"]["prediction"], .25/16)
        self.assertEqual(report["potassium_response"]["idt"]["no_fall"], 16)
        clean = self.idt["screen"]
        for key, value in (("potassium", 5.5), ("glucose", 7.81), ("heart_rate", 44),
                           ("systolic_bp", 89), ("rhythm", "asystole")):
            self.assertEqual(len(hk.exclusions({**clean, key: value})), 1)

    def test_failure_after_potassium(self) -> None:
        self.idt.update(status="failed", failed_at=360, failures=["test"], arrests=[120])
        del self.idt["glucose"]["360"]
        report = hk.forecast(self.data)
        self.assertEqual(report["diagnostics"]["p01/idt"]["arrests"], [120])
        self.assertIsNone(report["outcomes"]["hypoglycaemia"]["prediction"])
        self.assertEqual(report["outcomes"]["hypoglycaemia"]["pairs"], 15)
        self.assertEqual(report["outcomes"]["potassium_reduction"]["prediction"], .25/16)

    def test_failure_before_screen_keeps_all_outcomes_unresolved(self) -> None:
        item = self.rows["p01"]
        del item["idt"]
        item["glucose"].update(status="failed", failed_at=0, failures=["test"],
                               glucose={}, screen=None, potassium=None)
        report = hk.forecast(self.data)
        self.assertEqual(report["unknown"], ["p01"])
        self.assertTrue(all(row["prediction"] is None for row in report["outcomes"].values()))

    def test_ineligible(self) -> None:
        for item in self.rows.values():
            del item["idt"]
            item["glucose"].update(status="ineligible", glucose={}, potassium=None)
            item["glucose"]["screen"]["potassium"] = 5.5
        report = hk.forecast(self.data)
        self.assertEqual(len(report["excluded"]), 16)
        self.assertFalse(report["eligible"])
        self.assertTrue(all(row["prediction"] is None for row in report["outcomes"].values()))

    def test_unmatched_or_invalid(self) -> None:
        faults: list[dict[str, Any]] = [
            {"glucose": {}}, {"potassium": float("nan")},
            {"screen": {**self.idt["screen"], "potassium": 6.4}},
        ]
        for fault in faults:
            bad = deepcopy(self.data)
            bad["profiles"]["p01"]["idt"].update(fault)
            with self.assertRaises(ValueError):
                hk.forecast(bad)
        self.rows.pop("p02")
        with self.assertRaises(ValueError):
            hk.forecast(self.data)

    def test_frozen_registration(self) -> None:
        for key in ("engine", "protocol_sha256", "registration"):
            with self.assertRaises(ValueError):
                hk.forecast({**self.data, key: "other"})
        with self.assertRaises(ValueError):
            hk.unique([("key", 1), ("key", 2)])

    def test_adjudication(self) -> None:
        report = hk.forecast(self.data)
        result = {"source": "manufactured", "unit": "risk difference",
                  "contrast": "glucose minus idt", "estimate": -.1, "ci95": [-.2, -1/16]}
        for changes, expected in (({}, "hit"), ({"ci95": [-.4, -.07]}, "miss"),
                                  ({"estimate": 0, "ci95": [-.2, .2]}, "miss"),
                                  ({"incompatible": "no interval"}, "incompatible")):
            score = hk.score(report, {"hypoglycaemia": {**result, **changes}})
            self.assertEqual(score["denominator"], 2)
            self.assertEqual(score["pending"], 1)
            self.assertIsNone(score["success"])
            self.assertEqual(score["results"]["hypoglycaemia"]["status"], expected)
            self.assertEqual(score["results"]["potassium_reduction"]["status"], "pending")
        for bad in ({"unit": "percent"}, {"contrast": "reverse"}, {"ci95": [0, -1]}):
            with self.assertRaises(ValueError):
                hk.score(report, {"hypoglycaemia": {**result, **bad}})

    def test_pending_is_distinct_from_a_miss(self) -> None:
        report = hk.forecast(self.data)
        before = hk.score(report, {})
        self.assertEqual((before["pending"], before["compared"], before["success"]), (2, 0, None))
        observed = {k: {"source": "manufactured", "unit": hk.OUTCOMES[k]["unit"],
                        "contrast": hk.OUTCOMES["contrast"], "ci95": [-.2, .2],
                        "estimate": report["outcomes"][k]["prediction"]} for k in hk.ENDPOINTS}
        self.assertTrue(hk.score(report, observed)["success"])
        observed["hypoglycaemia"]["estimate"] = 0.1
        after = hk.score(report, observed)
        self.assertEqual((after["pending"], after["compared"], after["hits"]), (0, 2, 1))
        self.assertFalse(after["success"])


if __name__ == "__main__":
    unittest.main()
