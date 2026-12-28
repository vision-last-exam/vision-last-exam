#!/usr/bin/env python3
"""Deterministic exact-match verifier for comm-deception-detection-001."""
import argparse
import json
from pathlib import Path

KEYS = {f"play_{i}" for i in range(1, 9)}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def reject_number(_):
    raise ValueError("numeric value")


def read_labels(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a file")
    data = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=reject_number,
        parse_float=reject_number,
        parse_int=reject_number,
    )
    if type(data) is not dict or data.keys() != KEYS:
        raise ValueError("invalid play keys")
    if any(type(v) is not str or v not in ("truth", "lie") for v in data.values()):
        raise ValueError("invalid label")
    return data


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)

    # Missing or damaged reference data is a setup failure, never a model score.
    expected = read_labels(args.gt)
    try:
        reward = int(read_labels(args.pred) == expected)
        report = {"reward": reward}
    except (OSError, ValueError, RecursionError, OverflowError, MemoryError):
        reward = 0
        report = {"reward": 0, "error": "missing or invalid answer.json"}
    args.report.write_text(json.dumps(report) + "\n", encoding="utf-8")
    args.reward.write_text(f"{reward}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
