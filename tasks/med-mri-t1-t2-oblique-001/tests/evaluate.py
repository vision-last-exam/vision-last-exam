#!/usr/bin/env python3
"""Verifier for med-mri-t1-t2-oblique-001 (Harbor 1.4 strict binary 4-DoF circular registration)."""

import argparse
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path

ZERO = Decimal("0")
THREE_SIXTY = Decimal("360")
MAX_ABS_COORD = Decimal("1000000")


def strict_object_pairs_hook(pairs):
    obj = {}
    seen_stripped = set()
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        ks = k.strip()
        if ks in seen_stripped:
            raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
        seen_stripped.add(ks)
        obj[k] = v
    return obj


def reject_nonfinite(val: str):
    raise ValueError(f"Non-standard JSON numeric constant not allowed: {val!r}")


def parse_bounded_decimal(val, lo: Decimal, hi: Decimal, hi_inclusive: bool = True):
    if isinstance(val, bool) or not isinstance(val, Decimal):
        return None
    if not val.is_finite():
        return None
    try:
        if val < lo:
            return None
        if hi_inclusive:
            if val > hi:
                return None
        else:
            if val >= hi:
                return None
    except (InvalidOperation, ArithmeticError):
        return None
    return val


def circular_error_decimal(pred_deg: Decimal, gt_deg: Decimal) -> Decimal:
    """Exact circular distance in [0, 180] for normalized angles in [0, 360)."""
    diff = abs(pred_deg - gt_deg)
    comp = THREE_SIXTY - diff
    return diff if diff <= comp else comp


def fail_result(reason: str, reward_path: Path, report_path: Path) -> None:
    report = {
        "task": "med-mri-t1-t2-oblique-001",
        "reward": 0,
        "continuous_score": 0.0,
        "pass_count": 0,
        "parent_hits": 0,
        "total_count": 0,
        "is_valid_bijection": False,
        "error": reason,
    }
    reward_path.write_text("0\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print("FAIL:", reason.encode("ascii", "backslashreplace").decode("ascii"))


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

    gt = json.loads(
        gt_path.read_text(encoding="utf-8"),
        parse_float=Decimal,
        parse_int=Decimal,
    )
    gt_matches = gt["matches"]
    th = gt["thresholds"]
    max_pos = Decimal(str(th["max_pos_err_px"]))
    max_pos_sq = max_pos * max_pos
    max_rot = Decimal(str(th["max_rot_err_deg"]))

    expected_queries = set(gt_matches.keys())
    expected_parents = {v["parent"] for v in gt_matches.values()}
    total = len(expected_queries)

    if not pred_path.is_file():
        fail_result(f"Prediction file not found: {pred_path}", reward_path, report_path)
        return 0

    try:
        raw_text = pred_path.read_text(encoding="utf-8")
        if not raw_text.strip():
            raise ValueError("Empty prediction file")
        pred = json.loads(
            raw_text,
            object_pairs_hook=strict_object_pairs_hook,
            parse_constant=reject_nonfinite,
            parse_float=Decimal,
            parse_int=Decimal,
        )
    except Exception as exc:
        fail_result(f"Malformed or non-strict JSON in {pred_path}: {exc}", reward_path, report_path)
        return 0

    if not isinstance(pred, dict) or set(pred.keys()) != {"matches"} or not isinstance(pred.get("matches"), dict):
        fail_result("Top-level JSON must be an object with exact key 'matches'.", reward_path, report_path)
        return 0

    pred_matches = pred["matches"]
    provided_queries = set(pred_matches.keys())
    if provided_queries != expected_queries:
        missing = sorted(expected_queries - provided_queries)
        extra = sorted(provided_queries - expected_queries)
        fail_result(f"Query key mismatch (missing={missing[:5]}, extra={extra[:5]}).", reward_path, report_path)
        return 0

    required_fields = {"parent", "center_x", "center_y", "rotation_deg"}
    provided_parents = []
    per_item = {}
    parent_hits = 0
    pass_count = 0
    pos_errs = []
    rot_errs = []

    try:
        for qname in sorted(expected_queries):
            entry = pred_matches[qname]
            if not isinstance(entry, dict):
                fail_result(f"Entry for {qname} must be a JSON object.", reward_path, report_path)
                return 0
            if set(entry.keys()) != required_fields:
                fail_result(f"Entry for {qname} must have exact fields {sorted(required_fields)}.", reward_path, report_path)
                return 0
            par = entry["parent"]
            cx = parse_bounded_decimal(entry["center_x"], -MAX_ABS_COORD, MAX_ABS_COORD, hi_inclusive=True)
            cy = parse_bounded_decimal(entry["center_y"], -MAX_ABS_COORD, MAX_ABS_COORD, hi_inclusive=True)
            rot = parse_bounded_decimal(entry["rotation_deg"], ZERO, THREE_SIXTY, hi_inclusive=False)
            if not isinstance(par, str) or par not in expected_parents:
                fail_result(f"Invalid parent '{par}' in {qname}.", reward_path, report_path)
                return 0
            if cx is None or cy is None:
                fail_result(f"center_x/center_y in {qname} must be bounded finite numbers.", reward_path, report_path)
                return 0
            if rot is None:
                fail_result(f"rotation_deg in {qname} must be a finite number in [0, 360).", reward_path, report_path)
                return 0

            provided_parents.append(par)
            g = gt_matches[qname]
            par_ok = (par == g["parent"])
            if par_ok:
                dx = cx - g["center_x"]
                dy = cy - g["center_y"]
                dist_sq = dx * dx + dy * dy
                rot_err = circular_error_decimal(rot, g["rotation_deg"])
                pos_ok = dist_sq <= max_pos_sq
                rot_ok = rot_err <= max_rot
                pe_f = math.sqrt(float(dist_sq))
                re_f = float(rot_err)
                ok = pos_ok and rot_ok
                parent_hits += 1
                pos_errs.append(pe_f)
                rot_errs.append(re_f)
            else:
                ok = False
                pe_f = None
                re_f = None
            if ok:
                pass_count += 1
            per_item[qname] = {
                "pass": ok,
                "parent_match": par_ok,
                "pos_err_px": round(pe_f, 2) if pe_f is not None else None,
                "rot_err_deg": round(re_f, 2) if re_f is not None else None,
            }
    except (InvalidOperation, ArithmeticError, ValueError, OverflowError) as exc:
        fail_result(f"Numeric evaluation error: {exc}", reward_path, report_path)
        return 0

    is_bijection = (len(set(provided_parents)) == total) and (set(provided_parents) == expected_parents)
    reward = 1 if (is_bijection and pass_count == total) else 0

    report = {
        "task": "med-mri-t1-t2-oblique-001",
        "reward": reward,
        "continuous_score": round(pass_count / total, 4) if total else 0.0,
        "pass_count": pass_count,
        "parent_hits": parent_hits,
        "total_count": total,
        "is_valid_bijection": is_bijection,
        "mean_pos_err_px_on_matched": round(sum(pos_errs) / len(pos_errs), 2) if pos_errs else None,
        "mean_rot_err_deg_on_matched": round(sum(rot_errs) / len(rot_errs), 2) if rot_errs else None,
        "thresholds": {
            "max_pos_err_px": float(max_pos),
            "max_rot_err_deg": float(max_rot),
        },
        "per_item": per_item,
    }
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"pass={pass_count}/{total} parent_hits={parent_hits}/{total} bijection={is_bijection} -> reward={reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
