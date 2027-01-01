#!/usr/bin/env python3
"""Strict binary verifier for vle/med-mri-3d-reslice-001 (multi-patient 7-DOF Sim(3) + chirality)."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


def load_json_strict(path: Path) -> Any:
    def no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"Duplicate JSON key: {k!r}")
            obj[k] = v
        return obj

    def reject_const(tok: str) -> Any:
        raise ValueError(f"Non-standard JSON constant: {tok!r}")

    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=no_dup_pairs,
        parse_constant=reject_const,
    )


def parse_finite_float(val: Any, label: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{label} must be a finite JSON number")
    try:
        f = float(val)
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"{label} overflows float") from exc
    if not math.isfinite(f):
        raise ValueError(f"{label} must be finite")
    return f


def parse_vec3(val: Any, label: str) -> list[float]:
    if not isinstance(val, list) or len(val) != 3:
        raise ValueError(f"{label} must be a 3-element JSON array")
    return [parse_finite_float(item, f"{label}[{i}]") for i, item in enumerate(val)]


def vec_norm(v: list[float]) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def vec_dot(a: list[float], b: list[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def angle_deg(a: list[float], b: list[float]) -> float:
    na = vec_norm(a)
    nb = vec_norm(b)
    cos_t = max(-1.0, min(1.0, vec_dot(a, b) / (na * nb)))
    return math.degrees(math.acos(cos_t))


def evaluate(gt: dict[str, Any], pred: Any) -> dict[str, Any]:
    gt_slices: dict[str, dict[str, Any]] = gt["slices"]
    valid_patients = set(gt["patients"].keys())
    center_tol = float(gt["center_tol_mm"])
    angle_tol = float(gt["angle_tol_deg"])
    scale_tol = float(gt["scale_tol_mm_per_px"])
    expected_keys = sorted(gt_slices.keys())

    report: dict[str, Any] = {
        "task": gt["task"],
        "valid_format": False,
        "center_tol_mm": center_tol,
        "angle_tol_deg": angle_tol,
        "scale_tol_mm_per_px": scale_tol,
        "matched_patient": 0,
        "matched_slices": 0,
        "total_slices": len(expected_keys),
        "max_center_err_mm": None,
        "max_u_err_deg": None,
        "max_v_err_deg": None,
        "max_scale_err": None,
        "per_slice": {},
        "passed": False,
        "reward": 0,
        "error": None,
    }

    if not isinstance(pred, dict) or set(pred.keys()) != {"slices"}:
        report["error"] = "Top-level JSON must be an object with exact key {'slices'}"
        return report

    pred_slices = pred["slices"]
    if not isinstance(pred_slices, dict):
        report["error"] = "'slices' must be a JSON object"
        return report

    if sorted(pred_slices.keys()) != expected_keys:
        report["error"] = f"'slices' keys must exactly match {expected_keys}"
        return report

    req_fields = {"patient_id", "center", "u", "v", "scale_mm_per_px"}
    parsed: dict[str, tuple[str, list[float], list[float], list[float], float]] = {}
    for qid in expected_keys:
        entry = pred_slices[qid]
        if not isinstance(entry, dict) or set(entry.keys()) != req_fields:
            report["error"] = f"slices[{qid}] must be an object with exact keys {sorted(req_fields)}"
            return report
        pid = entry["patient_id"]
        if not isinstance(pid, str) or pid not in valid_patients:
            report["error"] = f"slices[{qid}].patient_id must be one of {sorted(valid_patients)}"
            return report
        try:
            c = parse_vec3(entry["center"], f"slices[{qid}].center")
            u = parse_vec3(entry["u"], f"slices[{qid}].u")
            v = parse_vec3(entry["v"], f"slices[{qid}].v")
            sc = parse_finite_float(entry["scale_mm_per_px"], f"slices[{qid}].scale_mm_per_px")
        except ValueError as exc:
            report["error"] = str(exc)
            return report
        if sc <= 0.0:
            report["error"] = f"slices[{qid}].scale_mm_per_px must be positive"
            return report

        nu = vec_norm(u)
        nv = vec_norm(v)
        if not (0.95 <= nu <= 1.05):
            report["error"] = f"slices[{qid}].u norm {nu:.4f} outside [0.95, 1.05]"
            return report
        if not (0.95 <= nv <= 1.05):
            report["error"] = f"slices[{qid}].v norm {nv:.4f} outside [0.95, 1.05]"
            return report
        dot_uv = abs(vec_dot(u, v) / (nu * nv))
        if dot_uv > 0.05:
            report["error"] = f"slices[{qid}] u and v are not orthogonal (|u.v|={dot_uv:.4f} > 0.05)"
            return report
        parsed[qid] = (pid, c, u, v, sc)

    report["valid_format"] = True

    matched_pat = 0
    matched = 0
    max_c = 0.0
    max_u = 0.0
    max_v = 0.0
    max_s = 0.0
    for qid in expected_keys:
        pid_pred, c_pred, u_pred, v_pred, sc_pred = parsed[qid]
        g = gt_slices[qid]
        pat_ok = pid_pred == g["patient_id"]
        if pat_ok:
            matched_pat += 1
        c_err = math.sqrt(sum((c_pred[k] - g["center"][k]) ** 2 for k in range(3)))
        u_err = angle_deg(u_pred, g["u"])
        v_err = angle_deg(v_pred, g["v"])
        s_err = abs(sc_pred - float(g["scale_mm_per_px"]))

        eps = 1e-6
        ok = (
            pat_ok
            and (c_err <= center_tol + eps)
            and (u_err <= angle_tol + eps)
            and (v_err <= angle_tol + eps)
            and (s_err <= scale_tol + eps)
        )
        if ok:
            matched += 1
        max_c = max(max_c, c_err)
        max_u = max(max_u, u_err)
        max_v = max(max_v, v_err)
        max_s = max(max_s, s_err)

        report["per_slice"][qid] = {
            "patient_matched": pat_ok,
            "center_err_mm": round(c_err, 4),
            "u_err_deg": round(u_err, 4),
            "v_err_deg": round(v_err, 4),
            "scale_err": round(s_err, 4),
            "ok": ok,
        }

    report["matched_patient"] = matched_pat
    report["matched_slices"] = matched
    report["max_center_err_mm"] = round(max_c, 4)
    report["max_u_err_deg"] = round(max_u, 4)
    report["max_v_err_deg"] = round(max_v, 4)
    report["max_scale_err"] = round(max_s, 4)
    report["passed"] = matched == len(expected_keys)
    report["reward"] = 1 if report["passed"] else 0
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify vle/med-mri-3d-reslice-001 predictions.")
    parser.add_argument("--gt", type=Path, required=True)
    parser.add_argument("--pred", type=Path, required=True)
    parser.add_argument("--reward", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    gt = load_json_strict(args.gt)
    if not args.pred.is_file():
        report = {
            "task": gt["task"],
            "valid_format": False,
            "center_tol_mm": float(gt["center_tol_mm"]),
            "angle_tol_deg": float(gt["angle_tol_deg"]),
            "scale_tol_mm_per_px": float(gt["scale_tol_mm_per_px"]),
            "matched_patient": 0,
            "matched_slices": 0,
            "total_slices": len(gt["slices"]),
            "max_center_err_mm": None,
            "max_u_err_deg": None,
            "max_v_err_deg": None,
            "max_scale_err": None,
            "per_slice": {},
            "passed": False,
            "reward": 0,
            "error": f"Prediction file not found: {args.pred}",
        }
    else:
        try:
            pred = load_json_strict(args.pred)
            report = evaluate(gt, pred)
        except Exception as exc:
            report = {
                "task": gt["task"],
                "valid_format": False,
                "center_tol_mm": float(gt["center_tol_mm"]),
                "angle_tol_deg": float(gt["angle_tol_deg"]),
                "scale_tol_mm_per_px": float(gt["scale_tol_mm_per_px"]),
                "matched_patient": 0,
                "matched_slices": 0,
                "total_slices": len(gt["slices"]),
                "max_center_err_mm": None,
                "max_u_err_deg": None,
                "max_v_err_deg": None,
                "max_scale_err": None,
                "per_slice": {},
                "passed": False,
                "reward": 0,
                "error": f"Invalid JSON: {exc}",
            }

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
