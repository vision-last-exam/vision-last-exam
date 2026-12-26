#!/usr/bin/env python3
"""Deterministic verifier for comm-knob-drawing-001."""
import argparse
import json
import sys
from pathlib import Path


def unique_keys(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("duplicate JSON key")
    return out


KEYS = {"text"}


def parse(data):
    """Upper-case the text and drop whitespace."""
    if not isinstance(data["text"], str):
        raise ValueError("'text' must be a string")
    return "".join(data["text"].split()).upper()


def compare(answer, truth):
    row = list(range(len(truth) + 1))
    for i, a in enumerate(answer[:1000], 1):
        prev, row[0] = row[0], i
        for j, t in enumerate(truth, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (a != t))
    return {"edit_distance": row[-1]}



def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    report = {"task": "vle/comm-knob-drawing-001", "valid_format": False, "passed": False, "error": None}
    try:
        pred = json.loads(args.pred.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        if not isinstance(pred, dict) or set(pred) != KEYS:
            raise ValueError(f"answer must be a JSON object with exactly these keys: {sorted(KEYS)}")
        answer = parse(pred)
        report["valid_format"] = True
        report.update(compare(answer, parse(gt)))
        report["passed"] = answer == parse(gt)
    except (OSError, ValueError, RecursionError) as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"

    report["reward"] = int(report["passed"])
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
