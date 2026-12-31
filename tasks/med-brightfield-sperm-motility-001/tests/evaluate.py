#!/usr/bin/env python3
"""
Deterministic, exception-safe verifier for vle/med-brightfield-sperm-motility-001.
Pure Python standard library only.
"""
import argparse
import json
import math
from pathlib import Path
from typing import Any

BOUNDARY_EPS = 1e-9


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"Duplicate JSON key detected: {k!r}")
        out[k] = v
    return out


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {token!r}")


def _to_finite_float(val: Any) -> float | None:
    if isinstance(val, bool):
        return None
    if not isinstance(val, (int, float)):
        return None
    try:
        fv = float(val)
    except (OverflowError, ValueError, TypeError):
        return None
    return fv if math.isfinite(fv) else None


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def evaluate(gt: dict, pred: Any) -> tuple[int, dict]:
    errors: list[str] = []
    if not isinstance(pred, dict):
        return 0, {"pass": False, "reward": 0, "errors": ["Prediction root must be a JSON object."]}

    # 1. Exact ascending motility_pct order
    gt_order = gt["motility_ascending_order"]
    pred_order = pred.get("motility_ascending_order")
    order_ok = (
        isinstance(pred_order, list)
        and len(pred_order) == len(gt_order)
        and all(isinstance(x, str) for x in pred_order)
        and pred_order == gt_order
    )
    if not order_ok:
        errors.append("motility_ascending_order mismatch.")

    # 2. Exact highest immotile clip ID
    gt_high_imm = gt["highest_immotile_clip"]
    pred_high_imm = pred.get("highest_immotile_clip")
    high_imm_ok = isinstance(pred_high_imm, str) and pred_high_imm == gt_high_imm
    if not high_imm_ok:
        errors.append("highest_immotile_clip mismatch.")

    tols = gt["tolerances"]

    # 3. Continuous motility_pct in [0, 100] (MAE & max abs error in percentage points)
    gt_mot: dict[str, float] = gt["motility_pct"]
    pred_mot = pred.get("motility_pct")
    mot_valid = True
    mot_abs_errs: list[float] = []
    mot_per_clip: dict[str, dict] = {}
    mot_mae_tol = float(tols["motility_mae_max_pp"])
    mot_clip_tol = float(tols["motility_max_clip_abs_err_pp"])

    if not isinstance(pred_mot, dict):
        mot_valid = False
        errors.append("motility_pct must be a JSON object.")
    else:
        missing = sorted(set(gt_mot.keys()) - set(pred_mot.keys()))
        extra = sorted(set(pred_mot.keys()) - set(gt_mot.keys()))
        if missing:
            mot_valid = False
            errors.append(f"motility_pct missing keys: {missing}")
        if extra:
            mot_valid = False
            errors.append(f"motility_pct unexpected extra keys: {extra}")
        for cid in sorted(gt_mot.keys()):
            true_v = float(gt_mot[cid])
            fv = _to_finite_float(pred_mot.get(cid))
            if fv is None or fv < -BOUNDARY_EPS or fv > 100.0 + BOUNDARY_EPS:
                mot_valid = False
                mot_per_clip[cid] = {"pred": repr(pred_mot.get(cid)), "true": true_v, "valid": False}
                errors.append(f"motility_pct[{cid!r}] must be a finite number in [0, 100].")
                continue
            ae = abs(fv - true_v)
            mot_abs_errs.append(ae)
            mot_per_clip[cid] = {
                "pred": round(fv, 4),
                "true": true_v,
                "abs_err_pp": round(ae, 4),
                "within_clip_tol": ae <= mot_clip_tol + BOUNDARY_EPS,
            }

    if mot_valid and len(mot_abs_errs) == len(gt_mot):
        mot_mae = sum(mot_abs_errs) / len(mot_abs_errs)
        mot_max = max(mot_abs_errs)
        mot_mae_ok = mot_mae <= mot_mae_tol + BOUNDARY_EPS
        mot_clips_ok = mot_max <= mot_clip_tol + BOUNDARY_EPS
        if not mot_mae_ok:
            errors.append(f"motility_pct MAE {mot_mae:.3f} pp exceeds tolerance {mot_mae_tol:.1f} pp")
        if not mot_clips_ok:
            errors.append(f"motility_pct max abs err {mot_max:.3f} pp exceeds tolerance {mot_clip_tol:.1f} pp")
    else:
        mot_mae, mot_max, mot_mae_ok, mot_clips_ok = None, None, False, False

    # 4. Continuous mean_total_sperm_count > 0 (MRE & max rel error %)
    gt_tot: dict[str, float] = gt["mean_total_sperm_count"]
    pred_tot = pred.get("mean_total_sperm_count")
    tot_valid = True
    tot_rel_errs: list[float] = []
    tot_per_clip: dict[str, dict] = {}
    tot_mre_tol = float(tols["total_count_mre_max_pct"])
    tot_clip_tol = float(tols["total_count_max_clip_rel_err_pct"])

    if not isinstance(pred_tot, dict):
        tot_valid = False
        errors.append("mean_total_sperm_count must be a JSON object.")
    else:
        missing = sorted(set(gt_tot.keys()) - set(pred_tot.keys()))
        extra = sorted(set(pred_tot.keys()) - set(gt_tot.keys()))
        if missing:
            tot_valid = False
            errors.append(f"mean_total_sperm_count missing keys: {missing}")
        if extra:
            tot_valid = False
            errors.append(f"mean_total_sperm_count unexpected extra keys: {extra}")
        for cid in sorted(gt_tot.keys()):
            true_v = float(gt_tot[cid])
            fv = _to_finite_float(pred_tot.get(cid))
            if fv is None or fv <= 0.0:
                tot_valid = False
                tot_per_clip[cid] = {"pred": repr(pred_tot.get(cid)), "true": true_v, "valid": False}
                errors.append(f"mean_total_sperm_count[{cid!r}] must be a positive finite number.")
                continue
            re_pct = abs(fv - true_v) / true_v * 100.0
            tot_rel_errs.append(re_pct)
            tot_per_clip[cid] = {
                "pred": round(fv, 4),
                "true": true_v,
                "rel_err_pct": round(re_pct, 4),
                "within_clip_tol": re_pct <= tot_clip_tol + BOUNDARY_EPS,
            }

    if tot_valid and len(tot_rel_errs) == len(gt_tot):
        tot_mre = sum(tot_rel_errs) / len(tot_rel_errs)
        tot_max = max(tot_rel_errs)
        tot_mre_ok = tot_mre <= tot_mre_tol + BOUNDARY_EPS
        tot_clips_ok = tot_max <= tot_clip_tol + BOUNDARY_EPS
        if not tot_mre_ok:
            errors.append(f"mean_total_sperm_count MRE {tot_mre:.3f}% exceeds tolerance {tot_mre_tol:.1f}%")
        if not tot_clips_ok:
            errors.append(f"mean_total_sperm_count max rel err {tot_max:.3f}% exceeds tolerance {tot_clip_tol:.1f}%")
    else:
        tot_mre, tot_max, tot_mre_ok, tot_clips_ok = None, None, False, False

    passed = bool(
        order_ok
        and high_imm_ok
        and mot_valid
        and mot_mae_ok
        and mot_clips_ok
        and tot_valid
        and tot_mre_ok
        and tot_clips_ok
    )
    report = {
        "pass": passed,
        "reward": 1 if passed else 0,
        "checks": {
            "motility_order_ok": order_ok,
            "highest_immotile_clip_ok": high_imm_ok,
            "motility_schema_valid": mot_valid,
            "motility_mae_ok": mot_mae_ok,
            "motility_all_clips_within_tol": mot_clips_ok,
            "total_count_schema_valid": tot_valid,
            "total_count_mre_ok": tot_mre_ok,
            "total_count_all_clips_within_tol": tot_clips_ok,
        },
        "metrics": {
            "motility_mae_pp": round(mot_mae, 4) if mot_mae is not None else None,
            "motility_max_abs_err_pp": round(mot_max, 4) if mot_max is not None else None,
            "motility_mae_tol_pp": mot_mae_tol,
            "motility_clip_tol_pp": mot_clip_tol,
            "total_count_mre_pct": round(tot_mre, 4) if tot_mre is not None else None,
            "total_count_max_rel_err_pct": round(tot_max, 4) if tot_max is not None else None,
            "total_count_mre_tol_pct": tot_mre_tol,
            "total_count_clip_tol_pct": tot_clip_tol,
        },
        "motility_per_clip": mot_per_clip,
        "total_count_per_clip": tot_per_clip,
        "errors": errors,
    }
    return (1 if passed else 0), report


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate vle/med-brightfield-sperm-motility-001")
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    try:
        gt = json.loads(args.gt.read_text(encoding="utf-8"))
    except Exception as exc:
        write_outputs(args.reward, args.report, 0, {"pass": False, "reward": 0, "errors": [f"Failed to read GT: {exc}"]})
        return 2

    if not args.pred.is_file():
        write_outputs(
            args.reward,
            args.report,
            0,
            {"pass": False, "reward": 0, "errors": [f"Prediction file not found: {args.pred}"]},
        )
        return 0

    try:
        raw_text = args.pred.read_text(encoding="utf-8")
        pred = json.loads(
            raw_text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_json_constant,
        )
    except Exception as exc:
        write_outputs(
            args.reward,
            args.report,
            0,
            {"pass": False, "reward": 0, "errors": [f"Invalid JSON in prediction file: {exc}"]},
        )
        return 0

    try:
        reward, report = evaluate(gt, pred)
    except Exception as exc:
        write_outputs(
            args.reward,
            args.report,
            0,
            {"pass": False, "reward": 0, "errors": [f"Unexpected evaluation error: {exc}"]},
        )
        return 0

    write_outputs(args.reward, args.report, reward, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
