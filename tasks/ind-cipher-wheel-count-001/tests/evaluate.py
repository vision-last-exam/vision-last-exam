#!/usr/bin/env python3
"""Strict deterministic verifier for ind-cipher-wheel-count-001.

Reward is 1 iff /workspace/answer.json is a JSON object with exactly one key
"wheel_ticks" whose value is a six-element array of positive integers equal, in
order, to the ground-truth radial tick counts. Malformed input exits 0 with
reward 0.
"""
import argparse
import json
import sys
from pathlib import Path

TASK = "vle/ind-cipher-wheel-count-001"


def unique_object_fields(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        out[key] = value
    return out


def reject_constant(token):
    raise ValueError(f"non-finite JSON constant not allowed: {token}")


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report["reward"] = float(reward)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    expected = gt_data["expected_counts"]
    if (
        not isinstance(expected, list)
        or len(expected) != 6
        or any(not isinstance(x, int) or isinstance(x, bool) or x <= 0 for x in expected)
    ):
        raise RuntimeError("invalid ground-truth counts")

    report = {
        "task": TASK,
        "valid_format": False,
        "predicted_ticks": None,
        "expected_ticks": expected,
        "exact_match": False,
        "reward": 0.0,
        "error": None,
    }
    reward = 0

    if not args.pred.exists() or not args.pred.is_file():
        report["error"] = f"prediction file not found or not a file: {args.pred}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    try:
        text = args.pred.read_text(encoding="utf-8")
    except Exception as exc:
        report["error"] = f"cannot read UTF-8 prediction: {exc}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    if not text.strip():
        report["error"] = "empty prediction file"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    try:
        pred = json.loads(
            text,
            object_pairs_hook=unique_object_fields,
            parse_constant=reject_constant,
        )
    except Exception as exc:
        report["error"] = f"invalid JSON: {exc}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    if not isinstance(pred, dict):
        report["error"] = "top-level JSON value must be an object"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    if set(pred.keys()) != {"wheel_ticks"}:
        report["error"] = f"top-level keys must be exactly ['wheel_ticks']; got {sorted(pred.keys())}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    raw = pred["wheel_ticks"]
    if not isinstance(raw, list) or len(raw) != 6:
        report["error"] = "'wheel_ticks' must be a JSON array of exactly six integers"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    counts = []
    for idx, val in enumerate(raw):
        if not isinstance(val, int) or isinstance(val, bool):
            report["error"] = f"wheel_ticks[{idx}] must be an integer, got {type(val).__name__}"
            write_outputs(args.reward, args.report, 0, report)
            return 0
        if val <= 0:
            report["error"] = f"wheel_ticks[{idx}] must be a positive integer"
            write_outputs(args.reward, args.report, 0, report)
            return 0
        counts.append(val)

    report["valid_format"] = True
    report["predicted_ticks"] = counts
    report["exact_match"] = counts == expected
    if report["exact_match"]:
        reward = 1
    else:
        report["error"] = "counts do not exactly match the six ground-truth tick counts in order"
    write_outputs(args.reward, args.report, reward, report)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # pragma: no cover - handled as verifier error by test.sh
        print(f"evaluate.py internal error: {exc}", file=sys.stderr)
        sys.exit(2)
