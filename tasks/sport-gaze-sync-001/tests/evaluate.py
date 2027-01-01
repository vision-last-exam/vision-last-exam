"""Strict, offline, binary scoring for a pair of media timestamps."""

import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate member")
        obj[key] = value
    return obj


def bad_constant(_):
    raise ValueError("non-finite token")


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
        parse_int=Decimal,
        parse_float=Decimal,
        parse_constant=bad_constant,
    )


def judge(gt, pred_path):
    try:
        obj = read_json(pred_path)
        if type(obj) is not dict or set(obj) != {"start_seconds", "last_apex_seconds"}:
            return 0, "schema"
        start, apex = obj["start_seconds"], obj["last_apex_seconds"]
        if any(type(x) is not Decimal or not x.is_finite() for x in (start, apex)):
            return 0, "number"
        if not (
            0 <= start <= gt["max_start"] and start <= apex < gt["reference_duration"]
        ):
            return 0, "range"
        # Compare with exact precomputed decimal endpoints. Never round a submitted number.
        if not (
            gt["start_min"] <= start <= gt["start_max"]
            and gt["apex_min"] <= apex <= gt["apex_max"]
        ):
            return 0, "timing"
        # Both values are now bounded near the target, so rational conversion
        # cannot allocate a huge integer for a pathological exponent.
        from fractions import Fraction

        if Fraction(apex) >= Fraction(start) + Fraction(gt["duration"]):
            return 0, "outside_window"
        return 1, "match"
    except (OSError, ValueError, OverflowError, InvalidOperation, RecursionError):
        return 0, "invalid_answer"


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    reward, reason = judge(read_json(args.gt), args.pred)
    args.report.write_text(
        json.dumps({"reward": reward, "reason": reason}) + "\n", encoding="utf-8"
    )
    args.reward.write_text(str(reward) + "\n", encoding="ascii")
    print("verdict", reward, reason)


if __name__ == "__main__":
    main()
