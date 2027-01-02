#!/usr/bin/env python3
"""Hardened verifier for med-rib-fracture-3d-001 (unknown per-scan counts including 0-fracture controls)."""
import json
import math
import sys
from pathlib import Path
from scipy.optimize import linear_sum_assignment

EXPECTED_SCANS = ["scan_a", "scan_b", "scan_c", "scan_d"]


def no_duplicate_pairs(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        obj[k] = v
    return obj


def is_strict_number(val):
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    try:
        return math.isfinite(float(val))
    except (OverflowError, ValueError):
        return False


def write_outputs(log_dir: Path, reward: int, report: dict):
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    (log_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main():
    if len(sys.argv) < 3:
        print("Usage: evaluate.py <answer_path> <log_dir>", file=sys.stderr)
        sys.exit(2)

    ans_path = Path(sys.argv[1])
    log_dir = Path(sys.argv[2])
    gt = json.loads((Path(__file__).resolve().parent / "gt.json").read_text(encoding="utf-8"))
    tol_mm = float(gt["tolerance_mm"])

    report = {
        "reward": 0,
        "schema_valid": False,
        "errors": [],
        "tolerance_mm": tol_mm,
        "scans_passed": 0,
        "scans_total": 4,
        "total_tp": 0,
        "total_fp": 0,
        "total_fn": 0,
        "total_gt": sum(len(gt["scans"][s]["fractures"]) for s in EXPECTED_SCANS),
        "scans": {},
    }

    if not ans_path.is_file():
        report["errors"].append(f"Answer file not found: {ans_path}")
        write_outputs(log_dir, 0, report)
        return

    try:
        data = json.loads(ans_path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicate_pairs)
    except Exception as exc:
        report["errors"].append(f"Invalid JSON: {exc}")
        write_outputs(log_dir, 0, report)
        return

    if not isinstance(data, dict) or set(data.keys()) != set(EXPECTED_SCANS):
        report["errors"].append("Top-level object must have exact keys scan_a, scan_b, scan_c, scan_d")
        write_outputs(log_dir, 0, report)
        return

    for sid in EXPECTED_SCANS:
        pts = data[sid]
        if not isinstance(pts, list) or len(pts) > 32:
            report["errors"].append(f"{sid} must be a list of at most 32 points")
            write_outputs(log_dir, 0, report)
            return
        for idx, pt in enumerate(pts):
            if not isinstance(pt, dict) or set(pt.keys()) != {"slice", "x", "y"}:
                report["errors"].append(f"{sid}[{idx}] must have exact keys slice, x, y")
                write_outputs(log_dir, 0, report)
                return
            for f in ("slice", "x", "y"):
                if not is_strict_number(pt[f]):
                    report["errors"].append(f"{sid}[{idx}].{f} must be a finite number")
                    write_outputs(log_dir, 0, report)
                    return
            sl, xv, yv = float(pt["slice"]), float(pt["x"]), float(pt["y"])
            if not (0.0 <= sl <= 119.0 and 0.0 <= xv < 512.0 and 0.0 <= yv < 512.0):
                report["errors"].append(f"{sid}[{idx}] out of bounds")
                write_outputs(log_dir, 0, report)
                return

    report["schema_valid"] = True
    scans_passed = total_tp = total_fp = total_fn = 0

    for sid in EXPECTED_SCANS:
        g_list = gt["scans"][sid]["fractures"]
        p_list = data[sid]
        dx, dy, dz = gt["scans"][sid]["spacing_mm"]
        ng, np_ = len(g_list), len(p_list)
        if ng == 0 and np_ == 0:
            tp, fp, fn = 0, 0, 0
            passed = True
            dists = []
        elif ng == 0:
            tp, fp, fn = 0, np_, 0
            passed = False
            dists = []
        elif np_ == 0:
            tp, fp, fn = 0, 0, ng
            passed = False
            dists = []
        else:
            cost = [[0.0] * ng for _ in range(np_)]
            for i, p in enumerate(p_list):
                for j, g in enumerate(g_list):
                    cost[i][j] = math.sqrt(
                        ((float(p["x"]) - g["x"]) * dx) ** 2
                        + ((float(p["y"]) - g["y"]) * dy) ** 2
                        + ((float(p["slice"]) - g["slice"]) * dz) ** 2
                    )
            ri, ci = linear_sum_assignment(cost)
            dists = [round(cost[r][c], 2) for r, c in zip(ri, ci)]
            tp = sum(1 for r, c in zip(ri, ci) if cost[r][c] <= tol_mm)
            fp = np_ - tp
            fn = ng - tp
            passed = (np_ == ng and tp == ng)

        total_tp += tp
        total_fp += fp
        total_fn += fn
        if passed:
            scans_passed += 1
        report["scans"][sid] = {
            "passed": passed,
            "pred_count": np_,
            "gt_count": ng,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "matched_dists_mm": dists,
        }

    report["scans_passed"] = scans_passed
    report["total_tp"] = total_tp
    report["total_fp"] = total_fp
    report["total_fn"] = total_fn
    reward = 1 if scans_passed == 4 else 0
    report["reward"] = reward
    write_outputs(log_dir, reward, report)


if __name__ == "__main__":
    main()
