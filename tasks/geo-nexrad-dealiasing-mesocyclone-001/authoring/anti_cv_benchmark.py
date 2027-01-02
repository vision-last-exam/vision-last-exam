#!/usr/bin/env python3
"""Anti-shortcut, 0-image sidecar audit & classical CV / generic phase-unwrapping benchmark
for `geo-nexrad-dealiasing-mesocyclone-001`.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys
from pathlib import Path

def load_mp4_portable(mp4_path: Path, nyq: float):
    if shutil.which("ffmpeg") is not None:
        return decode_triptych_mp4(mp4_path, nyq)
    import subprocess, imageio_ffmpeg
    from solve import rgb_frame_to_fields
    raw = subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 384, 1152, 3)
    return [rgb_frame_to_fields(arr[t], nyq) for t in range(arr.shape[0])]

import numpy as np

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR / "tests"))
sys.path.insert(0, str(TASK_DIR / "solution"))
from evaluate import grade_predictions  # noqa: E402
from solve import compute_p99_precip_speed, decode_triptych_mp4, detect_tds_vortex, locate_radar_origin_pure_pixels  # noqa: E402


def poisson_unwrap_2d(vel_f: np.ndarray, nyq: float) -> tuple[np.ndarray, np.ndarray]:
    phi = np.where(np.isnan(vel_f) | (vel_f < -900.0), 0.0, vel_f * (math.pi / nyq))
    dx = np.zeros_like(phi)
    dy = np.zeros_like(phi)
    dx[:, :-1] = (phi[:, 1:] - phi[:, :-1] + math.pi) % (2 * math.pi) - math.pi
    dy[:-1, :] = (phi[1:, :] - phi[:-1, :] + math.pi) % (2 * math.pi) - math.pi
    rho = np.zeros_like(phi)
    rho[:, 0] = dx[:, 0]
    rho[:, 1:-1] = dx[:, 1:-1] - dx[:, :-2]
    rho[:, -1] = -dx[:, -2]
    rho[0, :] += dy[0, :]
    rho[1:-1, :] += dy[1:-1, :] - dy[:-2, :]
    rho[-1, :] += -dy[-2, :]

    H, W = phi.shape
    yy, xx = np.mgrid[:H, :W]
    denom = 2.0 * (np.cos(2.0 * math.pi * xx / W) + np.cos(2.0 * math.pi * yy / H) - 2.0)
    denom[0, 0] = 1.0
    F_psi = np.fft.fft2(rho) / denom
    F_psi[0, 0] = 0.0
    psi = np.real(np.fft.ifft2(F_psi))
    k_est = np.clip(np.rint((psi - phi) / (2 * math.pi)).astype(np.int32), -2, 2)
    v_unw = vel_f + k_est * (2.0 * nyq)
    return v_unw, k_est


def run_zero_image_sidecar_only(qdoc: dict) -> dict:
    """0-pixel shortcut test: uses ONLY `radar_queries.json` (Nyquist velocity + probe coords)
    without opening any MP4 video."""
    storms_out = {}
    for sid, sinfo in sorted(qdoc["storms"].items()):
        nyq = float(sinfo["nyquist_velocity_mps"])
        storms_out[sid] = {
            "radar_origin_xy": [192.0, 192.0],
            "has_tornadic_debris_signature": False,
            "tds_vortex_last_xy": None,
            "p99_precip_speed_mps": round(1.25 * nyq, 2),
        }
    probes_out = {
        pid: {"nyquist_fold_k": 0, "dealiased_vel_mps": 0.0}
        for pid in sorted(qdoc["velocity_probes"])
    }
    return {"storms": storms_out, "velocity_probes": probes_out}


def run_baseline(mode: str, qdoc: dict, loaded: dict) -> dict:
    if mode == "zero_image_sidecar_only":
        return run_zero_image_sidecar_only(qdoc)
    storms_out, probes_out, cache_v = {}, {}, {}
    for sid, sinfo in sorted(qdoc["storms"].items()):
        nyq = float(sinfo["nyquist_velocity_mps"])
        frames = loaded[sid]
        ref_l, vel_l, rho_l = frames[-1]

        if mode == "raw_center_origin_no_dealias":
            rxy = (192.0, 192.0)
            v_u = np.where(vel_l < -900, np.nan, vel_l)
            k_m = np.zeros_like(vel_l, dtype=np.int32)
            has_tds, txy = detect_tds_vortex(ref_l, v_u, rho_l, rxy)
        elif mode == "poisson_2d_unwrap":
            rxy = locate_radar_origin_pure_pixels(frames)
            v_u, k_m = poisson_unwrap_2d(vel_l, nyq)
            has_tds, txy = detect_tds_vortex(ref_l, v_u, rho_l, rxy)
        elif mode == "naive_min_rho_clutter":
            rxy = locate_radar_origin_pure_pixels(frames)
            v_u = np.where(vel_l < -900, np.nan, vel_l)
            k_m = np.zeros_like(vel_l, dtype=np.int32)
            mk = (~np.isnan(ref_l)) & (ref_l >= 35.0) & (~np.isnan(rho_l)) & (rho_l <= 0.78)
            if int(mk.sum()) >= 10:
                ys, xs = np.nonzero(mk)
                has_tds, txy = True, [float(np.median(xs)), float(np.median(ys))]
            else:
                has_tds, txy = False, None

        p99 = compute_p99_precip_speed(ref_l, v_u, rho_l, rxy)
        storms_out[sid] = {
            "radar_origin_xy": [round(rxy[0], 2), round(rxy[1], 2)],
            "has_tornadic_debris_signature": has_tds,
            "tds_vortex_last_xy": txy,
            "p99_precip_speed_mps": p99,
        }
        cache_v[sid] = (v_u, k_m)

    for pid, pinfo in sorted(qdoc["velocity_probes"].items()):
        v_u, k_m = cache_v[pinfo["storm_id"]]
        px, py = int(pinfo["pixel_x"]), int(pinfo["pixel_y"])
        v_val = float(v_u[py, px]) if np.isfinite(v_u[py, px]) else 0.0
        probes_out[pid] = {"nyquist_fold_k": int(k_m[py, px]), "dealiased_vel_mps": round(v_val, 2)}
    return {"storms": storms_out, "velocity_probes": probes_out}


def main() -> None:
    qdoc = json.loads((TASK_DIR / "environment/assets/radar_queries.json").read_text(encoding="utf-8"))
    gt = json.loads((TASK_DIR / "tests/gt.json").read_text(encoding="utf-8"))
    vdir = TASK_DIR / "environment/assets"
    if (vdir / "videos").exists():
        vdir = vdir / "videos"
    loaded = {
        sid: load_mp4_portable(vdir / f"{sid}.mp4", float(s["nyquist_velocity_mps"]))
        for sid, s in qdoc["storms"].items()
    }

    origins = [v["radar_origin_xy"] for v in gt["storms"].values()]
    min_dist_from_center = min(math.hypot(ox - 192.0, oy - 192.0) for ox, oy in origins)
    folded_probes = sum(1 for v in gt["velocity_probes"].values() if int(v["nyquist_fold_k"]) != 0)

    report: dict = {
        "solvability_and_media_hygiene_audit": {
            "grid_spacing_km_per_px": 0.35,
            "overlaid_text_station_ids_or_timestamps": 0,
            "radar_origin_min_offset_from_center_px": round(min_dist_from_center, 2),
            "constant_center_192_origin_hits": "0/12 (every radar origin is >= 25 px from [192,192])",
            "folded_velocity_probes_fraction": f"{folded_probes}/36",
        },
        "shortcut_and_classical_cv_baselines": {},
    }
    for mode in (
        "zero_image_sidecar_only",
        "raw_center_origin_no_dealias",
        "poisson_2d_unwrap",
        "naive_min_rho_clutter",
    ):
        pred = run_baseline(mode, qdoc, loaded)
        rw, info = grade_predictions(pred, gt)
        report["shortcut_and_classical_cv_baselines"][mode] = {
            "reward": rw,
            "storms_passed": info["storms_passed"],
            "probes_passed": info["probes_passed"],
        }
        print(f"{mode:30s} -> reward={rw} storms={info['storms_passed']}/12 probes={info['probes_passed']}/36")
        assert rw == 0, f"Baseline {mode} unexpectedly passed!"

    out_p = TASK_DIR / "authoring/anti_cv_results.json"
    out_p.write_bytes((json.dumps(report, indent=2) + "\n").encode("utf-8"))
    print("Saved ->", out_p, f"({out_p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
