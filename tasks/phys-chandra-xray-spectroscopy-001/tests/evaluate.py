#!/usr/bin/env python3
"""Strict, crash-free verifier for `phys-chandra-xray-spectroscopy-001`."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

VALID_FEATURES = {"O_VIII", "Fe_L_Ne", "Si_XIII", "continuum"}

TOL_CCO_XY_PX = 4.5
TOL_DIFFUSE_E50_KEV = 0.09
TOL_PROBE_HR = 0.12
TOL_PROBE_E50_KEV = 0.16

MIN_CUBES_PASSED = 10   # out of 12
MIN_PROBES_PASSED = 31  # out of 36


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


def grade_predictions(pred: object, gt: dict) -> tuple[int, dict]:
    if not isinstance(pred, dict) or set(pred.keys()) != {"cubes", "spectral_probes"}:
        return 0, {"status": "invalid_root_or_keys", "reward": 0}
    p_cubes = pred.get("cubes")
    p_probes = pred.get("spectral_probes")
    if not isinstance(p_cubes, dict) or not isinstance(p_probes, dict):
        return 0, {"status": "missing_sections", "reward": 0}
    if set(p_cubes.keys()) != set(gt["cubes"].keys()) or set(p_probes.keys()) != set(gt["spectral_probes"].keys()):
        return 0, {"status": "key_mismatch", "reward": 0}

    cubes_passed = 0
    cube_details = {}
    req_c_keys = {"has_interior_compact_continuum", "compact_continuum_xy", "diffuse_median_energy_kev", "has_diffuse_fe_k_line"}
    for cid, g in sorted(gt["cubes"].items()):
        pc = p_cubes.get(cid)
        if not isinstance(pc, dict) or set(pc.keys()) != req_c_keys:
            return 0, {"status": "invalid_cube_record", "cube_id": cid, "reward": 0}
        has_cco = pc.get("has_interior_compact_continuum")
        cco_xy_raw = pc.get("compact_continuum_xy")
        diff_e = _to_finite_float(pc.get("diffuse_median_energy_kev"))
        has_fek = pc.get("has_diffuse_fe_k_line")

        if not isinstance(has_cco, bool) or not isinstance(has_fek, bool) or diff_e is None or not (0.0 <= diff_e <= 20.0):
            return 0, {"status": "invalid_cube_fields", "cube_id": cid, "reward": 0}

        if has_cco:
            cxy = _valid_xy(cco_xy_raw)
            if cxy is None:
                return 0, {"status": "invalid_cco_xy", "cube_id": cid, "reward": 0}
        else:
            if cco_xy_raw is not None:
                return 0, {"status": "non_null_cco_xy_when_false", "cube_id": cid, "reward": 0}
            cxy = None

        cco_bool_ok = has_cco == bool(g["has_interior_compact_continuum"])
        if cco_bool_ok and has_cco and cxy is not None:
            cco_err = math.hypot(cxy[0] - float(g["compact_continuum_xy"][0]), cxy[1] - float(g["compact_continuum_xy"][1]))
            cco_xy_ok = cco_err <= TOL_CCO_XY_PX
        else:
            cco_err = 0.0 if (cco_bool_ok and not has_cco) else 999.0
            cco_xy_ok = cco_bool_ok and (not has_cco)

        e50_err = abs(diff_e - float(g["diffuse_median_energy_kev"]))
        e50_ok = e50_err <= TOL_DIFFUSE_E50_KEV
        fek_ok = has_fek == bool(g["has_diffuse_fe_k_line"])

        ok = bool(cco_bool_ok and cco_xy_ok and e50_ok and fek_ok)
        if ok:
            cubes_passed += 1
        cube_details[cid] = {
            "ok": ok,
            "cco_bool_ok": cco_bool_ok,
            "cco_xy_err_px": round(cco_err, 2),
            "diffuse_e50_err_kev": round(e50_err, 3),
            "fek_ok": fek_ok,
        }

    probes_passed = 0
    probe_details = {}
    req_p_keys = {"dominant_spectral_feature", "net_hardness_ratio", "net_median_energy_kev"}
    for pid, g in sorted(gt["spectral_probes"].items()):
        pp = p_probes.get(pid)
        if not isinstance(pp, dict) or set(pp.keys()) != req_p_keys:
            return 0, {"status": "invalid_probe_record", "probe_id": pid, "reward": 0}
        feat = pp.get("dominant_spectral_feature")
        hr = _to_finite_float(pp.get("net_hardness_ratio"))
        e50 = _to_finite_float(pp.get("net_median_energy_kev"))
        if not isinstance(feat, str) or feat not in VALID_FEATURES or hr is None or e50 is None:
            return 0, {"status": "invalid_probe_fields", "probe_id": pid, "reward": 0}
        if not (-1.0 <= hr <= 1.0) or not (0.0 <= e50 <= 20.0):
            return 0, {"status": "probe_value_out_of_bounds", "probe_id": pid, "reward": 0}

        feat_ok = feat == g["dominant_spectral_feature"]
        hr_err = abs(hr - float(g["net_hardness_ratio"]))
        e50_err = abs(e50 - float(g["net_median_energy_kev"]))
        ok = bool(feat_ok and hr_err <= TOL_PROBE_HR and e50_err <= TOL_PROBE_E50_KEV)
        if ok:
            probes_passed += 1
        probe_details[pid] = {
            "ok": ok,
            "feat_ok": feat_ok,
            "hr_err": round(hr_err, 3),
            "e50_err_kev": round(e50_err, 3),
        }

    reward = 1 if (cubes_passed >= MIN_CUBES_PASSED and probes_passed >= MIN_PROBES_PASSED) else 0
    return reward, {
        "status": "evaluated",
        "cubes_passed": cubes_passed,
        "cubes_total": len(gt["cubes"]),
        "probes_passed": probes_passed,
        "probes_total": len(gt["spectral_probes"]),
        "reward": reward,
        "cube_details": cube_details,
        "probe_details": probe_details,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", type=Path, default=Path("/tests/gt.json"))
    parser.add_argument("--pred", type=Path, default=Path("/workspace/answer.json"))
    parser.add_argument("--reward", type=Path, default=Path("/logs/verifier/reward.txt"))
    parser.add_argument("--report", type=Path, default=Path("/logs/verifier/report.json"))
    args, extra = parser.parse_known_args()
    if len(extra) >= 2:
        args.pred = Path(extra[0])
        args.gt = Path(extra[1])

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    if not args.pred.is_file():
        reward, rep = 0, {"status": "missing_answer", "reward": 0}
    else:
        try:
            raw = args.pred.read_text(encoding="utf-8", errors="strict")
            pred = strict_json_loads(raw)
            reward, rep = grade_predictions(pred, gt)
        except Exception as exc:
            reward, rep = 0, {"status": "json_parse_or_schema_error", "error": ascii(str(exc))[:240], "reward": 0}

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_bytes(f"{reward}\n".encode("utf-8"))
    args.report.write_bytes((json.dumps(rep, indent=2, ensure_ascii=True) + "\n").encode("utf-8"))
    print(f"cubes={rep.get('cubes_passed',0)}/12 probes={rep.get('probes_passed',0)}/36 -> reward={reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
