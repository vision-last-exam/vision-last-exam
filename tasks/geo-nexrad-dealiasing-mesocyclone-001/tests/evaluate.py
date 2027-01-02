#!/usr/bin/env python3
"""Strict, crash-free verifier for `geo-nexrad-dealiasing-mesocyclone-001`."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

VALID_K = {-2, -1, 0, 1, 2}
RADAR_XY_TOL_PX = 4.5
TDS_XY_TOL_PX = 6.5
P99_TOL_MPS = 3.5
VEL_TOL_MPS = 2.2
MIN_STORMS_PASS = 10
MIN_PROBES_PASS = 33


def _reject_constant(tok: str) -> None:
    raise ValueError(f"Non-standard JSON constant rejected: {tok}")


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    stripped_seen: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Non-string JSON key")
        sk = k.strip()
        if k in out or sk in stripped_seen:
            raise ValueError(f"Duplicate or whitespace-colliding JSON key: {k!r}")
        out[k] = v
        stripped_seen.add(sk)
    return out


def strict_json_loads(raw: str) -> object:
    return json.loads(
        raw,
        parse_constant=_reject_constant,
        object_pairs_hook=_reject_duplicate_keys,
    )


def _to_finite_float(x: object) -> float | None:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    try:
        val = float(x)
    except (OverflowError, ValueError, TypeError):
        return None
    return val if math.isfinite(val) else None


def _valid_xy(v: object) -> tuple[float, float] | None:
    if not isinstance(v, (list, tuple)) or len(v) != 2:
        return None
    fx, fy = _to_finite_float(v[0]), _to_finite_float(v[1])
    if fx is None or fy is None:
        return None
    if not (0.0 <= fx < 384.0 and 0.0 <= fy < 384.0):
        return None
    return (fx, fy)


def grade_predictions(pred_doc: object, gt_doc: dict) -> tuple[int, dict]:
    gt_storms = gt_doc["storms"]
    gt_probes = gt_doc["velocity_probes"]

    if not isinstance(pred_doc, dict) or set(pred_doc.keys()) != {"storms", "velocity_probes"}:
        return 0, {"status": "invalid_root_or_keys", "reward": 0}
    sub_s = pred_doc.get("storms")
    sub_p = pred_doc.get("velocity_probes")
    if not isinstance(sub_s, dict) or not isinstance(sub_p, dict):
        return 0, {"status": "missing_top_keys", "reward": 0}
    if set(sub_s.keys()) != set(gt_storms.keys()) or set(sub_p.keys()) != set(gt_probes.keys()):
        return 0, {"status": "key_mismatch", "reward": 0}

    s_passed = 0
    s_details = {}
    req_s_keys = {"radar_origin_xy", "has_tornadic_debris_signature", "tds_vortex_last_xy", "p99_precip_speed_mps"}
    for sid, g in sorted(gt_storms.items()):
        rec = sub_s.get(sid)
        if not isinstance(rec, dict) or set(rec.keys()) != req_s_keys:
            return 0, {"status": "invalid_storm_record", "storm_id": sid, "reward": 0}
        rxy = _valid_xy(rec.get("radar_origin_xy"))
        has_tds = rec.get("has_tornadic_debris_signature")
        txy_raw = rec.get("tds_vortex_last_xy")
        p99 = _to_finite_float(rec.get("p99_precip_speed_mps"))
        if rxy is None or not isinstance(has_tds, bool) or p99 is None or p99 < 0.0:
            return 0, {"status": "invalid_storm_fields", "storm_id": sid, "reward": 0}
        if has_tds:
            txy = _valid_xy(txy_raw)
            if txy is None:
                return 0, {"status": "invalid_tds_xy", "storm_id": sid, "reward": 0}
        else:
            if txy_raw is not None:
                return 0, {"status": "non_null_tds_xy_when_false", "storm_id": sid, "reward": 0}
            txy = None

        rad_err = math.hypot(rxy[0] - float(g["radar_origin_xy"][0]), rxy[1] - float(g["radar_origin_xy"][1]))
        rad_ok = rad_err <= RADAR_XY_TOL_PX
        tds_ok = has_tds == bool(g["has_tornadic_debris_signature"])
        if tds_ok and has_tds and txy is not None:
            xy_err = math.hypot(txy[0] - float(g["tds_vortex_last_xy"][0]), txy[1] - float(g["tds_vortex_last_xy"][1]))
            xy_ok = xy_err <= TDS_XY_TOL_PX
        else:
            xy_err = 0.0 if (tds_ok and not has_tds) else 999.0
            xy_ok = tds_ok and (not has_tds)

        p99_err = abs(p99 - float(g["p99_precip_speed_mps"]))
        p99_ok = p99_err <= P99_TOL_MPS
        ok = bool(rad_ok and tds_ok and xy_ok and p99_ok)
        s_passed += int(ok)
        s_details[sid] = {
            "ok": ok,
            "radar_err_px": round(rad_err, 2),
            "tds_ok": tds_ok,
            "tds_xy_err_px": round(xy_err, 2),
            "p99_err_mps": round(p99_err, 2),
        }

    p_passed = 0
    p_details = {}
    req_p_keys = {"nyquist_fold_k", "dealiased_vel_mps"}
    for pid, g in sorted(gt_probes.items()):
        rec = sub_p.get(pid)
        if not isinstance(rec, dict) or set(rec.keys()) != req_p_keys:
            return 0, {"status": "invalid_probe_record", "probe_id": pid, "reward": 0}
        k_val = rec.get("nyquist_fold_k")
        v_val = _to_finite_float(rec.get("dealiased_vel_mps"))
        if not (isinstance(k_val, int) and not isinstance(k_val, bool) and k_val in VALID_K) or v_val is None or abs(v_val) > 500.0:
            return 0, {"status": "invalid_probe_fields", "probe_id": pid, "reward": 0}
        k_ok = k_val == int(g["nyquist_fold_k"])
        v_err = abs(v_val - float(g["dealiased_vel_mps"]))
        v_ok = v_err <= VEL_TOL_MPS
        ok = bool(k_ok and v_ok)
        p_passed += int(ok)
        p_details[pid] = {"ok": ok, "k_ok": k_ok, "vel_err_mps": round(v_err, 2)}

    reward = 1 if (s_passed >= MIN_STORMS_PASS and p_passed >= MIN_PROBES_PASS) else 0
    return reward, {
        "status": "evaluated",
        "storms_passed": s_passed,
        "storms_total": len(gt_storms),
        "probes_passed": p_passed,
        "probes_total": len(gt_probes),
        "reward": reward,
        "storm_details": s_details,
        "probe_details": p_details,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", type=Path, required=True)
    parser.add_argument("--pred", type=Path, required=True)
    parser.add_argument("--reward", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    gt_doc = json.loads(args.gt.read_text(encoding="utf-8"))
    if not args.pred.is_file():
        reward, report = 0, {"status": "missing_answer", "reward": 0}
    else:
        try:
            raw = args.pred.read_text(encoding="utf-8", errors="strict")
            pred_doc = strict_json_loads(raw)
            reward, report = grade_predictions(pred_doc, gt_doc)
        except Exception as exc:
            reward, report = 0, {"status": "json_parse_or_schema_error", "error": ascii(str(exc))[:240], "reward": 0}

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_bytes(f"{reward}\n".encode("utf-8"))
    args.report.write_bytes((json.dumps(report, indent=2, ensure_ascii=True) + "\n").encode("utf-8"))
    print(json.dumps({"status": report.get("status"), "reward": reward}, ensure_ascii=True))


if __name__ == "__main__":
    main()
