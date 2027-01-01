#!/usr/bin/env python3
"""Offline, strict binary verifier."""
import argparse
from fractions import Fraction
import json
import math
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


def score_channel(estimate, exposure):
    if type(estimate) is not list or len(estimate) != 24:
        raise ValueError("expected 24 samples")
    quiet = sorted(exposure[:3]+exposure[-3:])
    twice_base = quiet[2]+quiet[3]
    error = energy = 0
    for p, q in zip(estimate, exposure):
        integer(p, 0, 1000)
        numerator = 1000*max(0, twice_base-2*q)
        error += (p*twice_base-numerator)**2
        energy += numerator**2
    return Fraction(error, twice_base**2), Fraction(energy, twice_base**2)


def grade(pred, truth):
    keys(pred, {"passes"})
    answers, targets = pred["passes"], truth["passes"]
    keys(answers, targets)
    total_error = total_energy = 0
    checks = {}
    for tag, target in targets.items():
        row = answers[tag]
        keys(row, {"direction", "frame", "upper", "lower"})
        if row["direction"] not in ("up", "down"):
            raise ValueError("unknown direction")
        integer(row["frame"], 0, 23)
        error = energy = 0
        for zone in ("upper", "lower"):
            e, t = score_channel(row[zone], target[zone])
            error += e
            energy += t
        total_error += error
        total_energy += energy
        correct = row["direction"] == target["direction"]
        delta = abs(row["frame"]-target["frame"])
        checks[tag] = {
            "direction_correct": correct,
            "frame_error": delta,
            "relative_error": math.sqrt(error/energy),
            "passed": correct and delta <= 2 and 25*error <= 9*energy,
        }
    hits = sum(c["passed"] for c in checks.values())
    passed = hits == len(targets) and 25*total_error <= 4*total_energy
    return {"reward": int(passed), "valid_format": True, "local_passes": hits,
            "joint_relative_error": math.sqrt(total_error/total_energy), "per_query": checks}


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
