#!/usr/bin/env python3
"""Deterministic verifier for game-15puzzle-blind-001."""
import argparse
import json
import sys
from pathlib import Path


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def is_valid_grid(grid) -> bool:
    if not isinstance(grid, list) or len(grid) != 4:
        return False
    for row in grid:
        if not isinstance(row, list) or len(row) != 4:
            return False
        for val in row:
            if not isinstance(val, int) or isinstance(val, bool) or not (0 <= val <= 15):
                return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_grid = gt_data["grid"]
    assert is_valid_grid(gt_grid), "invalid gt grid"

    report = {
        "task": "vle/game-15puzzle-blind-001",
        "gt_grid": gt_grid,
        "pred_grid": None,
        "valid_format": False,
        "is_valid_permutation": False,
        "matched_cells": 0,
        "total_cells": 16,
        "exact_match": False,
        "reward": 0.0,
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred_data = json.loads(
                args.pred.read_text(encoding="utf-8"), object_pairs_hook=unique_keys
            )
        except Exception as e:
            pred_data = None
            report["error"] = f"invalid JSON: {e}"

        if isinstance(pred_data, dict) and "grid" in pred_data:
            pred_grid = pred_data["grid"]
            report["pred_grid"] = pred_grid
            if is_valid_grid(pred_grid):
                report["valid_format"] = True
                flat_pred = [v for row in pred_grid for v in row]
                report["is_valid_permutation"] = (sorted(flat_pred) == list(range(16)))
                matched = sum(
                    1
                    for r in range(4)
                    for c in range(4)
                    if pred_grid[r][c] == gt_grid[r][c]
                )
                reward = round(matched / 16.0, 6)
                report["matched_cells"] = matched
                report["exact_match"] = (matched == 16)
                report["reward"] = reward
            else:
                report["error"] = (
                    "field 'grid' must be a 4x4 2D array of integers in [0, 15]"
                )
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'grid' 4x4 integer array"

    # VLE_BINARY_PASS_GATE
    report["continuous_score"] = report["reward"]
    report["passed"] = bool(report.get("valid_format") and report.get("exact_match"))
    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
