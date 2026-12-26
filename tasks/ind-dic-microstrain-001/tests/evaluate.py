#!/usr/bin/env python3
"""Strict deterministic verifier for ind-dic-microstrain-001."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


def _no_duplicate_keys_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key detected: {k!r}")
        obj[k] = v
    return obj


def _strict_float(val: Any, label: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{label} must be a finite number, got {type(val).__name__}")
    f = float(val)
    if not math.isfinite(f):
        raise ValueError(f"{label} is not finite: {val!r}")
    return f


def _kendall_tau(pred_order: list[str], gt_order: list[str]) -> float:
    rank = {cid: i for i, cid in enumerate(gt_order)}
    n = len(pred_order)
    if n < 2:
        return 1.0
    concordant = 0
    discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            if rank[pred_order[i]] < rank[pred_order[j]]:
                concordant += 1
            else:
                discordant += 1
    return (concordant - discordant) / (n * (n - 1) / 2.0)


def evaluate(answer_path: Path, gt_path: Path) -> tuple[int, dict[str, Any]]:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    tols = gt["tolerances"]
    gt_disps: dict[str, dict[str, Any]] = gt["displacements"]
    gt_strains: dict[str, dict[str, float]] = gt["gauge_strains"]
    gt_order: list[str] = gt["ascending_load_order"]

    report: dict[str, Any] = {
        "task_id": gt["task_id"],
        "reward": 0,
        "schema_valid": False,
        "failures": [],
        "tolerances": tols,
        "metrics": {},
    }

    if not answer_path.is_file():
        report["failures"].append(f"Missing answer file: {answer_path}")
        return 0, report

    try:
        raw_text = answer_path.read_text(encoding="utf-8")
        # Reject NaN/Infinity literals even before numeric validation
        def _reject_constant(c: str) -> Any:
            raise ValueError(f"Non-standard JSON constant not allowed: {c!r}")

        ans = json.loads(
            raw_text,
            object_pairs_hook=_no_duplicate_keys_hook,
            parse_constant=_reject_constant,
        )
    except Exception as exc:
        report["failures"].append(f"Invalid JSON: {exc}")
        return 0, report

    if not isinstance(ans, dict):
        report["failures"].append("Top-level JSON value must be an object")
        return 0, report

    expected_top = {"displacements", "gauge_strains", "ascending_load_order"}
    actual_top = set(ans.keys())
    if actual_top != expected_top:
        report["failures"].append(
            f"Top-level keys mismatch: expected {sorted(expected_top)}, got {sorted(actual_top)}"
        )
        return 0, report

    # 1. Validate displacements schema & extract values
    pred_disps_raw = ans["displacements"]
    if not isinstance(pred_disps_raw, dict):
        report["failures"].append("'displacements' must be a JSON object")
        return 0, report
    if set(pred_disps_raw.keys()) != set(gt_disps.keys()):
        missing = sorted(set(gt_disps.keys()) - set(pred_disps_raw.keys()))
        extra = sorted(set(pred_disps_raw.keys()) - set(gt_disps.keys()))
        report["failures"].append(
            f"'displacements' keys mismatch: missing={missing[:5]}, extra={extra[:5]}"
        )
        return 0, report

    pred_disps: dict[str, tuple[float, float]] = {}
    for qid in sorted(gt_disps.keys()):
        entry = pred_disps_raw[qid]
        if not isinstance(entry, dict) or set(entry.keys()) != {"u_px", "v_px"}:
            report["failures"].append(f"displacements[{qid!r}] must have exact keys ['u_px', 'v_px']")
            return 0, report
        try:
            u = _strict_float(entry["u_px"], f"displacements[{qid}].u_px")
            v = _strict_float(entry["v_px"], f"displacements[{qid}].v_px")
        except ValueError as exc:
            report["failures"].append(str(exc))
            return 0, report
        pred_disps[qid] = (u, v)

    # 2. Validate gauge_strains schema & extract values
    pred_strains_raw = ans["gauge_strains"]
    if not isinstance(pred_strains_raw, dict):
        report["failures"].append("'gauge_strains' must be a JSON object")
        return 0, report
    if set(pred_strains_raw.keys()) != set(gt_strains.keys()):
        missing = sorted(set(gt_strains.keys()) - set(pred_strains_raw.keys()))
        extra = sorted(set(pred_strains_raw.keys()) - set(gt_strains.keys()))
        report["failures"].append(
            f"'gauge_strains' keys mismatch: missing={missing}, extra={extra}"
        )
        return 0, report

    strain_keys = ("eps_xx", "eps_yy", "gamma_xy")
    pred_strains: dict[str, dict[str, float]] = {}
    for cid in sorted(gt_strains.keys()):
        entry = pred_strains_raw[cid]
        if not isinstance(entry, dict) or set(entry.keys()) != set(strain_keys):
            report["failures"].append(
                f"gauge_strains[{cid!r}] must have exact keys {list(strain_keys)}"
            )
            return 0, report
        parsed: dict[str, float] = {}
        for sk in strain_keys:
            try:
                parsed[sk] = _strict_float(entry[sk], f"gauge_strains[{cid}].{sk}")
            except ValueError as exc:
                report["failures"].append(str(exc))
                return 0, report
        pred_strains[cid] = parsed

    # 3. Validate ascending_load_order schema
    pred_order = ans["ascending_load_order"]
    if (
        not isinstance(pred_order, list)
        or len(pred_order) != len(gt_order)
        or not all(isinstance(x, str) for x in pred_order)
        or set(pred_order) != set(gt_order)
    ):
        report["failures"].append(
            f"'ascending_load_order' must be a permutation of {sorted(gt_order)}"
        )
        return 0, report

    report["schema_valid"] = True

    # --- Compute continuous displacement diagnostics ---
    euclid_errs: list[float] = []
    u_abs_errs: list[float] = []
    v_abs_errs: list[float] = []
    per_query_errors: dict[str, dict[str, float]] = {}
    worst_disp_qid = ""
    worst_disp_err = -1.0

    for qid in sorted(gt_disps.keys()):
        u_p, v_p = pred_disps[qid]
        u_g = float(gt_disps[qid]["u_px"])
        v_g = float(gt_disps[qid]["v_px"])
        du = u_p - u_g
        dv = v_p - v_g
        eu = math.hypot(du, dv)
        euclid_errs.append(eu)
        u_abs_errs.append(abs(du))
        v_abs_errs.append(abs(dv))
        per_query_errors[qid] = {
            "du_px": round(du, 6),
            "dv_px": round(dv, 6),
            "euclid_px": round(eu, 6),
        }
        if eu > worst_disp_err:
            worst_disp_err = eu
            worst_disp_qid = qid

    disp_mae = sum(euclid_errs) / len(euclid_errs)
    disp_rmse = math.sqrt(sum(e * e for e in euclid_errs) / len(euclid_errs))
    disp_max = max(euclid_errs)
    u_mae = sum(u_abs_errs) / len(u_abs_errs)
    v_mae = sum(v_abs_errs) / len(v_abs_errs)

    # --- Compute continuous strain diagnostics ---
    comp_errs: dict[str, list[float]] = {k: [] for k in strain_keys}
    per_case_strain_errors: dict[str, dict[str, float]] = {}
    all_strain_abs: list[float] = []

    for cid in sorted(gt_strains.keys()):
        per_case_strain_errors[cid] = {}
        for sk in strain_keys:
            err = pred_strains[cid][sk] - float(gt_strains[cid][sk])
            aerr = abs(err)
            comp_errs[sk].append(aerr)
            all_strain_abs.append(aerr)
            per_case_strain_errors[cid][sk] = round(err, 7)

    strain_mae = sum(all_strain_abs) / len(all_strain_abs)
    strain_rmse = math.sqrt(sum(e * e for e in all_strain_abs) / len(all_strain_abs))
    strain_comp_max = {sk: max(comp_errs[sk]) for sk in strain_keys}
    strain_comp_mae = {sk: sum(comp_errs[sk]) / len(comp_errs[sk]) for sk in strain_keys}

    # --- Load order diagnostics ---
    order_exact = pred_order == gt_order
    ktau = _kendall_tau(pred_order, gt_order)

    report["metrics"] = {
        "disp_mae_euclid_px": round(disp_mae, 6),
        "disp_rmse_euclid_px": round(disp_rmse, 6),
        "disp_max_euclid_px": round(disp_max, 6),
        "disp_worst_query_id": worst_disp_qid,
        "disp_u_mae_px": round(u_mae, 6),
        "disp_v_mae_px": round(v_mae, 6),
        "strain_mae_abs": round(strain_mae, 7),
        "strain_rmse_abs": round(strain_rmse, 7),
        "strain_comp_max_abs": {k: round(v, 7) for k, v in strain_comp_max.items()},
        "strain_comp_mae_abs": {k: round(v, 7) for k, v in strain_comp_mae.items()},
        "load_order_exact": order_exact,
        "load_order_kendall_tau": round(ktau, 6),
        "per_case_strain_errors": per_case_strain_errors,
        "per_query_disp_errors": per_query_errors,
    }

    # --- Strict deterministic threshold checks ---
    if disp_max > float(tols["disp_point_max_euclid_px"]):
        report["failures"].append(
            f"Max displacement Euclidean error {disp_max:.6f} px (at {worst_disp_qid}) "
            f"exceeds tolerance {tols['disp_point_max_euclid_px']} px"
        )
    if disp_mae > float(tols["disp_mae_euclid_px"]):
        report["failures"].append(
            f"Displacement Euclidean MAE {disp_mae:.6f} px exceeds tolerance {tols['disp_mae_euclid_px']} px"
        )
    for sk in strain_keys:
        tol_s = float(tols["strain_comp_max_abs"][sk])
        if strain_comp_max[sk] > tol_s:
            report["failures"].append(
                f"Max |{sk}| error {strain_comp_max[sk]:.7f} exceeds tolerance {tol_s}"
            )
    if strain_mae > float(tols["strain_mae_abs"]):
        report["failures"].append(
            f"Overall strain MAE {strain_mae:.7f} exceeds tolerance {tols['strain_mae_abs']}"
        )
    if tols.get("exact_load_order_required", True) and not order_exact:
        report["failures"].append(
            f"ascending_load_order mismatch: got {pred_order}, expected {gt_order} (Kendall tau={ktau:.4f})"
        )

    reward = 1 if len(report["failures"]) == 0 else 0
    report["reward"] = reward
    return reward, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Strict deterministic verifier for ind-dic-microstrain-001.")
    parser.add_argument("--answer", type=Path, required=True)
    parser.add_argument("--gt", type=Path, required=True)
    parser.add_argument("--reward", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    reward, report = evaluate(args.answer, args.gt)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{reward}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
