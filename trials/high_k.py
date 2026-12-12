"""HIGH-K prospective benchmark. Protocol, screening, paired estimates and scoring."""

import hashlib
import json
import math
from itertools import product
from pathlib import Path
from typing import Any

STUDY = Path(__file__).resolve().parent
DIGEST = "bc43ee4c7a570cc5d237a0232515c5ec7e701e1397bfcaea1c44f5e0738349b0"
REGISTRATION = "a8440bf1966a87efef6314e9db736e64d1f5bc51"


def load_protocol() -> dict[str, Any]:
    raw = (STUDY / "protocols/high-k-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("HIGH-K registration changed")
    return dict(json.loads(raw))


PROTOCOL = load_protocol()
FRAME = PROTOCOL["frame"]
OUTCOMES = PROTOCOL["estimands"]
ARMS = tuple(PROTOCOL["arms"])
SCHEDULE = OUTCOMES["hypoglycaemia"]["minutes"]
FINAL_K = OUTCOMES["potassium_reduction"]["minutes"][-1]


def profiles() -> dict[str, dict[str, Any]]:
    grid = product(FRAME["age_years"], FRAME["sex"], FRAME["sizes_cm_kg"],
                   FRAME["potassium_excess_mmol"])
    return {f"p{i:02}": {"age": age, "sex": sex, "height_cm": size[0],
                         "weight_kg": size[1], "excess_mmol": amount}
            for i, (age, sex, size, amount) in enumerate(grid, 1)}


def number(value: Any) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("expected a finite observation")
    return float(value)


def exclusions(screen: dict[str, Any]) -> list[str]:
    limits = FRAME["eligibility"]
    if not isinstance(screen["rhythm"], str) or not screen["rhythm"]:
        raise ValueError("missing baseline rhythm")
    return [label for label, passes in (
        ("potassium", number(screen["potassium"]) > limits["potassium_gt"]),
        ("glucose", number(screen["glucose"]) <= limits["glucose_lte"]),
        ("blood pressure", number(screen["systolic_bp"]) >= limits["sbp_gte"]),
        ("heart rate", number(screen["heart_rate"]) >= limits["heart_rate_gte"]),
        ("rhythm", screen["rhythm"] in limits["rhythms"]),
    ) if not passes]


ENDPOINTS = ("hypoglycaemia", "potassium_reduction")


def check_arm(record: dict[str, Any]) -> None:
    status = record["status"]
    screen = record["screen"]
    if status not in ("complete", "failed", "ineligible"):
        raise ValueError("unknown arm status")
    if any(not isinstance(record[field], list) for field in ("warnings", "arrests")):
        raise ValueError("invalid warnings or arrests")
    failed_at = record.get("failed_at")
    if status == "failed":
        if (type(failed_at) is not int or not -FRAME["screen_min"] <= failed_at <= max(SCHEDULE)
                or not record.get("failures")):
            raise ValueError("failed profile needs a failure time and reason")
        end = failed_at - 1
    else:
        if failed_at is not None or record.get("failures"):
            raise ValueError("inconsistent failure record")
        end = 0 if status == "ineligible" else max(SCHEDULE)
    if (screen is None) != (end < 0):
        raise ValueError("baseline and duration disagree")
    if screen is not None and bool(exclusions(screen)) != (status == "ineligible"):
        raise ValueError("inconsistent screening decision")
    if set(record["glucose"]) != {str(t) for t in SCHEDULE if t <= end}:
        raise ValueError("incomplete or unscheduled glucose measurements")
    for reading in record["glucose"].values():
        number(reading)
    if (record["potassium"] is not None) != (end >= FINAL_K):
        raise ValueError("inconsistent two-hour potassium")
    if end >= FINAL_K:
        number(record["potassium"])
    if any(type(t) is not int or not -FRAME["screen_min"] <= t <= end
           for t in record["arrests"]):
        raise ValueError("invalid arrest time")


def outcome(record: dict[str, Any], key: str) -> float | None:
    if key == "hypoglycaemia":
        if len(record["glucose"]) != len(SCHEDULE):
            return None
        threshold = OUTCOMES[key]["cutoff_mmol_l"]
        return float(any(number(value) < threshold for value in record["glucose"].values()))
    if key != "potassium_reduction":
        raise ValueError("unregistered endpoint")
    if record["potassium"] is None:
        return None
    return number(record["screen"]["potassium"]) - number(record["potassium"])


def summary(rows: dict[str, dict[str, Any]], eligible: list[str], unknown: list[str],
            key: str) -> dict[str, Any]:
    from statistics import fmean

    observed: dict[str, list[float]] = {arm: [] for arm in ARMS}
    missing = []
    for name in eligible:
        pair = [outcome(rows[name][arm], key) for arm in ARMS]
        if None in pair:
            missing.append(name)
            continue
        for arm, value in zip(ARMS, pair, strict=True):
            observed[arm].append(number(value))
    contrasts = [a - b for a, b in zip(*observed.values(), strict=True)]
    result: dict[str, Any] = {
        "unit": OUTCOMES[key]["unit"], "pairs": len(contrasts),
        "incomplete_pairs": missing, "prediction": None,
    }
    if contrasts:
        result["complete_pairs"] = {
            arm: {"mean": fmean(values), "min": min(values), "max": max(values)}
            for arm, values in {**observed, "difference": contrasts}.items()
        }
        if not missing and not unknown:
            result["prediction"] = fmean(contrasts)
    return result


def forecast(data: dict[str, Any]) -> dict[str, Any]:
    if (data["protocol_sha256"] != DIGEST or data["registration"] != REGISTRATION
            or data["engine"] != PROTOCOL["engine"]):
        raise ValueError("different registration or engine")
    rows = data["profiles"]
    frame = profiles()
    if set(rows) != set(frame) or len(rows) != FRAME["designed_n"]:
        raise ValueError("the full registered frame is required")
    unknown: list[str] = []
    excluded: dict[str, list[str]] = {}
    eligible: list[str] = []
    strata = {label: {level: 0 for level in levels} for label, levels in (
        ("age", [str(a) for a in FRAME["age_years"]]), ("sex", FRAME["sex"]),
        ("potassium", ["lower", "upper"]),
    )}
    diagnostics: dict[str, Any] = {}
    for name, profile in frame.items():
        arms = rows[name]
        if ARMS[0] not in arms or set(arms) - set(ARMS):
            raise ValueError("unexpected screening record")
        for arm, record in arms.items():
            check_arm(record)
            if record["warnings"] or record["arrests"] or record["status"] == "failed":
                diagnostics[f"{name}/{arm}"] = {
                    k: record[k] for k in ("warnings", "arrests", "failed_at", "failures")
                    if k in record
                }
        screen = arms[ARMS[0]]["screen"]
        if screen is None:
            unknown.append(name)
        elif reasons := exclusions(screen):
            excluded[name] = reasons
        else:
            if set(arms) != set(ARMS):
                raise ValueError("eligible profile needs both assignments")
            other = arms[ARMS[1]]["screen"]
            if other is not None and other != screen:
                raise ValueError("mismatched baseline")
            eligible.append(name)
            upper = screen["potassium"] >= FRAME["strata"]["potassium_gte"]
            strata["potassium"]["upper" if upper else "lower"] += 1
            strata["age"][str(profile["age"])] += 1
            strata["sex"][profile["sex"]] += 1
            continue
        if len(arms) != 1:
            raise ValueError("unscreened or ineligible profile assigned")
    no_fall = {}
    for arm in ARMS:
        reductions = [outcome(rows[name][arm], "potassium_reduction") for name in eligible]
        measured = [value for value in reductions if value is not None]
        no_fall[arm] = {"observed": len(measured), "no_fall": sum(v <= 0 for v in measured)}
    return {"screened": len(rows), "unknown": unknown, "excluded": excluded,
            "eligible": eligible, "strata": strata, "diagnostics": diagnostics,
            "potassium_response": no_fall, "outcomes": {
                k: summary(rows, eligible, unknown, k) for k in ENDPOINTS
            }}


def score(report: dict[str, Any], readout: dict[str, Any]) -> dict[str, Any]:
    """Adjudicate reviewed primary mITT contrasts in the protocol's units and order."""
    if readout.keys() - set(ENDPOINTS):
        raise ValueError("unregistered readout")
    rows: dict[str, Any] = {}
    for key in ENDPOINTS:
        prediction = report["outcomes"][key]["prediction"]
        if key not in readout:
            rows[key] = {"status": "pending"}
            continue
        result = readout[key]
        if not isinstance(result["source"], str) or not result["source"].strip():
            raise ValueError("provide the publication and locator")
        if "incompatible" in result:
            if not isinstance(result["incompatible"], str) or not result["incompatible"].strip():
                raise ValueError("explain why the result cannot be compared")
            rows[key] = {"status": "incompatible", "report": result}
            continue
        if (result["unit"] != OUTCOMES[key]["unit"]
                or result["contrast"] != OUTCOMES["contrast"]):
            raise ValueError("standardize the result to the registered units and order")
        estimate = number(result["estimate"])
        low, high = map(number, result["ci95"])
        if low > high:
            raise ValueError("invalid interval")
        if key == "hypoglycaemia" and not -1 <= estimate <= 1:
            raise ValueError("expected a risk difference")
        if prediction is None:
            rows[key] = {"status": "no_prediction", "report": result}
            continue
        agrees = (prediction > 0) - (prediction < 0) == (estimate > 0) - (estimate < 0)
        inside = low <= prediction <= high
        rows[key] = {"status": "hit" if inside and agrees else "miss", "report": result,
                     "absolute_error": abs(prediction - estimate), "sign": agrees,
                     "within_interval": inside}
    statuses = [item["status"] for item in rows.values()]
    hits, pending = statuses.count("hit"), statuses.count("pending")
    return {"hits": hits, "compared": hits + statuses.count("miss"), "pending": pending,
            "success": None if pending else hits >= OUTCOMES["successes_required"],
            "denominator": OUTCOMES["denominator"], "results": rows}


def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--readout", type=Path)
    args = parser.parse_args()
    try:
        raw = args.file.read_bytes()
        report = forecast(json.loads(raw, object_pairs_hook=unique))
        readout = {} if args.readout is None else json.loads(
            args.readout.read_bytes(), object_pairs_hook=unique)
        report["adjudication"] = score(report, readout)
        report["submission_sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(report, allow_nan=False, indent=2, sort_keys=True))
    except (ArithmeticError, KeyError, TypeError, ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
