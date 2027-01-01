#!/usr/bin/env python3
"""Verifier for geo-lidar-canopy-ortho-001 (Harbor 1.4 strict binary 4-DoF circular registration)."""

import argparse
import json
import math
from pathlib import Path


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


def is_valid_number(val) -> bool:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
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
        "task": "geo-lidar-canopy-ortho-001",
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

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_matches = gt["matches"]
    th = gt["thresholds"]
    max_pos = float(th["max_pos_err_px"])
    max_rot = float(th["max_rot_err_deg"])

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
        )
    except Exception as exc:
        fail_result(f"Malformed or non-strict JSON in {pred_path}: {exc}", reward_path, report_path)
        return 0

    if not isinstance(pred, dict) or not isinstance(pred.get("matches"), dict):
        fail_result("Top-level JSON must be an object with a 'matches' object.", reward_path, report_path)
        return 0

    pred_matches = pred["matches"]
    provided_queries = set(pred_matches.keys())
    if provided_queries != expected_queries:
        missing = sorted(expected_queries - provided_queries)
        extra = sorted(provided_queries - expected_queries)
        fail_result(f"Query key mismatch (missing={missing[:5]}, extra={extra[:5]}).", reward_path, report_path)
        return 0

    provided_parents = []
    per_item = {}
    parent_hits = 0
    pass_count = 0
    pos_errs = []
    rot_errs = []

    for qname in sorted(expected_queries):
        entry = pred_matches[qname]
        if not isinstance(entry, dict):
            fail_result(f"Entry for {qname} must be a JSON object.", reward_path, report_path)
            return 0
        for req_k in ("parent", "center_x", "center_y", "rotation_deg"):
            if req_k not in entry:
                fail_result(f"Missing field '{req_k}' in {qname}.", reward_path, report_path)
                return 0
        par = entry["parent"]
        cx, cy, rot = entry["center_x"], entry["center_y"], entry["rotation_deg"]
        if not isinstance(par, str) or par not in expected_parents:
            fail_result(f"Invalid parent '{par}' in {qname}.", reward_path, report_path)
            return 0
        if not (is_valid_number(cx) and is_valid_number(cy) and is_valid_number(rot)):
            fail_result(f"center_x/center_y/rotation_deg in {qname} must be finite numbers.", reward_path, report_path)
            return 0

        provided_parents.append(par)
        g = gt_matches[qname]
        par_ok = (par == g["parent"])
        pe = math.hypot(float(cx) - float(g["center_x"]), float(cy) - float(g["center_y"])) if par_ok else 9999.0
        re_deg = circular_error_deg(float(rot), float(g["rotation_deg"])) if par_ok else 180.0
        ok = par_ok and (pe <= max_pos) and (re_deg <= max_rot)
        if par_ok:
            parent_hits += 1
            pos_errs.append(pe)
            rot_errs.append(re_deg)
        if ok:
            pass_count += 1
        per_item[qname] = {
            "pass": ok,
            "parent_match": par_ok,
            "pos_err_px": round(pe, 2) if par_ok else None,
            "rot_err_deg": round(re_deg, 2) if par_ok else None,
        }

    is_bijection = (len(set(provided_parents)) == total) and (set(provided_parents) == expected_parents)
    reward = 1 if (is_bijection and pass_count == total) else 0

    report = {
        "task": "geo-lidar-canopy-ortho-001",
        "reward": reward,
        "continuous_score": round(pass_count / total, 4) if total else 0.0,
        "pass_count": pass_count,
        "parent_hits": parent_hits,
        "total_count": total,
        "is_valid_bijection": is_bijection,
        "mean_pos_err_px_on_matched": round(sum(pos_errs) / len(pos_errs), 2) if pos_errs else None,
        "mean_rot_err_deg_on_matched": round(sum(rot_errs) / len(rot_errs), 2) if rot_errs else None,
        "thresholds": th,
        "per_item": per_item,
    }
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"pass={pass_count}/{total} parent_hits={parent_hits}/{total} bijection={is_bijection} -> reward={reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
