#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for art-oilpaint-polarization-001."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

EXP_KEYS = {"exp_1", "exp_2", "exp_3", "exp_4"}
VALID_ROTS = {0, 90, 180, 270}


class DuplicateKeyError(ValueError):
    pass


def load_json_reject_duplicates(text: str) -> object:
    def hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        out: dict[str, object] = {}
        seen_trimmed: set[str] = set()
        for k, v in pairs:
            if not isinstance(k, str):
                raise DuplicateKeyError("non-string JSON key")
            tk = k.strip()
            if k in out or tk in seen_trimmed:
                raise DuplicateKeyError(f"duplicate or whitespace-colliding JSON key: {k!r}")
            out[k] = v
            seen_trimmed.add(tk)
        return out

    return json.loads(text, object_pairs_hook=hook)


def write_verdict(reward_path: Path, report_path: Path, reward: int, payload: dict) -> None:
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report_path.write_text(json.dumps({"reward": int(reward), **payload}, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    dolp_tol = float(gt["dolp_abs_tolerance"])
    ratio_rel_tol = float(gt["ratio_rel_tolerance"])
    gt_tiles: dict[str, dict] = gt["tiles"]
    expected_tiles = set(gt_tiles.keys())

    reward_p = Path(args.reward)
    report_p = Path(args.report)
    pred_p = Path(args.pred)

    if not pred_p.is_file():
        write_verdict(reward_p, report_p, 0, {"error": "missing /workspace/answer.json"})
        return

    try:
        pred = load_json_reject_duplicates(pred_p.read_text(encoding="utf-8"))
    except Exception as exc:
        write_verdict(reward_p, report_p, 0, {"error": f"invalid JSON: {exc}"})
        return

    if not isinstance(pred, dict):
        write_verdict(reward_p, report_p, 0, {"error": "top-level JSON value must be an object"})
        return

    p_tiles = pred.get("tiles")
    if not isinstance(p_tiles, dict) or set(p_tiles.keys()) != expected_tiles:
        write_verdict(
            reward_p,
            report_p,
            0,
            {"error": f"'tiles' must contain exact keys {sorted(expected_tiles)}"},
        )
        return

    req_fields = {
        "exposure_angles_deg",
        "mean_dolp",
        "swir_patch",
        "swir_rotation_ccw_deg",
        "swir_to_diffuse_vnir_ratio",
    }

    angles_ok = 0
    dolp_ok = 0
    swir_ok = 0
    ratio_ok = 0
    tiles_ok = 0
    seen_swir: list[str] = []
    details: dict[str, dict] = {}

    for tid in sorted(expected_tiles):
        g = gt_tiles[tid]
        p = p_tiles[tid]
        if not isinstance(p, dict) or set(p.keys()) != req_fields:
            details[tid] = {"ok": False, "error": f"tile entry must have exact keys {sorted(req_fields)}"}
            continue

        # 1. Exposure angles
        pa = p["exposure_angles_deg"]
        ga = g["exposure_angles_deg"]
        a_ok = False
        if isinstance(pa, dict) and set(pa.keys()) == EXP_KEYS:
            if all(
                (not isinstance(pa[ek], bool))
                and isinstance(pa[ek], (int, float))
                and math.isfinite(float(pa[ek]))
                and abs(float(pa[ek]) - float(ga[ek])) <= 0.02
                for ek in EXP_KEYS
            ):
                a_ok = True

        # 2. Mean DoLP
        pd = p["mean_dolp"]
        d_ok = False
        d_err = None
        if (not isinstance(pd, bool)) and isinstance(pd, (int, float)) and math.isfinite(float(pd)):
            d_err = abs(float(pd) - float(g["mean_dolp"]))
            d_ok = d_err <= dolp_tol

        # 3. SWIR patch & rotation
        ps = p["swir_patch"]
        pr = p["swir_rotation_ccw_deg"]
        if isinstance(ps, str):
            seen_swir.append(ps)
        s_ok = (
            isinstance(ps, str)
            and ps == g["swir_patch"]
            and (not isinstance(pr, bool))
            and isinstance(pr, int)
            and pr in VALID_ROTS
            and pr == g["swir_rotation_ccw_deg"]
        )

        # 4. SWIR-to-diffuse-VNIR ratio
        prat = p["swir_to_diffuse_vnir_ratio"]
        r_ok = False
        r_rel_err = None
        if (not isinstance(prat, bool)) and isinstance(prat, (int, float)) and math.isfinite(float(prat)) and float(prat) > 0.0:
            r_rel_err = abs(float(prat) - float(g["swir_to_diffuse_vnir_ratio"])) / float(g["swir_to_diffuse_vnir_ratio"])
            r_ok = r_rel_err <= ratio_rel_tol

        if a_ok:
            angles_ok += 1
        if d_ok:
            dolp_ok += 1
        if s_ok:
            swir_ok += 1
        if r_ok:
            ratio_ok += 1
        t_ok = a_ok and d_ok and s_ok and r_ok
        if t_ok:
            tiles_ok += 1

        details[tid] = {
            "angles_ok": a_ok,
            "dolp_ok": d_ok,
            "dolp_abs_error": round(d_err, 5) if d_err is not None else None,
            "swir_match_ok": s_ok,
            "ratio_ok": r_ok,
            "ratio_rel_error": round(r_rel_err, 5) if r_rel_err is not None else None,
            "ok": t_ok,
        }

    bijection_ok = len(seen_swir) == len(expected_tiles) and len(set(seen_swir)) == len(expected_tiles)
    reward = 1 if (tiles_ok == len(expected_tiles) and bijection_ok) else 0
    write_verdict(
        reward_p,
        report_p,
        reward,
        {
            "tiles_passed": tiles_ok,
            "tiles_total": len(expected_tiles),
            "angles_correct": angles_ok,
            "dolp_correct": dolp_ok,
            "swir_match_correct": swir_ok,
            "ratio_correct": ratio_ok,
            "swir_bijection_ok": bijection_ok,
            "details": details,
        },
    )


if __name__ == "__main__":
    main()
