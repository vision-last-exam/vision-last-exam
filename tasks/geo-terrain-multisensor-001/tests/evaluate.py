#!/usr/bin/env python3
"""Strict binary verifier for vle/geo-terrain-multisensor-001 (10-terrain 6-DOF 3D oblique perspective TRN)."""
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


def circ_angle_err(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def evaluate(gt: dict[str, Any], pred: Any) -> dict[str, Any]:
    gt_terrains: dict[str, dict[str, Any]] = gt["terrains"]
    pos_tol = float(gt["pos_tol_px"])
    az_tol = float(gt["azimuth_tol_deg"])
    tilt_tol = float(gt["off_nadir_tol_deg"])
    roll_tol = float(gt["roll_tol_deg"])
    slant_tol = float(gt["slant_range_tol_m"])
    expected_d = sorted(gt_terrains.keys())
    expected_t = sorted(v["tir_id"] for v in gt_terrains.values())
    expected_s = sorted(v["swir_id"] for v in gt_terrains.values())

    report: dict[str, Any] = {
        "task": gt["task"],
        "valid_format": False,
        "pos_tol_px": pos_tol,
        "azimuth_tol_deg": az_tol,
        "off_nadir_tol_deg": tilt_tol,
        "roll_tol_deg": roll_tol,
        "slant_range_tol_m": slant_tol,
        "matched_terrains": 0,
        "matched_tir_id": 0,
        "matched_tir_full": 0,
        "matched_swir_id": 0,
        "matched_swir_full": 0,
        "total_terrains": len(expected_d),
        "max_tir_pos_err_px": None,
        "max_tir_az_err_deg": None,
        "max_tir_tilt_err_deg": None,
        "max_tir_roll_err_deg": None,
        "max_tir_slant_err_m": None,
        "max_swir_pos_err_px": None,
        "max_swir_az_err_deg": None,
        "max_swir_tilt_err_deg": None,
        "max_swir_roll_err_deg": None,
        "max_swir_slant_err_m": None,
        "per_terrain": {},
        "passed": False,
        "reward": 0,
        "error": None,
    }

    if not isinstance(pred, dict) or set(pred.keys()) != {"terrains"}:
        report["error"] = "Top-level JSON must be an object with exact key {'terrains'}"
        return report

    pt = pred["terrains"]
    if not isinstance(pt, dict) or sorted(pt.keys()) != expected_d:
        report["error"] = f"'terrains' must be an object with exact keys {expected_d}"
        return report

    req_fields = {
        "tir_id", "tir_cx", "tir_cy", "tir_azimuth_deg", "tir_off_nadir_deg", "tir_roll_deg", "tir_slant_range_m",
        "swir_id", "swir_cx", "swir_cy", "swir_azimuth_deg", "swir_off_nadir_deg", "swir_roll_deg", "swir_slant_range_m",
    }
    parsed: dict[str, dict[str, Any]] = {}
    seen_t: list[str] = []
    seen_s: list[str] = []

    for did in expected_d:
        row = pt[did]
        if not isinstance(row, dict) or set(row.keys()) != req_fields:
            report["error"] = f"terrains[{did}] must have exact keys {sorted(req_fields)}"
            return report
        tid, sid = row["tir_id"], row["swir_id"]
        if not isinstance(tid, str) or not isinstance(sid, str):
            report["error"] = f"terrains[{did}] tir_id and swir_id must be strings"
            return report
        try:
            p_row: dict[str, Any] = {"tir_id": tid, "swir_id": sid}
            for k in req_fields - {"tir_id", "swir_id"}:
                p_row[k] = parse_finite_float(row[k], f"terrains[{did}].{k}")
        except ValueError as exc:
            report["error"] = str(exc)
            return report
        if p_row["tir_slant_range_m"] <= 0.0 or p_row["swir_slant_range_m"] <= 0.0:
            report["error"] = f"terrains[{did}] slant_range_m must be positive"
            return report
        if not (0.0 < p_row["tir_off_nadir_deg"] < 90.0) or not (0.0 < p_row["swir_off_nadir_deg"] < 90.0):
            report["error"] = f"terrains[{did}] off_nadir_deg must lie strictly in (0, 90)"
            return report
        seen_t.append(tid)
        seen_s.append(sid)
        parsed[did] = p_row

    if sorted(seen_t) != expected_t:
        report["error"] = f"tir_id values must form a 1-to-1 bijection onto {expected_t}"
        return report
    if sorted(seen_s) != expected_s:
        report["error"] = f"swir_id values must form a 1-to-1 bijection onto {expected_s}"
        return report

    report["valid_format"] = True
    eps = 1e-6

    m_all = m_tid = m_tfull = m_sid = m_sfull = 0
    max_t = [0.0] * 5
    max_s = [0.0] * 5
    for did in expected_d:
        p = parsed[did]
        g = gt_terrains[did]

        tid_ok = p["tir_id"] == g["tir_id"]
        tp = math.hypot(p["tir_cx"] - g["tir_cx"], p["tir_cy"] - g["tir_cy"])
        ta = circ_angle_err(p["tir_azimuth_deg"], g["tir_azimuth_deg"])
        tt = abs(p["tir_off_nadir_deg"] - g["tir_off_nadir_deg"])
        tr = circ_angle_err(p["tir_roll_deg"], g["tir_roll_deg"])
        ts = abs(p["tir_slant_range_m"] - g["tir_slant_range_m"])
        tfull = (
            tid_ok
            and tp <= pos_tol + eps
            and ta <= az_tol + eps
            and tt <= tilt_tol + eps
            and tr <= roll_tol + eps
            and ts <= slant_tol + eps
        )

        sid_ok = p["swir_id"] == g["swir_id"]
        sp = math.hypot(p["swir_cx"] - g["swir_cx"], p["swir_cy"] - g["swir_cy"])
        sa = circ_angle_err(p["swir_azimuth_deg"], g["swir_azimuth_deg"])
        st = abs(p["swir_off_nadir_deg"] - g["swir_off_nadir_deg"])
        sr = circ_angle_err(p["swir_roll_deg"], g["swir_roll_deg"])
        ss = abs(p["swir_slant_range_m"] - g["swir_slant_range_m"])
        sfull = (
            sid_ok
            and sp <= pos_tol + eps
            and sa <= az_tol + eps
            and st <= tilt_tol + eps
            and sr <= roll_tol + eps
            and ss <= slant_tol + eps
        )

        both_ok = tfull and sfull
        m_tid += int(tid_ok)
        m_tfull += int(tfull)
        m_sid += int(sid_ok)
        m_sfull += int(sfull)
        m_all += int(both_ok)
        for i, v in enumerate((tp, ta, tt, tr, ts)):
            max_t[i] = max(max_t[i], v)
        for i, v in enumerate((sp, sa, st, sr, ss)):
            max_s[i] = max(max_s[i], v)

        report["per_terrain"][did] = {
            "tir_id_matched": tid_ok,
            "tir_pos_err_px": round(tp, 3),
            "tir_az_err_deg": round(ta, 3),
            "tir_tilt_err_deg": round(tt, 3),
            "tir_roll_err_deg": round(tr, 3),
            "tir_slant_err_m": round(ts, 2),
            "tir_full_matched": tfull,
            "swir_id_matched": sid_ok,
            "swir_pos_err_px": round(sp, 3),
            "swir_az_err_deg": round(sa, 3),
            "swir_tilt_err_deg": round(st, 3),
            "swir_roll_err_deg": round(sr, 3),
            "swir_slant_err_m": round(ss, 2),
            "swir_full_matched": sfull,
            "matched": both_ok,
        }

    report["matched_terrains"] = m_all
    report["matched_tir_id"] = m_tid
    report["matched_tir_full"] = m_tfull
    report["matched_swir_id"] = m_sid
    report["matched_swir_full"] = m_sfull
    report["max_tir_pos_err_px"] = round(max_t[0], 3)
    report["max_tir_az_err_deg"] = round(max_t[1], 3)
    report["max_tir_tilt_err_deg"] = round(max_t[2], 3)
    report["max_tir_roll_err_deg"] = round(max_t[3], 3)
    report["max_tir_slant_err_m"] = round(max_t[4], 2)
    report["max_swir_pos_err_px"] = round(max_s[0], 3)
    report["max_swir_az_err_deg"] = round(max_s[1], 3)
    report["max_swir_tilt_err_deg"] = round(max_s[2], 3)
    report["max_swir_roll_err_deg"] = round(max_s[3], 3)
    report["max_swir_slant_err_m"] = round(max_s[4], 2)
    report["passed"] = m_all == len(expected_d)
    report["reward"] = 1 if report["passed"] else 0
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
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
            "matched_terrains": 0,
            "total_terrains": len(gt["terrains"]),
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
                "matched_terrains": 0,
                "total_terrains": len(gt["terrains"]),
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
