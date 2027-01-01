#!/usr/bin/env python3
"""Deterministic binary verifier for bio-qpi-celldeath-kinematics-001."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

VALID_FATES = {"apoptosis", "necrosis", "survival"}
REQ_KEYS = {"fate", "death_frame"}
EPS = 1e-9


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


def is_num(x) -> bool:
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        return False
    try:
        return math.isfinite(float(x))
    except (OverflowError, ValueError):
        return False


def safe_round(val: float, ndigits: int) -> float:
    if not math.isfinite(val) or abs(val) > 1e100:
        return 1e100
    return round(val, ndigits)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_blob = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_preds = gt_blob["predictions"]
    min_matched = int(gt_blob["min_matched_cells"])
    frame_tol = float(gt_blob["death_frame_tol"])
    max_frame = float(int(gt_blob["n_frames"]) - 1)
    expected_keys = sorted(gt_preds.keys())

    report = {
        "task": "vle/bio-qpi-celldeath-kinematics-001",
        "valid_format": False,
        "fate_correct_count": 0,
        "full_item_correct_count": 0,
        "min_matched_required": min_matched,
        "total": len(expected_keys),
        "per_cell": {},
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
                    for k in expected_keys:
                        it = raw[k]
                        if not isinstance(it, dict) or set(it.keys()) != REQ_KEYS:
                            fmt_err = f"{k}: must have exact keys {sorted(REQ_KEYS)}"
                            break
                        f_val = it["fate"]
                        df_val = it["death_frame"]
                        if not (isinstance(f_val, str) and f_val in VALID_FATES):
                            fmt_err = f"{k}: fate must be one of {sorted(VALID_FATES)}"
                            break
                        if f_val == "survival":
                            if df_val is not None:
                                fmt_err = f"{k}: death_frame must be null when fate is 'survival'"
                                break
                        else:
                            if not is_num(df_val) or not (-EPS <= float(df_val) <= max_frame + EPS):
                                fmt_err = f"{k}: death_frame must be a finite number in [0, {int(max_frame)}] when fate is {f_val!r}"
                                break

                    if fmt_err is not None:
                        report["error"] = fmt_err
                    else:
                        try:
                            report["valid_format"] = True
                            f_ok_cnt, full_ok_cnt = 0, 0
                            for k in expected_keys:
                                p, g = raw[k], gt_preds[k]
                                f_ok = p["fate"] == g["fate"]
                                if g["fate"] == "survival":
                                    t_ok = (p["fate"] == "survival" and p["death_frame"] is None)
                                    f_err = None
                                else:
                                    if p["death_frame"] is None:
                                        t_ok = False
                                        f_err = None
                                    else:
                                        f_err = abs(float(p["death_frame"]) - float(g["death_frame"]))
                                        t_ok = f_ok and (f_err <= frame_tol + EPS)
                                f_ok_cnt += int(f_ok)
                                full_ok_cnt += int(t_ok)
                                report["per_cell"][k] = {
                                    "passed": t_ok,
                                    "fate_ok": f_ok,
                                    "frame_err": safe_round(f_err, 3) if f_err is not None else None,
                                }
                            report["fate_correct_count"] = f_ok_cnt
                            report["full_item_correct_count"] = full_ok_cnt
                            report["continuous_score"] = round(full_ok_cnt / len(expected_keys), 6)
                            report["passed"] = full_ok_cnt >= min_matched
                            report["reward"] = 1 if report["passed"] else 0
                        except (ArithmeticError, ValueError) as exc:
                            report["valid_format"] = False
                            report["passed"] = False
                            report["reward"] = 0
                            report["error"] = f"numeric error: {exc}"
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
