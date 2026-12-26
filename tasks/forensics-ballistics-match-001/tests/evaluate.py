#!/usr/bin/env python3
"""Deterministic Harbor 1.4 evaluator for forensics-ballistics-match-001."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

VALID_FIREARMS = {"firearm_A", "firearm_B", "firearm_C", "firearm_D"}


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_map: dict[str, str] = gt["assignments"]
    min_correct = int(gt.get("min_correct", len(gt_map)))

    if not args.pred.exists():
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": f"Prediction file not found: {args.pred}"})
        return 0

    try:
        pred_data = json.loads(args.pred.read_text(encoding="utf-8"))
    except Exception as exc:
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": f"Malformed JSON: {exc}"})
        return 0

    if not isinstance(pred_data, dict) or not isinstance(pred_data.get("assignments"), dict):
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": "'assignments' must be a JSON object."})
        return 0

    pred_raw = pred_data["assignments"]
    if not all(isinstance(k, str) and isinstance(v, str) for k, v in pred_raw.items()):
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": "All keys and values in 'assignments' must be strings."})
        return 0

    pred_map = {k.strip(): v.strip() for k, v in pred_raw.items()}
    if len(pred_map) != len(pred_raw):
        write_outputs(args.reward, args.report, 0, {
            "pass": False, "error": "Duplicate assignment keys after whitespace normalization."
        })
        return 0
    if set(pred_map.keys()) != set(gt_map.keys()):
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": f"'assignments' keys must match {sorted(gt_map.keys())}."})
        return 0

    if not set(pred_map.values()).issubset(VALID_FIREARMS):
        write_outputs(args.reward, args.report, 0, {"pass": False, "error": f"Values must be in {sorted(VALID_FIREARMS)}."})
        return 0

    correct = sum(1 for k, v in gt_map.items() if pred_map.get(k) == v)
    total = len(gt_map)
    passed = correct >= min_correct
    reward = 1 if passed else 0
    write_outputs(
        args.reward,
        args.report,
        reward,
        {"pass": passed, "reward": reward, "correct": correct, "total": total, "min_correct": min_correct},
    )
    print(f"correct={correct}/{total} (min={min_correct}) -> reward={reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
