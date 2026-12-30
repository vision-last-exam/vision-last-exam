#!/usr/bin/env python3
"""Evaluator for sport-basketball-shot-001 (binary exact match on all shots)."""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON key: {k!r}")
        obj[k] = v
    return obj


def _write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict[str, Any]) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8", newline="\n")
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def evaluate(gt_path: Path, pred_path: Path) -> tuple[int, dict[str, Any]]:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    expected: dict[str, str] = gt["answers"]
    expected_keys = list(expected.keys())
    allowed_values = set(gt.get("scoring", {}).get("allowed_values", ["make", "miss"]))
    min_correct = int(gt.get("min_correct", len(expected_keys)))

    report: dict[str, Any] = {
        "task_id": gt.get("task_id", "sport-basketball-shot-001"),
        "reward": 0,
        "correct": 0,
        "total": len(expected_keys),
        "min_correct": min_correct,
        "per_shot": {},
        "error": None,
    }

    if not pred_path.exists():
        report["error"] = f"prediction file not found: {pred_path}"
        return 0, report

    raw_text = pred_path.read_text(encoding="utf-8-sig")
    if not raw_text.strip():
        report["error"] = "prediction file is empty"
        return 0, report

    try:
        pred_obj = json.loads(raw_text, object_pairs_hook=_reject_duplicate_keys)
    except Exception as exc:
        report["error"] = f"invalid JSON: {exc}"
        return 0, report

    if not isinstance(pred_obj, dict):
        report["error"] = f"top-level JSON must be an object, got {type(pred_obj).__name__}"
        return 0, report

    if set(pred_obj.keys()) != {"shots"}:
        report["error"] = f"top-level keys must be exactly ['shots'], got {sorted(pred_obj.keys())}"
        return 0, report

    shots = pred_obj["shots"]
    if not isinstance(shots, dict):
        report["error"] = f"'shots' must be an object, got {type(shots).__name__}"
        return 0, report

    if set(shots.keys()) != set(expected_keys):
        missing = sorted(set(expected_keys) - set(shots.keys()))
        extra = sorted(set(shots.keys()) - set(expected_keys))
        report["error"] = f"shot key mismatch: missing={missing}, extra={extra}"
        return 0, report

    correct = 0
    for key in expected_keys:
        val = shots[key]
        if not isinstance(val, str):
            report["error"] = f"value for {key!r} must be a string, got {type(val).__name__}"
            return 0, report
        if val not in allowed_values:
            report["error"] = f"invalid value for {key!r}: {val!r} (allowed: {sorted(allowed_values)})"
            return 0, report
        ok = (val == expected[key])
        if ok:
            correct += 1
        report["per_shot"][key] = {
            "predicted": val,
            "correct": ok,
        }

    reward = 1 if correct >= min_correct else 0
    report["correct"] = correct
    report["reward"] = reward
    return reward, report


def main() -> int:
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    log_dir = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    tests_dir = Path(__file__).resolve().parent

    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", type=Path, default=tests_dir / "gt.json")
    ap.add_argument("--pred", type=Path, default=ws / "answer.json")
    ap.add_argument("--reward", type=Path, default=log_dir / "reward.txt")
    ap.add_argument("--report", type=Path, default=log_dir / "report.json")
    args = ap.parse_args()

    try:
        reward, report = evaluate(args.gt, args.pred)
    except Exception as exc:
        reward = 0
        report = {
            "task_id": "sport-basketball-shot-001",
            "reward": 0,
            "error": f"unexpected evaluation error: {exc}",
        }

    _write_outputs(args.reward, args.report, reward, report)
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
