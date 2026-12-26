#!/usr/bin/env python3
"""Deterministic verifier for game-rubik-blind-001."""
import argparse
import json
import sys
from pathlib import Path

COLOR_MAP = {
    "W": "W", "WHITE": "W",
    "Y": "Y", "YELLOW": "Y",
    "R": "R", "RED": "R",
    "O": "O", "ORANGE": "O",
    "G": "G", "GREEN": "G",
    "B": "B", "BLUE": "B",
}


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def normalize_grid(grid):
    if not isinstance(grid, list) or len(grid) != 3:
        return None
    norm = []
    for row in grid:
        if not isinstance(row, list) or len(row) != 3:
            return None
        norm_row = []
        for val in row:
            if not isinstance(val, str):
                return None
            key = val.strip().upper()
            if key not in COLOR_MAP:
                return None
            norm_row.append(COLOR_MAP[key])
        norm.append(norm_row)
    return norm


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_grid = normalize_grid(gt_data["grid"])
    assert gt_grid is not None, "invalid gt grid"
    total_cells = 9

    report = {
        "task": "vle/game-rubik-blind-001",
        "target_face": "D",
        "gt_grid": gt_grid,
        "pred_grid": None,
        "valid_format": False,
        "matched_cells": 0,
        "total_cells": total_cells,
        "raw_accuracy": 0.0,
        "center_correct": False,
        "non_center_matched": 0,
        "exact_match": False,
        "continuous_score": 0.0,
        "passed": False,
        "reward": 0,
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
            pred_grid = normalize_grid(pred_data["grid"])
            report["pred_grid"] = pred_grid
            if pred_grid is not None:
                report["valid_format"] = True
                matched = sum(
                    1
                    for r in range(3)
                    for c in range(3)
                    if pred_grid[r][c] == gt_grid[r][c]
                )
                center_ok = (pred_grid[1][1] == gt_grid[1][1])
                non_center = matched - (1 if center_ok else 0)
                raw_acc = round(matched / float(total_cells), 6)
                report["matched_cells"] = matched
                report["raw_accuracy"] = raw_acc
                report["center_correct"] = center_ok
                report["non_center_matched"] = non_center
                report["exact_match"] = (matched == total_cells)
                report["continuous_score"] = raw_acc
            else:
                report["error"] = (
                    "field 'grid' must be a 3x3 2D array of valid color codes in {W, Y, R, O, G, B}"
                )
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'grid' 3x3 array of color codes"

    # VLE_BINARY_PASS_GATE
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
