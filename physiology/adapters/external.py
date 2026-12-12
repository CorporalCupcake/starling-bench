"""Collect profiles from the registered C++ adapter, never from model log prose."""

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

STUDY = Path(__file__).resolve().parents[1]
SOURCES = {"BioGears": "biogears", "Pulse": "pulse"}
SIGNALS = ("hr", "sbp", "dbp", "map", "co", "sv")
ERRORS = {2: "invalid_input", 3: "initialisation", 4: "rest", 5: "product",
          6: "infusion", 7: "during_infusion", 8: "exception"}


def diagnostics(lines: list[str]) -> dict[str, list[str]]:
    """Retain model time, severity and order. Drop calendar timestamps."""
    warnings, events = [], []
    started = False
    for line in lines:
        if line.startswith("START "):
            started = True
        message = re.sub(r"^\d{4}-\d\d-\d\d \d\d:\d\d(:\d\d)?\s+", "", line).strip()
        if re.match(r"^(?:\[|<)(?:WARN(?:ING)?|ERR(?:OR)?|FATAL)(?:\]|>)", message):
            warnings.append(message)
        elif message.startswith(("[INFO]", "<INFO>")) and (
            "[Event" in message or started and "[Action]" not in message
            and "[Final SimTime" not in message
        ):
            events.append(message)
    return {"warnings": warnings, "events": events}


def parse(lines: list[str], exposure: dict[str, Any]) -> dict[str, Any]:
    header, = (line.split() for line in lines if line.startswith("START "))
    start, dt = map(float, header[1:])
    if not math.isfinite(start) or not math.isfinite(dt) or dt <= 0:
        raise ValueError("invalid clock")
    print(json.dumps({"start_s": start, "step_s": dt}), file=sys.stderr)
    result: dict[str, Any] = {"status": "ok", **diagnostics(lines)}
    previous = start
    samples = [line.split() for line in lines if line.startswith("SAMPLE ")]
    for words, phase, minutes in zip(samples, ("before", "after"),
                                    (exposure["rest_min"], exposure["duration_min"]), strict=True):
        _, name, second, *measurements = words
        if name != phase:
            raise ValueError(f"expected {phase}, found {name}")
        elapsed = float(second) - previous
        # Compare the elapsed seconds to the registered frame, allowing only the
        # roundoff accumulated across the reported native time steps.
        steps = round(60 * minutes / dt)
        tolerance = steps * math.ulp(float(second))
        if (not math.isfinite(elapsed) or tolerance >= dt / 2
                or abs(elapsed - 60 * minutes) > tolerance):
            raise ValueError(f"{phase}: unexpected elapsed seconds {elapsed}")
        previous = float(second)
        result[name] = {key: value if math.isfinite(value) else None
                        for key, value in zip(SIGNALS, map(float, measurements), strict=True)}
    return result


def collect(model: str, binary: Path, runtime: Path, source: Path, logs: Path) -> dict[str, Any]:
    raw = (STUDY / "protocols/saline-v1.json").read_bytes()
    protocol = json.loads(raw)
    version = next(c for c in protocol["comparators"] if c["name"] == model)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True)
    if commit.strip() != version["release"]:
        raise ValueError("source does not match registration")
    subprocess.run(["git", "diff", "--exit-code", "--quiet", "HEAD"], cwd=source, check=True)
    logs.mkdir(parents=True, exist_ok=False)
    results: dict[str, Any] = {}
    exposure = protocol["exposure"]
    for group in protocol["groups"]:
        for person in group["profiles"]:
            key = person["id"]
            args = [person[k] for k in ("sex", "age_years", "height_cm", "weight_kg")]
            args += [exposure[k] for k in ("rest_min", "volume_ml", "duration_min")]
            start = time.monotonic()
            outcome = subprocess.run([str(binary.resolve())], cwd=runtime, text=True,
                                     input=" ".join(map(str, args)) + "\n",
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
            report = logs / f"{key}.log"
            report.write_text(outcome.stdout)
            if model == "BioGears" and (log := runtime / "saline-bio.log").exists():
                log.rename(logs / f"{key}.native.log")
            print(json.dumps({"profile": key, "exit": outcome.returncode,
                              "seconds": time.monotonic() - start}), file=sys.stderr, flush=True)
            lines = outcome.stdout.splitlines()
            if outcome.returncode:
                reason = ERRORS.get(outcome.returncode, "engine_failure")
                results[key] = {"status": "failed", "reason": reason, **diagnostics(lines)}
            else:
                results[key] = parse(lines, exposure)
    return {**version, "protocol_sha256": hashlib.sha256(raw).hexdigest(), "profiles": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=SOURCES)
    parser.add_argument("binary", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("logs", type=Path)
    args = parser.parse_args()
    result = collect(args.name, args.binary, args.runtime, args.source, args.logs)
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
