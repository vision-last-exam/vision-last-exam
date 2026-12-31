"""Strict binary grading of one jointly ordered crossing sheet."""
import argparse
import json
from pathlib import Path


def reject(_):
    raise ValueError("Invalid number")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key")
        result[key] = value
    return result


def permutation(xs, n):
    return (type(xs) is list and len(xs) == n
            and all(type(x) is int for x in xs)
            and sorted(xs) == list(range(1, n + 1)))


def evaluate(pred, gt):
    bad = {"reward": 0, "valid": False}
    try:
        ans = json.loads(pred.read_bytes().decode("utf-8-sig"), object_pairs_hook=unique,
                         parse_float=reject, parse_constant=reject)
    except (OSError, ValueError, RecursionError, OverflowError, TypeError):
        return bad
    if type(ans) is not dict or set(ans) != {"rows", "columns"}:
        return bad
    if not permutation(ans["rows"], 8) or not permutation(ans["columns"], 7):
        return bad
    mismatches = {
        key: [i + 1 for i, (a, b) in enumerate(zip(ans[key], gt[key])) if a != b]
        for key in ("rows", "columns")
    }
    return {"reward": int(ans == gt), "valid": True, "wrong_positions": mismatches}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for opt in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + opt, type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.pred, json.loads(args.gt.read_text(encoding="utf-8")))
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="utf-8")
