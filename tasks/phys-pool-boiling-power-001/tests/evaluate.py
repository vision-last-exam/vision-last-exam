#!/usr/bin/env python3
"""
Deterministic, exception-safe verifier for vle/phys-pool-boiling-power-001.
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


def is_finite_number(val: Any) -> bool:
    if isinstance(val, bool):
        return False
    if not isinstance(val, (int, float)):
        return False
    return math.isfinite(float(val))


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def evaluate(gt: dict, pred: Any) -> tuple[int, dict]:
    errors: list[str] = []
    if not isinstance(pred, dict):
        return 0, {"pass": False, "errors": ["Prediction root must be a JSON object."]}

    # 1. Exact Rig A ascending order
    gt_order_a = gt["rig_a_ascending_order"]
    pred_order_a = pred.get("rig_a_ascending_order")
    order_a_ok = (
        isinstance(pred_order_a, list)
        and len(pred_order_a) == len(gt_order_a)
        and all(isinstance(x, str) for x in pred_order_a)
        and pred_order_a == gt_order_a
    )
    if not order_a_ok:
        errors.append(f"rig_a_ascending_order mismatch: got {pred_order_a!r}")

    # 2. Exact Rig B ascending order
    gt_order_b = gt["rig_b_ascending_order"]
    pred_order_b = pred.get("rig_b_ascending_order")
    order_b_ok = (
        isinstance(pred_order_b, list)
        and len(pred_order_b) == len(gt_order_b)
        and all(isinstance(x, str) for x in pred_order_b)
        and pred_order_b == gt_order_b
    )
    if not order_b_ok:
        errors.append(f"rig_b_ascending_order mismatch: got {pred_order_b!r}")

    # 3. Exact post-CHF film-boiling clip ID
    gt_film = gt["film_boiling_clip"]
    pred_film = pred.get("film_boiling_clip")
    film_ok = isinstance(pred_film, str) and pred_film == gt_film
    if not film_ok:
        errors.append(f"film_boiling_clip mismatch: got {pred_film!r}")

    # 4. Continuous heater power in Watts for all 7 unseen nucleate-boiling clips
    gt_powers: dict[str, float] = gt["heater_power_w"]
    mre_max_pct = float(gt["tolerances"]["mre_max_pct"])
    max_clip_rel_err_pct = float(gt["tolerances"]["max_clip_rel_err_pct"])

    pred_powers = pred.get("heater_power_w")
    per_clip: dict[str, dict] = {}
    powers_valid = True
    rel_errors_pct: list[float] = []

    if not isinstance(pred_powers, dict):
        powers_valid = False
        errors.append("heater_power_w must be a JSON object.")
    else:
        gt_keys = set(gt_powers.keys())
        pred_keys = set(pred_powers.keys())
        missing = sorted(gt_keys - pred_keys)
        extra = sorted(pred_keys - gt_keys)
        if missing:
            powers_valid = False
            errors.append(f"heater_power_w missing keys: {missing}")
        if extra:
            powers_valid = False
            errors.append(f"heater_power_w unexpected extra keys: {extra}")

        for cid in sorted(gt_powers.keys()):
            true_w = float(gt_powers[cid])
            raw_v = pred_powers.get(cid)
            if not is_finite_number(raw_v) or float(raw_v) <= 0.0:
                powers_valid = False
                per_clip[cid] = {
                    "pred_w": raw_v,
                    "true_w": true_w,
                    "valid": False,
                }
                errors.append(f"heater_power_w[{cid!r}] must be a positive finite number, got {raw_v!r}")
                continue
            pv = float(raw_v)
            rel_err_pct = abs(pv - true_w) / true_w * 100.0
            clip_ok = rel_err_pct <= max_clip_rel_err_pct + BOUNDARY_EPS
            rel_errors_pct.append(rel_err_pct)
            per_clip[cid] = {
                "pred_w": round(pv, 4),
                "true_w": true_w,
                "abs_err_w": round(abs(pv - true_w), 4),
                "rel_err_pct": round(rel_err_pct, 4),
                "within_clip_tol": clip_ok,
            }

    if powers_valid and len(rel_errors_pct) == len(gt_powers):
        mre_pct = sum(rel_errors_pct) / len(rel_errors_pct)
        max_err_pct = max(rel_errors_pct)
        mre_ok = mre_pct <= mre_max_pct + BOUNDARY_EPS
        all_clips_ok = max_err_pct <= max_clip_rel_err_pct + BOUNDARY_EPS
        if not mre_ok:
            errors.append(f"MRE {mre_pct:.3f}% exceeds tolerance {mre_max_pct:.1f}%")
        if not all_clips_ok:
            errors.append(f"Max per-clip relative error {max_err_pct:.3f}% exceeds tolerance {max_clip_rel_err_pct:.1f}%")
    else:
        mre_pct = None
        max_err_pct = None
        mre_ok = False
        all_clips_ok = False

    passed = bool(order_a_ok and order_b_ok and film_ok and powers_valid and mre_ok and all_clips_ok)
    report = {
        "pass": passed,
        "reward": 1 if passed else 0,
        "checks": {
            "rig_a_order_ok": order_a_ok,
            "rig_b_order_ok": order_b_ok,
            "film_boiling_clip_ok": film_ok,
            "powers_schema_valid": powers_valid,
            "mre_ok": mre_ok,
            "all_clips_within_tol": all_clips_ok,
        },
        "metrics": {
            "mre_pct": round(mre_pct, 4) if mre_pct is not None else None,
            "max_clip_rel_err_pct": round(max_err_pct, 4) if max_err_pct is not None else None,
            "mre_tolerance_pct": mre_max_pct,
            "clip_tolerance_pct": max_clip_rel_err_pct,
        },
        "per_clip": per_clip,
        "errors": errors,
    }
    return (1 if passed else 0), report


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate vle/phys-pool-boiling-power-001")
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    try:
        gt = json.loads(args.gt.read_text(encoding="utf-8"))
    except Exception as exc:
        write_outputs(args.reward, args.report, 0, {"pass": False, "errors": [f"Failed to read GT: {exc}"]})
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
