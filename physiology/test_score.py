"""Manufactured submissions only. Run with python3 -m unittest in this directory."""

import json
import math
import unittest
from decimal import Decimal
from typing import Any

import score
from adapters import external


class Scorer(unittest.TestCase):
    def setUp(self) -> None:
        self.study = score.registration()
        self.entry: dict[str, Any] = {
            **self.study["comparators"][0], "protocol_sha256": score.PIN,
            "profiles": {p["id"]: {
                "status": "ok", "warnings": [],
                "before": {s["id"]: 100 for s in self.study["signals"]},
                "after": {s["id"]: 100 for s in self.study["signals"]},
            } for group in self.study["groups"] for p in group["profiles"]},
        }

    def results(self) -> dict[str, Any]:
        result: dict[str, Any] = score.compare(self.study, [self.entry])["comparisons"][0]
        return result

    def test_registered_counts_and_constant(self) -> None:
        first, second, third, constant = score.compare(self.study, [self.entry])["comparisons"]
        self.assertEqual(first["summary"], constant["summary"])
        self.assertEqual(constant["summary"]["total"], 12)
        self.assertEqual(constant["summary"]["inside"], 4)
        self.assertEqual(constant["summary"]["sign_matches"], 0)
        self.assertEqual(second["status"], "unrun")
        self.assertEqual(third["status"], "unrun")
        self.assertNotIn("summary", second)

    def test_no_display_rounding(self) -> None:
        # −0.02 + 2.069 × 1.9 = 3.9111 exactly.
        frame = self.entry["profiles"]["echo-m"]["after"]
        for value, inside in [("103.9111", True), ("103.911100000000000001", False),
                              ("96.0489", True), ("96.048899999999999999", False)]:
            frame["hr"] = Decimal(value)
            self.assertIs(self.results()["results"][0]["passed"], inside)

    def test_means_of_paired_changes(self) -> None:
        people = self.entry["profiles"]
        people["catheter-m"]["before"]["co"] = 3
        people["catheter-m"]["after"]["co"] = 6
        people["catheter-f"]["before"]["co"] = 9
        people["catheter-f"]["after"]["co"] = 0
        row = self.results()["results"][10]
        self.assertAlmostEqual(row["predicted_pct"], 100 / 3)
        self.assertTrue(row["same_direction"])
        self.assertTrue(row["passed"])

    def test_missing_profile_keeps_denominator(self) -> None:
        for key in ("echo-m", "catheter-m", "catheter-f"):
            person = self.entry["profiles"].pop(key)
            for missing in (None, {"status": "failed", "reason": "refusal"}):
                if missing:
                    self.entry["profiles"][key] = missing
                row = self.results()["summary"]
                self.assertEqual(row["total"], 12)
                self.assertEqual(row["scored"], 6)
            self.entry["profiles"][key] = person

    def test_missing_signal_fails_only_its_own_row(self) -> None:
        profile = self.entry["profiles"]["catheter-f"]
        profile["warnings"].append("rest")
        value: object
        for value in (-1, 0, None, False, math.inf, math.nan, "missing", {}, []):
            profile["before"]["co"] = value
            item = self.results()
            self.assertEqual(item["warnings"], {"catheter-f": ["rest"]})
            self.assertEqual(item["summary"]["scored"], 11)
            self.assertFalse(item["results"][10]["passed"])
            self.assertTrue(item["results"][10]["missing"])
            json.dumps(item, allow_nan=False)
        profile["before"]["co"] = 1e-250
        profile["after"]["co"] = 1e250
        self.assertFalse(self.results()["results"][10]["passed"])
        json.dumps(self.results(), allow_nan=False)

    def test_withdrawal_and_bad_protocols(self) -> None:
        self.entry["profiles"] = {}
        self.assertEqual(self.results()["summary"]["inside"], 0)
        self.assertIsNone(self.results()["summary"]["mean_error_sem"])
        self.entry["name"] = "Local"
        with self.assertRaises(ValueError):
            self.results()
        comparison = score.compare(self.study, [self.entry], external=True)["comparisons"]
        self.assertEqual(comparison[-1]["status"], "exploratory")
        self.entry["protocol_sha256"] = "old"
        with self.assertRaisesRegex(ValueError, "protocol"):
            score.compare(self.study, [self.entry], external=True)

    def test_malformed_identifiers(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate"):
            score.load(b'{"outer":{"hr":1,"hr":2}}')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            score.compare(self.study, [self.entry, self.entry])
        with self.assertRaisesRegex(ValueError, "signal"):
            self.entry["profiles"]["echo-m"]["after"]["weight"] = 90
            self.results()
        self.entry["release"] = "candidate"
        with self.assertRaisesRegex(ValueError, "release"):
            self.results()

    def test_log_context_is_retained_independently_of_the_numbers(self) -> None:
        lines = ["2026-12-12 01:00 <WARNING> [0s] warning 1 ",
                 "[INFO] [5(s)] setup", "[INFO] [1(s)] [Event Stabilizing 1] begin",
                 "START 0 0.02", "<INFO> [1m] [Event] 60(s), shivering",
                 "[INFO] [1h] Other change", "[INFO] [1200(s)] [Action]",
                 "[WARN] [2h] warning 2", "<ERROR> [3h] failed"]
        diagnostics = external.diagnostics(lines)
        self.assertEqual(diagnostics["warnings"], [
            "<WARNING> [0s] warning 1", "[WARN] [2h] warning 2", "<ERROR> [3h] failed",
        ])
        self.assertEqual(diagnostics["events"], [lines[2], lines[4], lines[5]])
        self.entry["profiles"]["echo-m"] = {"status": "failed", "reason": "run", **diagnostics}
        scored = score.compare(self.study, [self.entry])
        entry = next(r for r in scored["comparisons"] if r["name"] == self.entry["name"])
        for field in diagnostics:
            self.assertEqual(entry[field], {"echo-m": diagnostics[field]})
        self.entry["profiles"]["echo-m"]["events"] = "shivering"
        with self.assertRaisesRegex(ValueError, "list of events"):
            self.results()

    def test_clock_receipt(self) -> None:
        lines = ["START 0 0.02", "SAMPLE before 1200 1 2 3 4 5 6",
                 "SAMPLE after 12000.0000001 11 12 13 14 15 16"]
        parsed = external.parse(lines, self.study["exposure"])
        self.assertEqual(parsed["before"]["dbp"], 3)
        self.assertEqual(parsed["after"]["sv"], 16)
        for second in ("11999.98", "12000.02", "nan"):
            with self.assertRaisesRegex(ValueError, "elapsed"):
                external.parse([*lines[:2], f"SAMPLE after {second} 11 12 13 14 15 16"],
                               self.study["exposure"])


if __name__ == "__main__":
    unittest.main()
