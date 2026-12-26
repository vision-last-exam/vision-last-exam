#!/usr/bin/env python3
"""Verifier for geo-petrography-xpl-001 (Harbor 1.4 strict binary reward)."""

import argparse
import json
import math
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


def is_valid_number(val) -> bool:
    if isinstance(val, bool) or not isinstance(val, (int, Decimal)):
        return False
    # Bound exponent expansion before converting untrusted decimals to ratios.
    if isinstance(val, Decimal) and (not val.is_finite() or abs(val.as_tuple().exponent) > 1000):
        return False
    try:
        return math.isfinite(float(val))
    except OverflowError:
        return False


def circular_error_deg(pred_deg: float, gt_deg: float) -> float:
    diff = (pred_deg - gt_deg + 180.0) % 360.0 - 180.0
    return abs(diff)


def fail_result(reason: str, reward_path: Path, report_path: Path) -> None:
    report = {
        "task": "geo-petrography-xpl-001",
        "reward": 0,
        "continuous_score": 0.0,
        "error": reason,
    }
    reward_path.write_text("0\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"FAIL: {reason}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True)
    parser.add_argument("--pred", required=True)
    parser.add_argument("--reward", required=True)
    parser.add_argument("--report", required=True)
    args = parser.parse_args()

    gt_path = Path(args.gt)
    pred_path = Path(args.pred)
    reward_path = Path(args.reward)
    report_path = Path(args.report)

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_views = gt["views"]
    th = gt["thresholds"]
    max_dist_sq = Fraction(str(th["max_pos_err_px"])) ** 2
    valid_slides = {"slide_01.png", "slide_02.png", "slide_03.png", "slide_04.png"}

    if not pred_path.is_file():
        fail_result(f"Prediction file not found: {pred_path}", reward_path, report_path)
        return 0

    try:
        pred = json.loads(pred_path.read_text(encoding="utf-8"), parse_float=Decimal)
    except Exception as exc:
        fail_result(f"Malformed JSON in {pred_path}: {exc}", reward_path, report_path)
        return 0

    if not isinstance(pred, dict) or not isinstance(pred.get("views"), dict):
        fail_result("Top-level JSON must be an object with a 'views' object.", reward_path, report_path)
        return 0

    pred_views = pred["views"]
    expected_keys = set(gt_views.keys())
    provided_keys = set(pred_views.keys())
    if provided_keys != expected_keys:
        missing = sorted(expected_keys - provided_keys)
        extra = sorted(provided_keys - expected_keys)
        fail_result(f"View key mismatch (missing={missing[:5]}, extra={extra[:5]}).", reward_path, report_path)
        return 0

    per_view = {}
    pass_count = 0
    slide_hits = 0
    pos_errs = []
    rot_errs = []

    for vname in sorted(expected_keys):
        entry = pred_views[vname]
        if not isinstance(entry, dict):
            fail_result(f"Entry for {vname} must be a JSON object.", reward_path, report_path)
            return 0
        for k in ("slide", "center_x", "center_y", "rotation_deg"):
            if k not in entry:
                fail_result(f"Missing field '{k}' in {vname}.", reward_path, report_path)
                return 0
        sl = entry["slide"]
        cx, cy, rot = entry["center_x"], entry["center_y"], entry["rotation_deg"]
        if not isinstance(sl, str) or sl not in valid_slides:
            fail_result(f"Invalid slide '{sl}' in {vname}.", reward_path, report_path)
            return 0
        if not (is_valid_number(cx) and is_valid_number(cy) and is_valid_number(rot)):
            fail_result(f"center_x/center_y/rotation_deg in {vname} must be finite numbers.", reward_path, report_path)
            return 0

        g = gt_views[vname]
        sl_ok = (sl == g["slide"])
        # Compare exact squared distances. Use hypot only for diagnostics.
        dx = Fraction(cx) - Fraction(str(g["center_x"]))
        dy = Fraction(cy) - Fraction(str(g["center_y"]))
        pe = math.hypot(dx, dy) if sl_ok else 9999.0
        re_deg = circular_error_deg(float(rot), float(g["rotation_deg"])) if sl_ok else 180.0
        ok = sl_ok and dx * dx + dy * dy <= max_dist_sq and re_deg <= float(th["max_rot_err_deg"])
        if sl_ok:
            slide_hits += 1
            pos_errs.append(pe)
            rot_errs.append(re_deg)
        if ok:
            pass_count += 1
        per_view[vname] = {
            "pass": ok,
            "slide_match": sl_ok,
            "pos_err_px": round(pe, 2) if sl_ok else None,
            "rot_err_deg": round(re_deg, 2) if sl_ok else None,
        }

    total = len(expected_keys)
    continuous_score = pass_count / total
    reward = 1 if pass_count >= int(th["min_pass_count"]) else 0

    report = {
        "task": "geo-petrography-xpl-001",
        "reward": reward,
        "continuous_score": round(continuous_score, 4),
        "pass_count": pass_count,
        "total_views": total,
        "slide_accuracy": round(slide_hits / total, 4),
        "mean_pos_err_px_on_correct_slide": round(sum(pos_errs) / len(pos_errs), 2) if pos_errs else None,
        "mean_rot_err_deg_on_correct_slide": round(sum(rot_errs) / len(rot_errs), 2) if rot_errs else None,
        "thresholds": th,
        "per_view": per_view,
    }
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"pass={pass_count}/{total} slide_acc={slide_hits}/{total} -> reward={reward}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
