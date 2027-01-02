#!/usr/bin/env python3
"""0-image sidecar audit & classical CV / naive unsubtracted spectroscopy baselines
for `phys-chandra-xray-spectroscopy-001`."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR / "tests"))
sys.path.insert(0, str(TASK_DIR / "solution"))
from evaluate import grade_predictions  # noqa: E402
from solve import EC, LINE_COMPLEXES, decode_xray_cube_mp4  # noqa: E402


def run_baseline(mode: str, qdoc: dict, raw_lums: dict, lin_cubes: dict) -> dict:
    cubes_out, probes_out = {}, {}
    yy, xx = np.mgrid[:384, :384]

    for cid, cinfo in sorted(qdoc["cubes"].items()):
        if mode == "zero_image_sidecar_only":
            cubes_out[cid] = {
                "has_interior_compact_continuum": False,
                "compact_continuum_xy": None,
                "diffuse_median_energy_kev": 1.25,
                "has_diffuse_fe_k_line": False,
            }
            continue

        cb = raw_lums[cid] if mode == "forgot_anscombe_squaring" else lin_cubes[cid]
        tot = cb.sum(0)
        if mode == "broadband_peak_spatial_only":
            sm = gaussian_filter(tot, 1.8)
            py, px = np.unravel_index(int(np.argmax(sm)), sm.shape)
            rr = np.hypot(xx - px, yy - py)
            conc = float(tot[rr <= 5.0].sum() / (tot[rr <= 10.0].sum() + 1e-6))
            has_c = conc > 0.38
            cxy = [float(px), float(py)] if has_c else None
            sp = cb.sum(axis=(1, 2))
            cs = np.cumsum(sp)
            me = float(np.interp(0.5 * cs[-1], cs, EC))
            fek = float(sp[(EC >= 6.02) & (EC <= 6.78)].mean()) > float(sp[(EC >= 5.0) & (EC <= 5.8)].mean())
            cubes_out[cid] = {
                "has_interior_compact_continuum": has_c,
                "compact_continuum_xy": cxy,
                "diffuse_median_energy_kev": round(me, 3),
                "has_diffuse_fe_k_line": bool(fek),
            }
        else:
            # Global full-FOV unsubtracted spectrum + hard-band >4 keV peak detector
            hard = cb[35:].sum(0)
            py, px = np.unravel_index(int(np.argmax(gaussian_filter(hard, 1.8))), hard.shape)
            has_c = float(gaussian_filter(hard, 1.8).max()) > 15.0
            cxy = [float(px), float(py)] if has_c else None
            sp = cb.sum(axis=(1, 2))
            cs = np.cumsum(sp)
            me = float(np.interp(0.5 * cs[-1], cs, EC))
            fek = float(sp[(EC >= 6.35) & (EC <= 6.75)].sum()) > 1.15 * float(sp[(EC >= 5.50) & (EC <= 5.90)].sum())
            cubes_out[cid] = {
                "has_interior_compact_continuum": has_c,
                "compact_continuum_xy": cxy,
                "diffuse_median_energy_kev": round(me, 3),
                "has_diffuse_fe_k_line": bool(fek),
            }

    for pid, pinfo in sorted(qdoc["spectral_probes"].items()):
        if mode == "zero_image_sidecar_only":
            probes_out[pid] = {
                "dominant_spectral_feature": "Fe_L_Ne",
                "net_hardness_ratio": -0.5,
                "net_median_energy_kev": 1.1,
            }
            continue
        cid = pinfo["cube_id"]
        px, py = int(pinfo["pixel_x"]), int(pinfo["pixel_y"])
        cb = raw_lums[cid] if mode == "forgot_anscombe_squaring" else lin_cubes[cid]
        rr = np.hypot(xx - px, yy - py)
        # Fixed r=5 aperture WITHOUT local neighbor-masked background subtraction
        sp = cb[:, rr <= 5.0].sum(1)
        s_v, h_v = float(sp[:15].sum()), float(sp[15:].sum())
        hr = (h_v - s_v) / (h_v + s_v + 1e-9)
        cs = np.cumsum(sp)
        me = float(np.interp(0.5 * cs[-1], cs, EC)) if cs[-1] > 0 else 1.5
        best_ion = max(LINE_COMPLEXES, key=lambda it: float(sp[(EC >= it[1]) & (EC <= it[2])].mean()))[0]
        probes_out[pid] = {
            "dominant_spectral_feature": best_ion,
            "net_hardness_ratio": round(hr, 3),
            "net_median_energy_kev": round(me, 3),
        }

    return {"cubes": cubes_out, "spectral_probes": probes_out}


def main() -> None:
    qdoc = json.loads((TASK_DIR / "environment/assets/xray_queries.json").read_text(encoding="utf-8"))
    gt = json.loads((TASK_DIR / "tests/gt.json").read_text(encoding="utf-8"))
    vdir = TASK_DIR / "environment/assets/videos"

    lin_cubes = {
        cid: decode_xray_cube_mp4(vdir / f"{cid}.mp4", float(c["c_max_counts"]))
        for cid, c in qdoc["cubes"].items()
    }
    raw_lums = {cid: np.sqrt(cb) for cid, cb in lin_cubes.items()}

    cco_offsets = [
        math.hypot(v["compact_continuum_xy"][0] - 192.0, v["compact_continuum_xy"][1] - 192.0)
        for v in gt["cubes"].values()
        if v["compact_continuum_xy"] is not None
    ]
    report = {
        "solvability_and_hygiene_audit": {
            "n_cubes": 12,
            "n_probes": 36,
            "overlaid_text_or_metadata_streams": 0,
            "min_cco_offset_from_frame_center_px": round(min(cco_offsets), 2),
            "probe_feature_distribution": dict(
                sorted(
                    {
                        k: sum(1 for v in gt["spectral_probes"].values() if v["dominant_spectral_feature"] == k)
                        for k in set(v["dominant_spectral_feature"] for v in gt["spectral_probes"].values())
                    }.items()
                )
            ),
        },
        "shortcut_and_naive_cv_baselines": {},
    }

    for mode in (
        "zero_image_sidecar_only",
        "forgot_anscombe_squaring",
        "broadband_peak_spatial_only",
        "hard_band_unsubtracted_aperture",
    ):
        pred = run_baseline(mode, qdoc, raw_lums, lin_cubes)
        rw, info = grade_predictions(pred, gt)
        report["shortcut_and_naive_cv_baselines"][mode] = {
            "reward": rw,
            "cubes_passed": info["cubes_passed"],
            "probes_passed": info["probes_passed"],
        }
        print(f"{mode:34s} -> reward={rw} cubes={info['cubes_passed']}/12 probes={info['probes_passed']}/36")
        assert rw == 0, f"Baseline {mode} unexpectedly passed!"

    out_p = TASK_DIR / "authoring/anti_cv_results.json"
    out_p.write_bytes((json.dumps(report, indent=2) + "\n").encode("utf-8"))
    print("Saved ->", out_p, f"({out_p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
