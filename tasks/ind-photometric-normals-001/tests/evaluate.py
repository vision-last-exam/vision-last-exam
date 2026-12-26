#!/usr/bin/env python3
"""Strict deterministic verifier for ind-photometric-normals-001."""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
from typing import Any


def _no_duplicate_keys_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key detected: {k!r}")
        obj[k] = v
    return obj


def _is_finite_number(val: Any) -> bool:
    if isinstance(val, bool):
        return False
    if not isinstance(val, (int, float)):
        return False
    return math.isfinite(float(val))


def _angle_deg(v1: list[float], v2: list[float]) -> float:
    n1 = math.sqrt(sum(c * c for c in v1))
    n2 = math.sqrt(sum(c * c for c in v2))
    dot = sum(a * b for a, b in zip(v1, v2)) / (n1 * n2)
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(math.acos(dot))


def _percentile(vals: list[float], q: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    pos = (len(s) - 1) * (q / 100.0)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return s[lo]
    frac = pos - lo
    return s[lo] * (1.0 - frac) + s[hi] * frac


def evaluate(answer_path: str, gt_path: str) -> tuple[int, dict[str, Any]]:
    with open(gt_path, "r", encoding="utf-8") as f:
        gt = json.load(f)

    thresholds = gt["thresholds"]
    unit_norm_tol = float(thresholds["unit_norm_tol"])
    consistency_tol = float(thresholds["dihedral_consistency_tol_deg"])
    mean_ang_max = float(thresholds["mean_angular_error_deg_max"])
    max_ang_max = float(thresholds["max_angular_error_deg_max"])
    mean_dih_max = float(thresholds["mean_dihedral_error_deg_max"])
    max_dih_max = float(thresholds["max_dihedral_error_deg_max"])

    report: dict[str, Any] = {
        "task_id": gt["task_id"],
        "reward": 0,
        "valid_format": False,
        "errors": [],
        "thresholds": thresholds,
    }

    if not os.path.isfile(answer_path):
        report["errors"].append(f"Missing answer file: {answer_path}")
        return 0, report

    try:
        with open(answer_path, "r", encoding="utf-8") as f:
            raw_text = f.read()
        ans = json.loads(raw_text, object_pairs_hook=_no_duplicate_keys_hook)
    except Exception as exc:
        report["errors"].append(f"Invalid JSON or duplicate keys: {exc}")
        return 0, report

    if not isinstance(ans, dict):
        report["errors"].append("Top-level JSON value must be an object.")
        return 0, report

    expected_top = {"normals", "dihedral_angles_deg"}
    actual_top = set(ans.keys())
    if actual_top != expected_top:
        report["errors"].append(
            f"Top-level keys mismatch: expected {sorted(expected_top)}, got {sorted(actual_top)}"
        )
        return 0, report

    normals_pred = ans["normals"]
    dihedrals_pred = ans["dihedral_angles_deg"]
    if not isinstance(normals_pred, dict) or not isinstance(dihedrals_pred, dict):
        report["errors"].append("'normals' and 'dihedral_angles_deg' must both be JSON objects.")
        return 0, report

    gt_normals: dict[str, list[float]] = gt["normals"]
    gt_dihedrals: dict[str, float] = gt["dihedral_angles_deg"]
    dihedral_pairs: dict[str, list[str]] = gt["dihedral_pairs"]

    if set(normals_pred.keys()) != set(gt_normals.keys()):
        missing = sorted(set(gt_normals.keys()) - set(normals_pred.keys()))
        extra = sorted(set(normals_pred.keys()) - set(gt_normals.keys()))
        report["errors"].append(f"Normal query keys mismatch: missing={missing}, extra={extra}")
        return 0, report

    if set(dihedrals_pred.keys()) != set(gt_dihedrals.keys()):
        missing = sorted(set(gt_dihedrals.keys()) - set(dihedrals_pred.keys()))
        extra = sorted(set(dihedrals_pred.keys()) - set(gt_dihedrals.keys()))
        report["errors"].append(f"Dihedral query keys mismatch: missing={missing}, extra={extra}")
        return 0, report

    # Validate normal vectors & compute angular errors
    parsed_normals: dict[str, list[float]] = {}
    per_query_ang_err: dict[str, float] = {}
    per_object_errs: dict[str, list[float]] = {}

    for qid in sorted(gt_normals.keys()):
        vec = normals_pred[qid]
        if not isinstance(vec, list) or len(vec) != 3 or not all(_is_finite_number(c) for c in vec):
            report["errors"].append(f"Normal {qid} must be a 3-element array of finite numbers.")
            return 0, report
        v = [float(c) for c in vec]
        mag = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
        if abs(mag - 1.0) > unit_norm_tol:
            report["errors"].append(
                f"Normal {qid} is not unit-normalized: ||n||={mag:.6f} (tol={unit_norm_tol})"
            )
            return 0, report
        parsed_normals[qid] = v
        err = _angle_deg(v, gt_normals[qid])
        per_query_ang_err[qid] = round(err, 6)
        oid = "_".join(qid.split("_")[:2])
        per_object_errs.setdefault(oid, []).append(err)

    # Validate dihedral angles & internal consistency
    per_pair_dih_err: dict[str, float] = {}
    max_consistency_err = 0.0
    for pid in sorted(gt_dihedrals.keys()):
        val = dihedrals_pred[pid]
        if not _is_finite_number(val):
            report["errors"].append(f"Dihedral angle {pid} must be a finite number.")
            return 0, report
        d_pred = float(val)
        if d_pred < 0.0 or d_pred > 180.0:
            report["errors"].append(f"Dihedral angle {pid}={d_pred} out of [0, 180] degrees.")
            return 0, report
        qa, qb = dihedral_pairs[pid]
        implied = _angle_deg(parsed_normals[qa], parsed_normals[qb])
        cons_err = abs(d_pred - implied)
        max_consistency_err = max(max_consistency_err, cons_err)
        if cons_err > consistency_tol:
            report["errors"].append(
                f"Dihedral {pid}={d_pred:.4f} inconsistent with reported normals ({qa}, {qb}) implied={implied:.4f} (diff={cons_err:.4f} > {consistency_tol})"
            )
            return 0, report
        per_pair_dih_err[pid] = round(abs(d_pred - float(gt_dihedrals[pid])), 6)

    report["valid_format"] = True

    ang_vals = list(per_query_ang_err.values())
    dih_vals = list(per_pair_dih_err.values())

    mean_ang = sum(ang_vals) / len(ang_vals)
    median_ang = statistics.median(ang_vals)
    p90_ang = _percentile(ang_vals, 90.0)
    max_ang = max(ang_vals)

    mean_dih = sum(dih_vals) / len(dih_vals)
    median_dih = statistics.median(dih_vals)
    max_dih = max(dih_vals)

    per_object_summary = {}
    for oid, vals in sorted(per_object_errs.items()):
        per_object_summary[oid] = {
            "count": len(vals),
            "mean_angular_error_deg": round(sum(vals) / len(vals), 4),
            "median_angular_error_deg": round(statistics.median(vals), 4),
            "max_angular_error_deg": round(max(vals), 4),
        }

    checks = {
        "mean_angular_error_pass": mean_ang <= mean_ang_max,
        "max_angular_error_pass": max_ang <= max_ang_max,
        "mean_dihedral_error_pass": mean_dih <= mean_dih_max,
        "max_dihedral_error_pass": max_dih <= max_dih_max,
    }
    passed = all(checks.values())
    reward = 1 if passed else 0

    report.update({
        "reward": reward,
        "metrics": {
            "num_normals": len(ang_vals),
            "mean_angular_error_deg": round(mean_ang, 4),
            "median_angular_error_deg": round(median_ang, 4),
            "p90_angular_error_deg": round(p90_ang, 4),
            "max_angular_error_deg": round(max_ang, 4),
            "num_dihedrals": len(dih_vals),
            "mean_dihedral_error_deg": round(mean_dih, 4),
            "median_dihedral_error_deg": round(median_dih, 4),
            "max_dihedral_error_deg": round(max_dih, 4),
            "max_dihedral_consistency_error_deg": round(max_consistency_err, 6),
        },
        "per_object": per_object_summary,
        "checks": checks,
        "per_query_angular_error_deg": per_query_ang_err,
        "per_pair_dihedral_error_deg": per_pair_dih_err,
    })

    if not passed:
        for cname, ok in checks.items():
            if not ok:
                report["errors"].append(f"Threshold check failed: {cname}")

    return reward, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate photometric stereo surface normal predictions.")
    parser.add_argument("--answer", required=True, help="Path to submitted answer.json.")
    parser.add_argument("--gt", required=True, help="Path to tests/gt.json.")
    parser.add_argument("--reward", required=True, help="Path to write binary reward (0 or 1).")
    parser.add_argument("--report", required=True, help="Path to write detailed evaluation report JSON.")
    args = parser.parse_args()

    reward, report = evaluate(args.answer, args.gt)

    os.makedirs(os.path.dirname(os.path.abspath(args.reward)), exist_ok=True)
    with open(args.reward, "w", encoding="utf-8") as f:
        f.write(f"{reward}\n")

    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
