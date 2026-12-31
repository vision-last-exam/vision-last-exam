#!/usr/bin/env python3
"""Deterministic binary verifier for bio-multichannel-mosaic-001."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

VALID_BOARDS = {"B1", "B2", "B3"}
VALID_ROWS = {0, 1, 2, 3}
VALID_COLS = {0, 1, 2, 3}
VALID_ROTS = {0, 90, 180, 270}
REQ_KEYS = {"board_id", "row", "col", "mirrored", "rot_cw_deg"}


def unique_object_fields(pairs):
    result = {}
    seen_stripped = {}
    for key, value in pairs:
        stripped = key.strip()
        if key in result or stripped in seen_stripped:
            raise ValueError(f"duplicate or whitespace-colliding JSON object key: {key!r}")
        result[key] = value
        seen_stripped[stripped] = key
    return result


def reject_non_finite(val: str):
    raise ValueError(f"non-finite JSON constant not allowed: {val}")


def is_exact_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_blob = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_preds = gt_blob["predictions"]
    min_matched = int(gt_blob["min_matched_tiles"])
    expected_keys = sorted(gt_preds.keys())

    report = {
        "task": "vle/bio-multichannel-mosaic-001",
        "valid_format": False,
        "bijective_slots": False,
        "cell_correct_count": 0,
        "full_pose_correct_count": 0,
        "min_matched_required": min_matched,
        "total": len(expected_keys),
        "reward": 0,
        "continuous_score": 0.0,
        "passed": False,
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred_data = json.loads(
                args.pred.read_text(encoding="utf-8"),
                object_pairs_hook=unique_object_fields,
                parse_constant=reject_non_finite,
            )
        except Exception as exc:
            pred_data = None
            report["error"] = f"invalid JSON: {exc}"

        if isinstance(pred_data, dict):
            if set(pred_data.keys()) != {"predictions"}:
                report["error"] = f"top-level JSON must contain only 'predictions', got: {sorted(pred_data.keys())}"
            elif not isinstance(pred_data.get("predictions"), dict):
                report["error"] = "'predictions' must be a JSON object"
            else:
                raw = pred_data["predictions"]
                if set(raw.keys()) != set(expected_keys):
                    report["error"] = f"prediction keys must match {expected_keys} exactly"
                else:
                    fmt_err = None
                    slots = []
                    for k in expected_keys:
                        it = raw[k]
                        if not isinstance(it, dict) or set(it.keys()) != REQ_KEYS:
                            fmt_err = f"{k}: must contain exact keys {sorted(REQ_KEYS)}"
                            break
                        b = it["board_id"]
                        r = it["row"]
                        c = it["col"]
                        m = it["mirrored"]
                        rot = it["rot_cw_deg"]
                        if not (isinstance(b, str) and b in VALID_BOARDS):
                            fmt_err = f"{k}: board_id must be in {sorted(VALID_BOARDS)}"
                            break
                        if not (is_exact_int(r) and r in VALID_ROWS and is_exact_int(c) and c in VALID_COLS):
                            fmt_err = f"{k}: row and col must be integers in 0..3"
                            break
                        if r == 0 and c == 0:
                            fmt_err = f"{k}: seed cell (0, 0) cannot be assigned to a free tile"
                            break
                        if not isinstance(m, bool):
                            fmt_err = f"{k}: mirrored must be a boolean"
                            break
                        if not (is_exact_int(rot) and rot in VALID_ROTS):
                            fmt_err = f"{k}: rot_cw_deg must be in {sorted(VALID_ROTS)}"
                            break
                        slots.append((b, r, c))

                    if fmt_err is not None:
                        report["error"] = fmt_err
                    else:
                        report["valid_format"] = True
                        if len(set(slots)) != len(expected_keys):
                            report["error"] = "assigned (board_id, row, col) slots do not form a 1-to-1 bijection across the 45 non-seed cells"
                        else:
                            report["bijective_slots"] = True
                            cell_ok, pose_ok = 0, 0
                            for k in expected_keys:
                                p, g = raw[k], gt_preds[k]
                                c_match = (p["board_id"] == g["board_id"]) and (p["row"] == g["row"]) and (p["col"] == g["col"])
                                p_match = c_match and (p["mirrored"] == g["mirrored"]) and (p["rot_cw_deg"] == g["rot_cw_deg"])
                                cell_ok += int(c_match)
                                pose_ok += int(p_match)
                            report["cell_correct_count"] = cell_ok
                            report["full_pose_correct_count"] = pose_ok
                            report["continuous_score"] = round(pose_ok / len(expected_keys), 6)
                            report["passed"] = pose_ok >= min_matched
                            report["reward"] = 1 if report["passed"] else 0
        elif report["error"] is None:
            report["error"] = "JSON root must be an object"

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
