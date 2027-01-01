#!/usr/bin/env python3
"""Evaluator for trans-odometry-track-001 (binary exact match on all 3 drives)."""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

TASK_ID = "trans-odometry-track-001"
REQUIRED_DRIVES = ["drive_01", "drive_02", "drive_03"]
VALID_MAPS = {f"map_{i:02d}" for i in range(1, 9)}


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
    gt_matches = gt["matches"]
    if set(gt_matches.keys()) != set(REQUIRED_DRIVES):
        raise ValueError("ground truth drive keys are malformed")

    report: dict[str, Any] = {
        "task_id": gt.get("task_id", TASK_ID),
        "reward": 0,
        "correct": 0,
        "total": len(REQUIRED_DRIVES),
        "per_drive": {},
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

    if set(pred_obj.keys()) != {"matches"}:
        report["error"] = f"top-level keys must be exactly ['matches'], got {sorted(pred_obj.keys())}"
        return 0, report

    matches = pred_obj["matches"]
    if not isinstance(matches, dict):
        report["error"] = f"'matches' must be an object, got {type(matches).__name__}"
        return 0, report

    if set(matches.keys()) != set(REQUIRED_DRIVES):
        missing = sorted(set(REQUIRED_DRIVES) - set(matches.keys()))
        extra = sorted(set(matches.keys()) - set(REQUIRED_DRIVES))
        report["error"] = f"drive key mismatch: missing={missing}, extra={extra}"
        return 0, report

    seen: set[str] = set()
    correct = 0
    for d in REQUIRED_DRIVES:
        entry = matches[d]
        if not isinstance(entry, dict):
            report["error"] = f"entry for {d!r} must be an object, got {type(entry).__name__}"
            return 0, report
        mid = entry.get("map_id")
        if not isinstance(mid, str) or mid not in VALID_MAPS:
            report["error"] = f"invalid map_id for {d!r}: {mid!r}"
            return 0, report
        if mid in seen:
            report["error"] = f"duplicate map_id: {mid!r}"
            return 0, report
        seen.add(mid)
        ok = mid == gt_matches[d]["map_id"]
        correct += int(ok)
        report["per_drive"][d] = {"predicted": mid, "correct": ok}

    reward = 1 if correct == len(REQUIRED_DRIVES) else 0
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
        report = {"task_id": TASK_ID, "reward": 0, "error": f"unexpected evaluation error: {exc}"}

    _write_outputs(args.reward, args.report, reward, report)
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
