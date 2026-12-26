#!/usr/bin/env python3
"""Strict deterministic verifier for phys-piv-vortex-001."""

from __future__ import annotations

import argparse
import json
import math
import os
from typing import Any


class StrictJSONError(ValueError):
    """Raised when prediction JSON violates strict schema or parsing rules."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise StrictJSONError(f"Duplicate JSON object key: {k!r}")
        obj[k] = v
    return obj


def _reject_nonfinite_constant(token: str) -> None:
    raise StrictJSONError(f"Non-finite JSON constant rejected: {token!r}")


def load_strict_json(path: str) -> Any:
    if not os.path.isfile(path):
        raise StrictJSONError(f"Prediction file does not exist: {path}")
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
    except Exception as exc:
        raise StrictJSONError(f"Unable to read prediction file: {exc}") from exc
    if not raw.strip():
        raise StrictJSONError("Prediction file is empty")
    try:
        return json.loads(
            raw,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonfinite_constant,
        )
    except StrictJSONError:
        raise
    except Exception as exc:
        raise StrictJSONError(f"Invalid JSON syntax: {exc}") from exc


def as_finite_float(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise StrictJSONError(f"Field {field} must be a finite number, got {type(value).__name__}")
    val = float(value)
    if not math.isfinite(val):
        raise StrictJSONError(f"Field {field} must be finite, got {value!r}")
    return val


def as_exact_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise StrictJSONError(f"Field {field} must be an integer, got {type(value).__name__}")
    return int(value)


def evaluate_prediction(pred_path: str, gt_path: str) -> tuple[int, dict[str, Any]]:
    with open(gt_path, "r", encoding="utf-8") as f:
        gt = json.load(f)

    tol = gt["tolerances"]
    report: dict[str, Any] = {
        "task_id": gt["task_id"],
        "reward": 0,
        "valid_schema": False,
        "failures": [],
        "tolerances": tol,
        "metrics": {},
    }

    try:
        pred = load_strict_json(pred_path)
    except StrictJSONError as exc:
        report["failures"].append(str(exc))
        return 0, report

    if not isinstance(pred, dict):
        report["failures"].append("Top-level prediction JSON must be an object")
        return 0, report

    required_top = {"flows", "fastest_flow_id", "cw_flow_ids"}
    missing_top = sorted(required_top - set(pred.keys()))
    extra_top = sorted(set(pred.keys()) - required_top)
    if missing_top or extra_top:
        report["failures"].append(
            f"Top-level keys mismatch: missing={missing_top}, extra={extra_top}"
        )
        return 0, report

    if not isinstance(pred["flows"], list):
        report["failures"].append("Field 'flows' must be a list")
        return 0, report

    gt_flows_by_id = {f["flow_id"]: f for f in gt["flows"]}
    pred_flows_by_id: dict[str, dict[str, Any]] = {}

    for idx, fitem in enumerate(pred["flows"]):
        if not isinstance(fitem, dict):
            report["failures"].append(f"flows[{idx}] must be an object")
            return 0, report
        fid = fitem.get("flow_id")
        if not isinstance(fid, str) or fid not in gt_flows_by_id:
            report["failures"].append(f"Invalid or unknown flow_id at flows[{idx}]: {fid!r}")
            return 0, report
        if fid in pred_flows_by_id:
            report["failures"].append(f"Duplicate flow_id in flows list: {fid!r}")
            return 0, report
        pred_flows_by_id[fid] = fitem

    if set(pred_flows_by_id.keys()) != set(gt_flows_by_id.keys()):
        missing_f = sorted(set(gt_flows_by_id.keys()) - set(pred_flows_by_id.keys()))
        report["failures"].append(f"Missing flow_ids: {missing_f}")
        return 0, report

    all_epes: list[float] = []
    per_flow_metrics: dict[str, Any] = {}
    failures: list[str] = []

    try:
        for fid, gt_flow in gt_flows_by_id.items():
            pf = pred_flows_by_id[fid]
            req_fkeys = {"flow_id", "vectors", "dominant_vortex", "roi_mean_speed"}
            if set(pf.keys()) != req_fkeys:
                raise StrictJSONError(
                    f"{fid}: keys mismatch, expected {sorted(req_fkeys)}, got {sorted(pf.keys())}"
                )

            if not isinstance(pf["vectors"], list):
                raise StrictJSONError(f"{fid}: 'vectors' must be a list")

            gt_vecs = {v["point_id"]: v for v in gt_flow["vectors"]}
            pred_vecs: dict[str, dict[str, Any]] = {}
            for vidx, vitem in enumerate(pf["vectors"]):
                if not isinstance(vitem, dict):
                    raise StrictJSONError(f"{fid}.vectors[{vidx}] must be an object")
                req_vkeys = {"point_id", "x", "y", "u", "v"}
                if set(vitem.keys()) != req_vkeys:
                    raise StrictJSONError(
                        f"{fid}.vectors[{vidx}] keys mismatch: got {sorted(vitem.keys())}"
                    )
                pid = vitem["point_id"]
                if not isinstance(pid, str) or pid not in gt_vecs:
                    raise StrictJSONError(f"{fid}: unknown point_id {pid!r}")
                if pid in pred_vecs:
                    raise StrictJSONError(f"{fid}: duplicate point_id {pid!r}")
                px = as_exact_int(vitem["x"], f"{fid}.{pid}.x")
                py = as_exact_int(vitem["y"], f"{fid}.{pid}.y")
                if px != gt_vecs[pid]["x"] or py != gt_vecs[pid]["y"]:
                    raise StrictJSONError(
                        f"{fid}.{pid}: coordinate mismatch expected ({gt_vecs[pid]['x']},{gt_vecs[pid]['y']}), got ({px},{py})"
                    )
                pu = as_finite_float(vitem["u"], f"{fid}.{pid}.u")
                pv = as_finite_float(vitem["v"], f"{fid}.{pid}.v")
                pred_vecs[pid] = {"u": pu, "v": pv}

            if set(pred_vecs.keys()) != set(gt_vecs.keys()):
                missing_p = sorted(set(gt_vecs.keys()) - set(pred_vecs.keys()))
                raise StrictJSONError(f"{fid}: missing point_ids {missing_p}")

            # Dominant vortex schema validation
            dv = pf["dominant_vortex"]
            if not isinstance(dv, dict):
                raise StrictJSONError(f"{fid}.dominant_vortex must be an object")
            req_dvkeys = {"x_core", "y_core", "circulation_sign"}
            if set(dv.keys()) != req_dvkeys:
                raise StrictJSONError(
                    f"{fid}.dominant_vortex keys mismatch: got {sorted(dv.keys())}"
                )
            pred_xc = as_finite_float(dv["x_core"], f"{fid}.dominant_vortex.x_core")
            pred_yc = as_finite_float(dv["y_core"], f"{fid}.dominant_vortex.y_core")
            pred_sign = dv["circulation_sign"]
            if pred_sign not in ("cw", "ccw"):
                raise StrictJSONError(
                    f"{fid}.dominant_vortex.circulation_sign must be 'cw' or 'ccw', got {pred_sign!r}"
                )

            pred_roi_spd = as_finite_float(pf["roi_mean_speed"], f"{fid}.roi_mean_speed")
            if pred_roi_spd < 0.0:
                raise StrictJSONError(f"{fid}.roi_mean_speed must be non-negative")

            # Compute continuous metrics
            flow_epes: list[float] = []
            for pid, gv in gt_vecs.items():
                du = pred_vecs[pid]["u"] - gv["u"]
                dv_err = pred_vecs[pid]["v"] - gv["v"]
                epe = math.hypot(du, dv_err)
                flow_epes.append(epe)
                all_epes.append(epe)
                if epe > tol["per_query_epe_max_px"]:
                    failures.append(
                        f"{fid}.{pid} EPE={epe:.4f} > {tol['per_query_epe_max_px']}"
                    )

            flow_mean_epe = sum(flow_epes) / len(flow_epes)
            flow_rmse_epe = math.sqrt(sum(e * e for e in flow_epes) / len(flow_epes))
            flow_max_epe = max(flow_epes)
            if flow_mean_epe > tol["per_flow_mean_epe_max_px"]:
                failures.append(
                    f"{fid} mean EPE={flow_mean_epe:.4f} > {tol['per_flow_mean_epe_max_px']}"
                )

            gt_dv = gt_flow["dominant_vortex"]
            vortex_err = math.hypot(pred_xc - gt_dv["x_core"], pred_yc - gt_dv["y_core"])
            sign_match = pred_sign == gt_dv["circulation_sign"]
            if vortex_err > tol["vortex_core_error_max_px"]:
                failures.append(
                    f"{fid} vortex core error={vortex_err:.3f}px > {tol['vortex_core_error_max_px']}px"
                )
            if not sign_match:
                failures.append(
                    f"{fid} circulation_sign={pred_sign!r} != {gt_dv['circulation_sign']!r}"
                )

            roi_spd_err = abs(pred_roi_spd - gt_flow["roi_mean_speed"])
            if roi_spd_err > tol["roi_mean_speed_abs_err_max_px"]:
                failures.append(
                    f"{fid} roi_mean_speed abs_err={roi_spd_err:.4f} > {tol['roi_mean_speed_abs_err_max_px']}"
                )

            per_flow_metrics[fid] = {
                "mean_epe_px": round(flow_mean_epe, 6),
                "rmse_epe_px": round(flow_rmse_epe, 6),
                "max_epe_px": round(flow_max_epe, 6),
                "vortex_core_error_px": round(vortex_err, 4),
                "circulation_sign_match": sign_match,
                "roi_mean_speed_abs_err_px": round(roi_spd_err, 6),
            }

        # Top-level cross-flow physical summary checks
        pred_fastest = pred["fastest_flow_id"]
        if not isinstance(pred_fastest, str):
            raise StrictJSONError("fastest_flow_id must be a string")
        fastest_match = pred_fastest == gt["fastest_flow_id"]
        if not fastest_match:
            failures.append(
                f"fastest_flow_id={pred_fastest!r} != {gt['fastest_flow_id']!r}"
            )

        pred_cw = pred["cw_flow_ids"]
        if not isinstance(pred_cw, list) or not all(isinstance(x, str) for x in pred_cw):
            raise StrictJSONError("cw_flow_ids must be a list of strings")
        if len(pred_cw) != len(set(pred_cw)):
            raise StrictJSONError("cw_flow_ids contains duplicate entries")
        if pred_cw != sorted(pred_cw):
            raise StrictJSONError("cw_flow_ids must be lexicographically sorted")
        cw_match = pred_cw == gt["cw_flow_ids"]
        if not cw_match:
            failures.append(f"cw_flow_ids={pred_cw!r} != {gt['cw_flow_ids']!r}")

    except StrictJSONError as exc:
        report["failures"].append(str(exc))
        return 0, report

    report["valid_schema"] = True
    global_mean_epe = sum(all_epes) / len(all_epes)
    global_rmse_epe = math.sqrt(sum(e * e for e in all_epes) / len(all_epes))
    global_max_epe = max(all_epes)

    if global_mean_epe > tol["global_mean_epe_max_px"]:
        failures.append(
            f"global mean EPE={global_mean_epe:.4f} > {tol['global_mean_epe_max_px']}"
        )

    report["metrics"] = {
        "num_queries": len(all_epes),
        "global_mean_epe_px": round(global_mean_epe, 6),
        "global_rmse_epe_px": round(global_rmse_epe, 6),
        "global_max_epe_px": round(global_max_epe, 6),
        "max_vortex_core_error_px": round(
            max(m["vortex_core_error_px"] for m in per_flow_metrics.values()), 4
        ),
        "vortex_sign_accuracy": sum(
            1 for m in per_flow_metrics.values() if m["circulation_sign_match"]
        )
        / len(per_flow_metrics),
        "max_roi_mean_speed_abs_err_px": round(
            max(m["roi_mean_speed_abs_err_px"] for m in per_flow_metrics.values()), 6
        ),
        "fastest_flow_match": fastest_match,
        "cw_flow_ids_match": cw_match,
        "per_flow": per_flow_metrics,
    }
    report["failures"] = failures
    reward = 1 if len(failures) == 0 else 0
    report["reward"] = reward
    return reward, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate phys-piv-vortex-001 prediction.")
    parser.add_argument("--pred", required=True, help="Path to predicted answer.json")
    parser.add_argument("--gt", required=True, help="Path to ground-truth gt.json")
    parser.add_argument("--reward", required=True, help="Path to output reward.txt")
    parser.add_argument("--report", required=True, help="Path to output report.json")
    args = parser.parse_args()

    reward, report = evaluate_prediction(args.pred, args.gt)

    os.makedirs(os.path.dirname(os.path.abspath(args.reward)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.reward, "w", encoding="utf-8") as f:
        f.write(f"{reward}\n")
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
