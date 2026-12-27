#!/usr/bin/env python3
"""Deterministic offline verifier for ind-thermography-void-001."""
import argparse
import json
import math
import stat
from pathlib import Path


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def reject_constant(token):
    raise ValueError(f"non-finite JSON constant: {token}")


def finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected a JSON number")
    try:
        v = float(value)
    except (OverflowError, ValueError):
        raise ValueError("number out of range")
    if not math.isfinite(v):
        raise ValueError("non-finite number")
    return v


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_defects = sorted(gt_data["defects"], key=lambda d: float(d["depth_mm"]))
    pos_tol = float(gt_data["tolerances"]["position_mm"])
    dep_tol = float(gt_data["tolerances"]["depth_mm"])

    report = {
        "task": "vle/ind-thermography-void-001",
        "gt_defects": gt_defects,
        "pred_defects": None,
        "valid_format": False,
        "per_defect": [],
        "reward": 0,
        "error": None,
    }

    try:
        st = args.pred.lstat()
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("prediction is not a regular file")
        if st.st_size > 32768:
            raise ValueError("prediction exceeds 32 KiB")
        raw = args.pred.read_bytes().decode("utf-8-sig")
        pred = json.loads(raw, object_pairs_hook=unique_keys, parse_constant=reject_constant)
        if type(pred) is not dict or set(pred.keys()) != {"defects"}:
            raise ValueError("JSON must be an object with exactly the key 'defects'")
        items = pred["defects"]
        if type(items) is not list or len(items) != len(gt_defects):
            raise ValueError(f"expected exactly {len(gt_defects)} defects")
        parsed = []
        for idx, item in enumerate(items):
            if type(item) is not dict or set(item.keys()) != {"x_mm", "y_mm", "depth_mm"}:
                raise ValueError(f"defect {idx+1}: expected exactly x_mm, y_mm, depth_mm")
            x = finite_number(item["x_mm"])
            y = finite_number(item["y_mm"])
            d = finite_number(item["depth_mm"])
            if not (0.0 <= x <= 140.0 and 0.0 <= y <= 100.0 and 0.0 <= d <= 8.0):
                raise ValueError(f"defect {idx+1}: value outside plate/depth range")
            parsed.append({"x_mm": x, "y_mm": y, "depth_mm": d})
        for i in range(1, len(parsed)):
            if not (parsed[i]["depth_mm"] > parsed[i - 1]["depth_mm"]):
                raise ValueError("defects must be sorted by strictly increasing depth_mm")
        report["pred_defects"] = parsed
        report["valid_format"] = True
        all_ok = True
        for p, g in zip(parsed, gt_defects):
            dx = p["x_mm"] - float(g["x_mm"])
            dy = p["y_mm"] - float(g["y_mm"])
            centre_err = math.hypot(dx, dy)
            depth_err = abs(p["depth_mm"] - float(g["depth_mm"]))
            ok = (centre_err <= pos_tol) and (depth_err <= dep_tol)
            all_ok = all_ok and ok
            report["per_defect"].append({
                "gt": g,
                "pred": p,
                "centre_error_mm": round(centre_err, 4),
                "depth_error_mm": round(depth_err, 4),
                "within_tolerance": ok,
            })
        report["reward"] = 1 if all_ok else 0
    except Exception as exc:
        report["error"] = str(exc)[:200]

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())