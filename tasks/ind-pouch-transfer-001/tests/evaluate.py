#!/usr/bin/env python3
"""Offline, strict binary verifier."""
import argparse
import json
from pathlib import Path
import stat


def unique(pairs):
    item = dict(pairs)
    if len(item) != len(pairs):
        raise ValueError("duplicate key")
    return item


def reject(value):
    raise ValueError("expected standard JSON with integer numbers")


def keys(obj, expected):
    if type(obj) is not dict or obj.keys() != set(expected):
        raise ValueError("incorrect fields or IDs")


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("expected integer in range")


def load_answer(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
        raise ValueError("expected regular JSON file up to 65536 bytes")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=reject, parse_float=reject)


def grade(pred, truth):
    keys(pred, {"cycles"})
    answers, targets = pred["cycles"], truth["cycles"]
    keys(answers, targets)
    allowed = {field: {row[field] for row in targets.values()}
               for field in ("flight", "place", "sound")}
    checks = {}
    for tag, target in targets.items():
        row = answers[tag]
        keys(row, {"flight", "place", "sound", "pickup_ms", "placement_ms"})
        result = {}
        for field, remaining in allowed.items():
            value = row[field]
            if type(value) is not str or value not in remaining:
                raise ValueError("unknown or repeated assignment")
            remaining.remove(value)
            result[field+"_correct"] = value == target[field]
        passed = all(result.values())
        for stage in ("pickup", "placement"):
            time = row[stage+"_ms"]
            integer(time, 0, 8000)
            # 24 samples per millisecond. Compare in samples before formatting.
            delta = abs(24*time-target[stage+"_sample"])
            result[stage+"_error_ms"] = delta/24
            passed = passed and delta <= 70*24
        checks[tag] = {**result, "passed": passed}
    hits = sum(c["passed"] for c in checks.values())
    return {"reward": int(hits == len(targets)), "valid_format": True,
            "correct_cycles": hits, "per_query": checks}


def main():
    parser = argparse.ArgumentParser()
    for name in ("pred", "gt", "reward", "report"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    truth = json.loads(args.gt.read_text(encoding="utf-8"), object_pairs_hook=unique)
    try:
        result = grade(load_answer(args.pred), truth)
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        result = {"reward": 0, "valid_format": False, "error": str(exc)[:180]}
    args.report.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"])+"\n", encoding="ascii")


if __name__ == "__main__":
    main()
