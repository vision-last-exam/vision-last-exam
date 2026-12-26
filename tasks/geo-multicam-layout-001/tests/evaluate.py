#!/usr/bin/env python3
"""Deterministic Harbor 1.4 evaluator for geo-multicam-layout-001."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def unique_object_fields(pairs: list[tuple[str, object]]) -> dict:
    """Reject duplicate literal JSON fields before the decoder drops them."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_map: dict[str, str] = gt["mapping"]
    expected_keys = set(gt_map.keys())
    expected_vals = set(gt_map.values())

    if not args.pred.exists():
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": f"Prediction file not found: {args.pred}"})
        return 0

    try:
        pred_data = json.loads(args.pred.read_text(encoding="utf-8"), object_pairs_hook=unique_object_fields)
    except Exception as exc:
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": f"Malformed JSON in {args.pred}: {exc}"})
        return 0

    if not isinstance(pred_data, dict) or not isinstance(pred_data.get("mapping"), dict):
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": "'mapping' must be a JSON object."})
        return 0

    pred_raw = pred_data["mapping"]
    if not all(isinstance(k, str) and isinstance(v, str) for k, v in pred_raw.items()):
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": "All keys and values in 'mapping' must be strings."})
        return 0

    pred_map = {}
    for k, v in pred_raw.items():
        key = k.strip()
        if key in pred_map:
            write_outputs(args.reward, args.report, 0, {
                "pass": False, "error": f"Duplicate normalized photo key: {key!r}."
            })
            return 0
        pred_map[key] = v.strip()
    if set(pred_map.keys()) != expected_keys:
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": f"'mapping' keys must match {sorted(expected_keys)}."})
        return 0

    if len(set(pred_map.values())) != len(expected_vals) or set(pred_map.values()) != expected_vals:
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": f"'mapping' values must be a bijection of {sorted(expected_vals)}."})
        return 0

    correct = sum(1 for k, v in gt_map.items() if pred_map.get(k) == v)
    total = len(gt_map)
    passed = correct == total
    reward = 1 if passed else 0
    write_outputs(
        args.reward,
        args.report,
        reward,
        {"pass": passed, "reward": reward, "correct": correct, "total": total},
    )
    print(f"exact_bijection={correct}/{total} -> reward={reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
