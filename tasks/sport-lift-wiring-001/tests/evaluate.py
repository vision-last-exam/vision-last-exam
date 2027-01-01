"""Grade a single wiring permutation. The recording stays out of the grader."""
import argparse
import json
import stat
from decimal import Decimal, InvalidOperation
from pathlib import Path


def unique(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("duplicate key")
        obj[k] = v
    return obj


def invalid_constant(_):
    raise ValueError("non-JSON constant")


def evaluate(pred, gt):
    invalid = {"reward": 0, "valid": False}
    try:
        # Only read the submitted file. Do not follow links or open devices.
        if not stat.S_ISREG(pred.lstat().st_mode):
            return invalid
        submission = json.loads(
            pred.read_bytes().decode("utf-8-sig"),
            parse_constant=invalid_constant, object_pairs_hook=unique,
            parse_float=Decimal, parse_int=Decimal,
        )
        if type(submission) is not dict or set(submission) != {"sensors"}:
            return invalid
        values = submission["sensors"]
        if type(values) is not list or len(values) != 12:
            return invalid
        if any(type(x) is not Decimal or not x.is_finite() for x in values):
            return invalid
        if sorted(values) != list(range(1, 13)):
            return invalid
        wrong = [i for i, (v, t) in enumerate(zip(values, gt["sensors"]), 1) if v != t]
        return {"reward": int(not wrong), "valid": True, "matched": 12 - len(wrong),
                "wrong_positions": wrong}
    except (OSError, ValueError, TypeError, OverflowError, RecursionError, InvalidOperation):
        return invalid


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for flag in ("pred", "gt", "reward", "report"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.pred, json.loads(args.gt.read_bytes()))
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="ascii")
