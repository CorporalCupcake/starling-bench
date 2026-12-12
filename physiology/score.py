"""Score a registered saline comparison locally using only the Python standard library."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any

STUDY = Path(__file__).resolve().parent
PROTOCOL = STUDY / "protocols/saline-v1.json"
PIN = "1969a23a706decb7c42cbd86f9eaafa57681dc2a1c1a7e0b4d70a10d73f27274"
CONSTANT = "No change"
Document = dict[str, Any]


def unique(pairs: list[tuple[str, Any]]) -> Document:
    fields: Document = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate JSON key {key!r}")
        fields[key] = value
    return fields


def load(raw: bytes) -> Document:
    value = json.loads(raw, parse_float=Decimal, parse_constant=Decimal, object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def registration() -> Document:
    raw = PROTOCOL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("protocol differs from the registration")
    return load(raw)


def validate(study: Document, entry: Document, *, external: bool = False) -> None:
    if set(entry) != {"name", "release", "profiles", "protocol_sha256"}:
        raise ValueError("expected name, release, profiles and protocol_sha256")
    if entry["protocol_sha256"] != PIN:
        raise ValueError("wrong protocol")
    for field in ("name", "release"):
        if not isinstance(entry[field], str) or not entry[field].strip():
            raise ValueError(f"missing {field}")
    releases = {row["name"]: row["release"] for row in study["comparators"]}
    name = entry["name"]
    if name == CONSTANT or name in releases and releases[name] != entry["release"]:
        raise ValueError("reserved name or release differs from registration")
    if name not in releases and not external:
        raise ValueError("unregistered model, use --external for an exploratory submission")
    expected = {p["id"] for g in study["groups"] for p in g["profiles"]}
    if not isinstance(entry["profiles"], dict) or entry["profiles"].keys() - expected:
        raise ValueError("unexpected profile")
    metrics = {s["id"] for s in study["signals"]}
    for result in entry["profiles"].values():
        if not isinstance(result, dict) or result.get("status") not in ("ok", "failed"):
            raise ValueError("expected ok or failed profile")
        for field in ("warnings", "events"):
            messages = result.get(field, [])
            if not isinstance(messages, list) or any(not isinstance(w, str) for w in messages):
                raise ValueError(f"expected a list of {field}")
        if result["status"] == "failed":
            if (not isinstance(result.get("reason"), str) or not result["reason"].strip()
                    or result.keys() - {"status", "reason", "minute", "warnings", "events"}):
                raise ValueError("a failed profile needs a reason and no measurements")
            continue
        if result.keys() - {"status", "before", "after", "warnings", "events"}:
            raise ValueError("unknown profile field")
        for moment in ("before", "after"):
            frame = result.get(moment, {})
            if not isinstance(frame, dict) or frame.keys() - metrics:
                raise ValueError("unexpected signal or invalid frame")


def number(value: Any) -> Fraction | None:
    if type(value) not in (Decimal, int, float):
        return None
    # Decimal input keeps published cutoffs and model readings distinct, even
    # if display rounding or conversion to binary would make them coincide.
    decimal = Decimal(str(value))
    if not decimal.is_finite() or not math.isfinite(float(decimal)):
        return None
    if decimal != 0 and float(decimal) == 0:
        return None
    return Fraction(decimal)


def response(entry: Document, group: Document, key: str) -> tuple[Fraction | None, list[str]]:
    if entry["name"] == CONSTANT:
        return Fraction(0), []
    weighted = Fraction(0)
    problems = []
    for profile in group["profiles"]:
        code = profile["id"]
        row = entry["profiles"].get(code)
        if row is None or row["status"] != "ok":
            problems.append(f"{code}: " + ("absent" if row is None else row["reason"]))
            continue
        before = number(row.get("before", {}).get(key))
        after = number(row.get("after", {}).get(key))
        if before is None or before <= 0 or after is None or after < 0:
            problems.append(f"{code}: invalid or missing {key}")
            continue
        weighted += profile["members"] * 100 * (after / before - 1)
    if problems:
        return None, problems
    return weighted / group["n"], []


def report(value: Fraction) -> float | str:
    """Preserve a statistic that would overflow or underflow a binary display number."""
    try:
        result = float(value)
    except OverflowError:
        result = math.inf
    if math.isfinite(result) and (not value or result != 0):
        return result
    return str(Decimal(value.numerator) / Decimal(value.denominator))


def endpoint(entry: Document, group: Document, key: str) -> Document:
    change, sem = map(Fraction, group["observed"][key][-2:])
    width = Fraction(group["t_975"]) * sem
    low, high = change - width, change + width
    predicted, missing = response(entry, group, key)
    out: Document = {"group": group["id"], "signal": key, "mean_pct": float(change),
                     "sem_pct": float(sem), "low_pct": float(low), "high_pct": float(high)}
    if predicted is None:
        return {**out, "passed": False, "predicted_pct": None, "missing": missing}
    difference = abs(predicted - change)
    return {**out, "predicted_pct": report(predicted), "passed": low <= predicted <= high,
            "same_direction": (predicted == change == 0 or change * predicted > 0),
            "error_pp": report(difference), "error_sem": report(difference / sem)}


def summary(results: list[Document]) -> Document:
    scored = [r for r in results if r["predicted_pct"] is not None]
    def average(key: str) -> float | str | None:
        if not scored:
            return None
        total = sum((Fraction(str(row[key])) for row in scored), Fraction(0))
        return report(total / len(scored))

    return {"inside": sum(r["passed"] for r in results), "total": len(results),
            "scored": len(scored), "sign_matches": sum(r["same_direction"] for r in scored),
            "mean_error_pp": average("error_pp"), "mean_error_sem": average("error_sem")}


def compare(study: Document, entries: list[Document], *, external: bool = False) -> Document:
    registered = {item["name"]: item for item in study["comparators"]}
    submissions = {CONSTANT: registered[CONSTANT]}
    for entry in entries:
        validate(study, entry, external=external)
        if entry["name"] in submissions:
            raise ValueError("duplicate submission")
        submissions[entry["name"]] = entry
    comparisons: list[Document] = []
    for name in [*registered, *sorted(submissions.keys() - registered.keys())]:
        if name not in submissions:
            comparisons.append({**registered[name], "status": "unrun"})
            continue
        submitted = submissions[name]
        results = [endpoint(submitted, group, signal["id"])
                   for group in study["groups"] for signal in study["signals"]]
        if len(results) != study["score"]["denominator"]:
            raise ValueError("protocol denominator mismatch")
        profiles = submitted.get("profiles", {})
        context = {field: {key: p[field] for key, p in profiles.items() if p.get(field)}
                   for field in ("warnings", "events")}
        comparisons.append({
            "name": name, "release": submitted["release"], **context,
            "status": "registered" if name in registered else "exploratory",
            "summary": summary(results),
            "groups": {g["id"]: summary([r for r in results if r["group"] == g["id"]])
                       for g in study["groups"]}, "results": results,
        })
    return {"study": study["id"], "protocol_sha256": PIN, "comparisons": comparisons}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="*")
    parser.add_argument("--external", action="store_true", help="allow new, exploratory models")
    args = parser.parse_args()
    try:
        files = [path.read_bytes() for path in args.files]
        entries = [load(raw) for raw in files]
        scored = compare(registration(), entries, external=args.external)
        scored["submission_sha256"] = {entry["name"]: hashlib.sha256(raw).hexdigest()
                                       for raw, entry in zip(files, entries, strict=True)}
        print(json.dumps(scored, indent=2, allow_nan=False, sort_keys=True))
    except (OSError, ValueError, ArithmeticError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
