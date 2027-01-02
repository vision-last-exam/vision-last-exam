#!/usr/bin/env python3
"""
Strict deterministic verifier for ind-xray-tomography-001.

Rejects symlinks, missing/oversized files, duplicate JSON keys, non-finite values,
invalid types, and schema mismatches. Writes binary {0, 1} reward to --reward and
detailed continuous per-check diagnostics to --report.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from typing import Any

MAX_PRED_BYTES = 2 * 1024 * 1024  # 2 MiB hard cap


def strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"Duplicate JSON key detected: {k!r}")
        out[k] = v
    return out


def reject_nonstandard_constant(val: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {val!r}")


def load_strict_json(path: str) -> dict[str, Any]:
    if os.path.islink(path):
        raise ValueError(f"Symlink prediction file rejected: {path}")
    if not os.path.exists(path):
        raise ValueError(f"Missing prediction file: {path}")
    if not os.path.isfile(path):
        raise ValueError(f"Prediction path is not a regular file: {path}")
    size = os.path.getsize(path)
    if size > MAX_PRED_BYTES:
        raise ValueError(f"Prediction file too large ({size} bytes > {MAX_PRED_BYTES} bytes)")
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    data = json.loads(
        raw,
        object_pairs_hook=strict_object_pairs_hook,
        parse_constant=reject_nonstandard_constant,
    )
    if not isinstance(data, dict):
        raise ValueError("Top-level JSON value must be an object.")
    return data


def as_finite_float(val: Any, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"Field {name} must be a finite number, got {type(val).__name__}")
    fv = float(val)
    if not math.isfinite(fv):
        raise ValueError(f"Field {name} must be finite, got {val!r}")
    return fv


def as_exact_int(val: Any, name: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"Field {name} must be an integer, got {type(val).__name__}")
    return int(val)


def as_point2d(val: Any, name: str) -> tuple[float, float]:
    if not isinstance(val, list) or len(val) != 2:
        raise ValueError(f"Field {name} must be a 2-element list [x, y]")
    return as_finite_float(val[0], f"{name}[0]"), as_finite_float(val[1], f"{name}[1]")


def require_exact_keys(obj: Any, expected: set[str], ctx: str) -> dict[str, Any]:
    if not isinstance(obj, dict):
        raise ValueError(f"{ctx} must be a JSON object")
    got = set(obj.keys())
    missing = sorted(expected - got)
    extra = sorted(got - expected)
    if missing:
        raise ValueError(f"{ctx} missing required keys: {missing}")
    if extra:
        raise ValueError(f"{ctx} contains unexpected extra keys: {extra}")
    return obj


def ang_diff_mod180(a: float, b: float) -> float:
    d = abs(a - b) % 180.0
    return min(d, 180.0 - d)


def ang_diff_mod360(a: float, b: float) -> float:
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def evaluate_predictions(gt: dict[str, Any], pred: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    failures: list[str] = []

    def record_scalar(name: str, got: float, exp: float, tol: float, err: float | None = None, unit: str = "") -> None:
        e = abs(got - exp) if err is None else err
        ok = e <= tol
        checks.append(
            {
                "name": name,
                "passed": ok,
                "predicted": round(got, 6),
                "expected": round(exp, 6),
                "error": round(e, 6),
                "tolerance": round(tol, 6),
                "margin_ratio": round(e / tol, 4) if tol > 0 else (0.0 if ok else float("inf")),
                "unit": unit,
            }
        )
        if not ok:
            failures.append(f"{name}: error {e:.6g} {unit} > tolerance {tol:.6g} {unit} (got {got:.6g}, exp {exp:.6g})")

    def record_int(name: str, got: int, exp: int) -> None:
        ok = got == exp
        checks.append(
            {
                "name": name,
                "passed": ok,
                "predicted": got,
                "expected": exp,
                "error": abs(got - exp),
                "tolerance": 0,
                "unit": "exact",
            }
        )
        if not ok:
            failures.append(f"{name}: expected exact {exp}, got {got}")

    def record_point(name: str, got: tuple[float, float], exp: list[float], tol: float) -> None:
        e = math.hypot(got[0] - exp[0], got[1] - exp[1])
        ok = e <= tol
        checks.append(
            {
                "name": name,
                "passed": ok,
                "predicted": [round(got[0], 4), round(got[1], 4)],
                "expected": [round(exp[0], 4), round(exp[1], 4)],
                "error": round(e, 6),
                "tolerance": round(tol, 6),
                "margin_ratio": round(e / tol, 4) if tol > 0 else 0.0,
                "unit": "mm",
            }
        )
        if not ok:
            failures.append(
                f"{name}: Euclidean error {e:.4f} mm > tolerance {tol:.4f} mm "
                f"(got [{got[0]:.3f}, {got[1]:.3f}], exp [{exp[0]:.3f}, {exp[1]:.3f}])"
            )

    require_exact_keys(pred, {"specimens"}, "top-level")
    spec_pred = require_exact_keys(pred["specimens"], {"specimen_01", "specimen_02", "specimen_03"}, "specimens")
    gt_specs = gt["specimens"]
    tols = gt["tolerances"]

    # -------------------- SPECIMEN 01 --------------------
    s1p = require_exact_keys(
        spec_pred["specimen_01"],
        {
            "outer_body_area_mm2",
            "outer_body_centroid_mm",
            "matrix_median_attenuation_per_mm",
            "inclusion_cluster_count",
            "inclusion_clusters",
            "highest_attenuation_cluster_rank",
            "lowest_attenuation_cluster_rank",
            "largest_to_second_centroid_distance_mm",
        },
        "specimens.specimen_01",
    )
    s1g = gt_specs["specimen_01"]
    t1 = tols["specimen_01"]

    record_scalar(
        "s1.outer_body_area_mm2",
        as_finite_float(s1p["outer_body_area_mm2"], "s1.outer_body_area_mm2"),
        s1g["outer_body_area_mm2"],
        t1["outer_body_area_mm2"],
        unit="mm^2",
    )
    record_point(
        "s1.outer_body_centroid_mm",
        as_point2d(s1p["outer_body_centroid_mm"], "s1.outer_body_centroid_mm"),
        s1g["outer_body_centroid_mm"],
        t1["outer_body_centroid_mm"],
    )
    record_scalar(
        "s1.matrix_median_attenuation_per_mm",
        as_finite_float(s1p["matrix_median_attenuation_per_mm"], "s1.matrix_median_attenuation_per_mm"),
        s1g["matrix_median_attenuation_per_mm"],
        t1["matrix_median_attenuation_per_mm"],
        unit="mm^-1",
    )
    n_c1 = as_exact_int(s1p["inclusion_cluster_count"], "s1.inclusion_cluster_count")
    record_int("s1.inclusion_cluster_count", n_c1, s1g["inclusion_cluster_count"])

    clusters_p = s1p["inclusion_clusters"]
    if not isinstance(clusters_p, list):
        raise ValueError("s1.inclusion_clusters must be a list")
    if len(clusters_p) != n_c1:
        failures.append(f"s1.inclusion_clusters length ({len(clusters_p)}) != inclusion_cluster_count ({n_c1})")
    if len(clusters_p) != len(s1g["inclusion_clusters"]):
        failures.append(
            f"s1.inclusion_clusters length ({len(clusters_p)}) != expected ({len(s1g['inclusion_clusters'])})"
        )
    else:
        for idx, (cp, cg) in enumerate(zip(clusters_p, s1g["inclusion_clusters"]), start=1):
            cobj = require_exact_keys(
                cp,
                {"area_mm2", "centroid_mm", "median_attenuation_per_mm"},
                f"s1.inclusion_clusters[{idx - 1}]",
            )
            area_tol = max(t1["cluster_area_min_abs_mm2"], t1["cluster_area_rel"] * cg["area_mm2"])
            record_scalar(
                f"s1.cluster_{idx}.area_mm2",
                as_finite_float(cobj["area_mm2"], f"s1.cluster_{idx}.area_mm2"),
                cg["area_mm2"],
                area_tol,
                unit="mm^2",
            )
            record_point(
                f"s1.cluster_{idx}.centroid_mm",
                as_point2d(cobj["centroid_mm"], f"s1.cluster_{idx}.centroid_mm"),
                cg["centroid_mm"],
                t1["cluster_centroid_mm"],
            )
            record_scalar(
                f"s1.cluster_{idx}.median_attenuation_per_mm",
                as_finite_float(cobj["median_attenuation_per_mm"], f"s1.cluster_{idx}.median_attenuation_per_mm"),
                cg["median_attenuation_per_mm"],
                t1["cluster_median_attenuation_per_mm"],
                unit="mm^-1",
            )

    record_int(
        "s1.highest_attenuation_cluster_rank",
        as_exact_int(s1p["highest_attenuation_cluster_rank"], "s1.highest_attenuation_cluster_rank"),
        s1g["highest_attenuation_cluster_rank"],
    )
    record_int(
        "s1.lowest_attenuation_cluster_rank",
        as_exact_int(s1p["lowest_attenuation_cluster_rank"], "s1.lowest_attenuation_cluster_rank"),
        s1g["lowest_attenuation_cluster_rank"],
    )
    record_scalar(
        "s1.largest_to_second_centroid_distance_mm",
        as_finite_float(s1p["largest_to_second_centroid_distance_mm"], "s1.largest_to_second_centroid_distance_mm"),
        s1g["largest_to_second_centroid_distance_mm"],
        t1["largest_to_second_centroid_distance_mm"],
        unit="mm",
    )

    # -------------------- SPECIMEN 02 --------------------
    s2p = require_exact_keys(
        spec_pred["specimen_02"],
        {
            "outer_body_area_mm2",
            "outer_body_centroid_mm",
            "protrusion_tips_mm",
            "protrusion_span_mm",
            "protrusion_axis_angle_deg",
            "shell_median_attenuation_per_mm",
            "interior_lobe_count",
            "interior_lobes",
            "shell_to_lobe_attenuation_ratio",
            "lobe_centroid_distance_mm",
        },
        "specimens.specimen_02",
    )
    s2g = gt_specs["specimen_02"]
    t2 = tols["specimen_02"]

    record_scalar(
        "s2.outer_body_area_mm2",
        as_finite_float(s2p["outer_body_area_mm2"], "s2.outer_body_area_mm2"),
        s2g["outer_body_area_mm2"],
        t2["outer_body_area_mm2"],
        unit="mm^2",
    )
    record_point(
        "s2.outer_body_centroid_mm",
        as_point2d(s2p["outer_body_centroid_mm"], "s2.outer_body_centroid_mm"),
        s2g["outer_body_centroid_mm"],
        t2["outer_body_centroid_mm"],
    )
    tips_p = s2p["protrusion_tips_mm"]
    if not isinstance(tips_p, list) or len(tips_p) != 2:
        raise ValueError("s2.protrusion_tips_mm must be a 2-element list of [x, y] pairs")
    for idx in range(2):
        record_point(
            f"s2.protrusion_tip_{idx + 1}_mm",
            as_point2d(tips_p[idx], f"s2.protrusion_tips_mm[{idx}]"),
            s2g["protrusion_tips_mm"][idx],
            t2["protrusion_tip_mm"],
        )
    record_scalar(
        "s2.protrusion_span_mm",
        as_finite_float(s2p["protrusion_span_mm"], "s2.protrusion_span_mm"),
        s2g["protrusion_span_mm"],
        t2["protrusion_span_mm"],
        unit="mm",
    )
    ang_p2 = as_finite_float(s2p["protrusion_axis_angle_deg"], "s2.protrusion_axis_angle_deg")
    record_scalar(
        "s2.protrusion_axis_angle_deg",
        ang_p2,
        s2g["protrusion_axis_angle_deg"],
        t2["protrusion_axis_angle_deg"],
        err=ang_diff_mod180(ang_p2, s2g["protrusion_axis_angle_deg"]),
        unit="deg",
    )
    record_scalar(
        "s2.shell_median_attenuation_per_mm",
        as_finite_float(s2p["shell_median_attenuation_per_mm"], "s2.shell_median_attenuation_per_mm"),
        s2g["shell_median_attenuation_per_mm"],
        t2["shell_median_attenuation_per_mm"],
        unit="mm^-1",
    )
    n_l2 = as_exact_int(s2p["interior_lobe_count"], "s2.interior_lobe_count")
    record_int("s2.interior_lobe_count", n_l2, s2g["interior_lobe_count"])

    lobes_p = s2p["interior_lobes"]
    if not isinstance(lobes_p, list):
        raise ValueError("s2.interior_lobes must be a list")
    if len(lobes_p) != n_l2:
        failures.append(f"s2.interior_lobes length ({len(lobes_p)}) != interior_lobe_count ({n_l2})")
    if len(lobes_p) != len(s2g["interior_lobes"]):
        failures.append(f"s2.interior_lobes length ({len(lobes_p)}) != expected ({len(s2g['interior_lobes'])})")
    else:
        for idx, (lp, lg) in enumerate(zip(lobes_p, s2g["interior_lobes"]), start=1):
            lobj = require_exact_keys(
                lp,
                {"area_mm2", "centroid_mm", "median_attenuation_per_mm"},
                f"s2.interior_lobes[{idx - 1}]",
            )
            record_scalar(
                f"s2.lobe_{idx}.area_mm2",
                as_finite_float(lobj["area_mm2"], f"s2.lobe_{idx}.area_mm2"),
                lg["area_mm2"],
                t2["lobe_area_mm2"],
                unit="mm^2",
            )
            record_point(
                f"s2.lobe_{idx}.centroid_mm",
                as_point2d(lobj["centroid_mm"], f"s2.lobe_{idx}.centroid_mm"),
                lg["centroid_mm"],
                t2["lobe_centroid_mm"],
            )
            record_scalar(
                f"s2.lobe_{idx}.median_attenuation_per_mm",
                as_finite_float(lobj["median_attenuation_per_mm"], f"s2.lobe_{idx}.median_attenuation_per_mm"),
                lg["median_attenuation_per_mm"],
                t2["lobe_median_attenuation_per_mm"],
                unit="mm^-1",
            )
    record_scalar(
        "s2.shell_to_lobe_attenuation_ratio",
        as_finite_float(s2p["shell_to_lobe_attenuation_ratio"], "s2.shell_to_lobe_attenuation_ratio"),
        s2g["shell_to_lobe_attenuation_ratio"],
        t2["shell_to_lobe_attenuation_ratio"],
        unit="ratio",
    )
    record_scalar(
        "s2.lobe_centroid_distance_mm",
        as_finite_float(s2p["lobe_centroid_distance_mm"], "s2.lobe_centroid_distance_mm"),
        s2g["lobe_centroid_distance_mm"],
        t2["lobe_centroid_distance_mm"],
        unit="mm",
    )

    # -------------------- SPECIMEN 03 --------------------
    s3p = require_exact_keys(
        spec_pred["specimen_03"],
        {
            "outer_body_area_mm2",
            "outer_body_centroid_mm",
            "equivalent_diameter_mm",
            "matrix_median_attenuation_per_mm",
            "major_cavity_count",
            "major_cavities",
            "cavity_centroid_distance_mm",
            "cavity_vector_angle_deg",
            "cavity_area_fraction",
        },
        "specimens.specimen_03",
    )
    s3g = gt_specs["specimen_03"]
    t3 = tols["specimen_03"]

    record_scalar(
        "s3.outer_body_area_mm2",
        as_finite_float(s3p["outer_body_area_mm2"], "s3.outer_body_area_mm2"),
        s3g["outer_body_area_mm2"],
        t3["outer_body_area_mm2"],
        unit="mm^2",
    )
    record_point(
        "s3.outer_body_centroid_mm",
        as_point2d(s3p["outer_body_centroid_mm"], "s3.outer_body_centroid_mm"),
        s3g["outer_body_centroid_mm"],
        t3["outer_body_centroid_mm"],
    )
    record_scalar(
        "s3.equivalent_diameter_mm",
        as_finite_float(s3p["equivalent_diameter_mm"], "s3.equivalent_diameter_mm"),
        s3g["equivalent_diameter_mm"],
        t3["equivalent_diameter_mm"],
        unit="mm",
    )
    record_scalar(
        "s3.matrix_median_attenuation_per_mm",
        as_finite_float(s3p["matrix_median_attenuation_per_mm"], "s3.matrix_median_attenuation_per_mm"),
        s3g["matrix_median_attenuation_per_mm"],
        t3["matrix_median_attenuation_per_mm"],
        unit="mm^-1",
    )
    n_v3 = as_exact_int(s3p["major_cavity_count"], "s3.major_cavity_count")
    record_int("s3.major_cavity_count", n_v3, s3g["major_cavity_count"])

    cavs_p = s3p["major_cavities"]
    if not isinstance(cavs_p, list):
        raise ValueError("s3.major_cavities must be a list")
    if len(cavs_p) != n_v3:
        failures.append(f"s3.major_cavities length ({len(cavs_p)}) != major_cavity_count ({n_v3})")
    if len(cavs_p) != len(s3g["major_cavities"]):
        failures.append(f"s3.major_cavities length ({len(cavs_p)}) != expected ({len(s3g['major_cavities'])})")
    else:
        for idx, (vp, vg) in enumerate(zip(cavs_p, s3g["major_cavities"]), start=1):
            vobj = require_exact_keys(
                vp,
                {"area_mm2", "centroid_mm", "principal_axis_angle_deg"},
                f"s3.major_cavities[{idx - 1}]",
            )
            record_scalar(
                f"s3.cavity_{idx}.area_mm2",
                as_finite_float(vobj["area_mm2"], f"s3.cavity_{idx}.area_mm2"),
                vg["area_mm2"],
                t3["cavity_area_mm2"],
                unit="mm^2",
            )
            record_point(
                f"s3.cavity_{idx}.centroid_mm",
                as_point2d(vobj["centroid_mm"], f"s3.cavity_{idx}.centroid_mm"),
                vg["centroid_mm"],
                t3["cavity_centroid_mm"],
            )
            ang_v = as_finite_float(vobj["principal_axis_angle_deg"], f"s3.cavity_{idx}.principal_axis_angle_deg")
            record_scalar(
                f"s3.cavity_{idx}.principal_axis_angle_deg",
                ang_v,
                vg["principal_axis_angle_deg"],
                t3["cavity_principal_axis_angle_deg"],
                err=ang_diff_mod180(ang_v, vg["principal_axis_angle_deg"]),
                unit="deg",
            )

    record_scalar(
        "s3.cavity_centroid_distance_mm",
        as_finite_float(s3p["cavity_centroid_distance_mm"], "s3.cavity_centroid_distance_mm"),
        s3g["cavity_centroid_distance_mm"],
        t3["cavity_centroid_distance_mm"],
        unit="mm",
    )
    vec_ang = as_finite_float(s3p["cavity_vector_angle_deg"], "s3.cavity_vector_angle_deg")
    record_scalar(
        "s3.cavity_vector_angle_deg",
        vec_ang,
        s3g["cavity_vector_angle_deg"],
        t3["cavity_vector_angle_deg"],
        err=ang_diff_mod360(vec_ang, s3g["cavity_vector_angle_deg"]),
        unit="deg",
    )
    record_scalar(
        "s3.cavity_area_fraction",
        as_finite_float(s3p["cavity_area_fraction"], "s3.cavity_area_fraction"),
        s3g["cavity_area_fraction"],
        t3["cavity_area_fraction"],
        unit="fraction",
    )

    passed_count = sum(1 for c in checks if c["passed"])
    total_count = len(checks)
    reward = 1 if (len(failures) == 0 and passed_count == total_count and total_count > 0) else 0

    centroid_errs = [c["error"] for c in checks if c["unit"] == "mm" and isinstance(c["predicted"], list)]
    angle_errs = [c["error"] for c in checks if c["unit"] == "deg"]
    max_margin = max((c.get("margin_ratio", 0.0) for c in checks if c["unit"] != "exact"), default=0.0)

    report = {
        "task_id": gt.get("task_id", "ind-xray-tomography-001"),
        "reward": reward,
        "checks_passed": passed_count,
        "checks_total": total_count,
        "summary_metrics": {
            "max_centroid_or_tip_error_mm": round(max(centroid_errs), 5) if centroid_errs else None,
            "mean_centroid_or_tip_error_mm": round(sum(centroid_errs) / len(centroid_errs), 5) if centroid_errs else None,
            "max_angle_error_deg": round(max(angle_errs), 5) if angle_errs else None,
            "max_tolerance_utilization_ratio": round(max_margin, 4),
        },
        "failures": failures,
        "checks": checks,
    }
    return reward, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Strict deterministic verifier for ind-xray-tomography-001.")
    parser.add_argument("--gt", required=True, help="Path to ground truth JSON.")
    parser.add_argument("--pred", "--answer", dest="pred", required=True, help="Path to predicted answer JSON.")
    parser.add_argument("--reward", required=True, help="Path to write binary reward (0 or 1).")
    parser.add_argument("--report", required=True, help="Path to write detailed evaluation report JSON.")
    args = parser.parse_args()

    with open(args.gt, "r", encoding="utf-8") as f:
        gt = json.load(f)

    try:
        pred = load_strict_json(args.pred)
        reward, report = evaluate_predictions(gt, pred)
    except Exception as exc:
        reward = 0
        report = {
            "task_id": gt.get("task_id", "ind-xray-tomography-001"),
            "reward": 0,
            "checks_passed": 0,
            "checks_total": 0,
            "summary_metrics": {},
            "failures": [f"Validation error: {exc}"],
            "checks": [],
        }

    os.makedirs(os.path.dirname(os.path.abspath(args.reward)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.reward, "w", encoding="utf-8") as f:
        f.write(f"{reward}\n")
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    sys.exit(0)


if __name__ == "__main__":
    main()
