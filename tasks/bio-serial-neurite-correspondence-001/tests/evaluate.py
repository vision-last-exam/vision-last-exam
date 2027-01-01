"""Deterministic offline verifier."""

import argparse
import json
from pathlib import Path


def distinct(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def invalid(_):
    raise ValueError("nonfinite value")


def score(gt, out):
    if type(out) is not dict or out.keys() != gt.keys():
        raise ValueError("wrong key set")
    errors = {}
    for key, truth in gt.items():
        row = out[key]
        if type(row) is not list or len(row) != len(truth):
            raise ValueError("length")
        if any(type(v) is not int or not 1000 <= v < 65000 for v in row):
            raise ValueError("invalid endpoint ID")
        wrong = [i + 1 for i in range(2) if row[i] != truth[i]]
        if wrong:
            errors[key] = wrong
    return dict(
        reward=int(not errors),
        matched=len(gt) - len(errors),
        total=len(gt),
        incorrect_positions_1_based=errors,
    )


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    truth = json.loads(args.gt.read_text(encoding="utf-8"))
    try:
        answer = json.loads(
            args.pred.read_text(encoding="utf-8"),
            object_pairs_hook=distinct,
            parse_constant=invalid,
        )
        result = score(truth, answer)
    except (OSError, ValueError, RecursionError, OverflowError, TypeError):
        result = {"reward": 0, "error": "Invalid or missing submission"}
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
