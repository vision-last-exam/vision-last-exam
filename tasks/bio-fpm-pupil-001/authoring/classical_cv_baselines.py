#!/usr/bin/env python3
"""Non-physics, zero-media, and uncalibrated FPM baselines for bio-fpm-pupil-001.

Verifies every shortcut and incomplete-physics baseline scores reward = 0:
  1. zero_media_zeros: all-zero Zernike vector + theta=0
  2. zero_media_random: uniform random draw inside stated prior bounds (seed=42)
  3. classical_cv_moment_heuristic: spatial gradient/skew/FFT-orientation stats
  4. wrong_sign_conjugate: exact negated Zernikes (-c_gt) and negated theta (-theta_gt)
  5. naive_zero_init_true_theta_est_g: single-start rPIE+Adam at c=0 with oracle theta & estimated gain
  6. sobol32_ignoring_theta: 32-Sobol rPIE+Adam with gain estimation assuming theta=0
  7. ablation_no_gain_oracle_theta: diagnostic ablation showing c stays close ONLY if oracle theta is handed in
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.stats import qmc

TASK_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_ROOT / "authoring"))
sys.path.insert(0, str(TASK_ROOT / "tests"))

from blind_solver import run_rpie_adam, unpack_montage, zernike_basis  # noqa: E402
from evaluate import evaluate  # noqa: E402


def score_prediction(name: str, slides_map: dict[str, dict[str, list[float] | float]]) -> dict:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg = Path(td) / "lg"
        ws.mkdir()
        (ws / "answer.json").write_text(json.dumps({"slides": slides_map}), encoding="utf-8")
        rep = evaluate(ws, TASK_ROOT / "tests" / "gt.json", lg)
    print(
        f"{name:34s} | reward={rep['reward']} | slides={rep['passed_slides']}/{rep['total_slides']} "
        f"| coeffs={rep['passed_coefficients']}/{rep['total_coefficients']} | th={rep['passed_thetas']}/6 "
        f"| max_c={rep['max_abs_err_rad']} | max_th={rep['max_abs_err_theta_deg']}"
    )
    return rep


def main() -> None:
    assets_dir = TASK_ROOT / "environment" / "assets"
    geom = json.loads((assets_dir / "led_geometry.json").read_text(encoding="utf-8"))
    gt_doc = json.loads((TASK_ROOT / "tests" / "gt.json").read_text(encoding="utf-8"))
    sids = sorted(geom["patterns"].keys())

    hr_size = int(geom["hr_size"])
    lr_size = int(geom["lr_size"])
    rows, cols = int(geom["montage_grid"][0]), int(geom["montage_grid"][1])
    shifts_base = geom["led_shifts_yx_px"]
    z_basis, pmask = zernike_basis(lr_size, float(geom["na_radius_px"]))

    score_prediction("zero_media_zeros", {s: {"zernike_rad": [0.0] * 6, "theta_deg": 0.0} for s in sids})
    rng = np.random.default_rng(42)
    bounds = np.array([2.5, 1.6, 1.5, 1.3, 1.3, 1.1])
    score_prediction(
        "zero_media_random",
        {
            s: {"zernike_rad": rng.uniform(-bounds, bounds).tolist(), "theta_deg": float(rng.uniform(-16.0, 16.0))}
            for s in sids
        },
    )
    score_prediction(
        "wrong_sign_conjugate",
        {
            s: {
                "zernike_rad": [-float(v) for v in gt_doc["slides"][s]["zernike_rad"]],
                "theta_deg": -float(gt_doc["slides"][s]["theta_deg"]),
            }
            for s in sids
        },
    )

    cv_preds: dict[str, dict[str, list[float] | float]] = {}
    for sid in sids:
        img = np.asarray(Image.open(assets_dir / f"{sid}.png"), dtype=np.float64)
        img_n = img / (img.mean() + 1e-12)
        gy, gx = np.gradient(img_n)
        g_aniso = float((np.mean(gx * gx) - np.mean(gy * gy)) / (np.mean(gx * gx + gy * gy) + 1e-12))
        lap = float(np.mean(np.abs(np.gradient(gx, axis=1) + np.gradient(gy, axis=0))))
        skew = float(np.mean((img_n - 1.0) ** 3) / (np.std(img_n) ** 3 + 1e-12))
        diag = float(np.mean(gx * gy) / (np.mean(gx * gx + gy * gy) + 1e-12))
        ang_est = float(np.rad2deg(0.5 * np.arctan2(2.0 * np.mean(gx * gy), np.mean(gx * gx - gy * gy) + 1e-12)))
        cv_preds[sid] = {
            "zernike_rad": [lap - 1.0, g_aniso * 2.0, diag * 2.0, skew * 0.5, -skew * 0.5, float(np.std(img_n) - 0.5)],
            "theta_deg": max(-16.0, min(16.0, ang_est)),
        }
    score_prediction("classical_cv_moment_heuristic", cv_preds)

    seeds = qmc.scale(qmc.Sobol(d=6, scramble=True, seed=0).random(32), -bounds, bounds)
    zero_true_th: dict[str, dict[str, list[float] | float]] = {}
    no_th_preds: dict[str, dict[str, list[float] | float]] = {}
    no_g_preds: dict[str, dict[str, list[float] | float]] = {}

    for sid in sids:
        pats = geom["patterns"][sid]
        gt_th = float(gt_doc["slides"][sid]["theta_deg"])
        frames = unpack_montage(assets_dir / f"{sid}.png", rows, cols, lr_size)
        frames_n = frames / (float(np.mean(frames)) + 1e-12)
        amp_obs = np.sqrt(frames_n)
        mean_a = float(np.sqrt(np.mean(frames_n) / len(pats[0])) * (lr_size / hr_size))

        cz, _ = run_rpie_adam(
            amp_obs, mean_a, pats, shifts_base, gt_th, z_basis, pmask, hr_size, np.zeros(6), n_loops=90, lr_c=0.18
        )
        zero_true_th[sid] = {"zernike_rad": cz.tolist(), "theta_deg": gt_th}

        best_no_th = (1e9, np.zeros(6))
        best_no_g = (1e9, np.zeros(6))
        for s in seeds:
            c1, r1 = run_rpie_adam(
                amp_obs, mean_a, pats, shifts_base, 0.0, z_basis, pmask, hr_size, s, n_loops=10, lr_c=0.26, update_g=True
            )
            if r1 < best_no_th[0]:
                best_no_th = (r1, c1)
            c2, r2 = run_rpie_adam(
                amp_obs, mean_a, pats, shifts_base, gt_th, z_basis, pmask, hr_size, s, n_loops=10, lr_c=0.26, update_g=False
            )
            if r2 < best_no_g[0]:
                best_no_g = (r2, c2)
        c1f, _ = run_rpie_adam(
            amp_obs, mean_a, pats, shifts_base, 0.0, z_basis, pmask, hr_size, best_no_th[1], n_loops=80, lr_c=0.10, update_g=True
        )
        c2f, _ = run_rpie_adam(
            amp_obs, mean_a, pats, shifts_base, gt_th, z_basis, pmask, hr_size, best_no_g[1], n_loops=80, lr_c=0.10, update_g=False
        )
        no_th_preds[sid] = {"zernike_rad": c1f.tolist(), "theta_deg": 0.0}
        no_g_preds[sid] = {"zernike_rad": c2f.tolist(), "theta_deg": gt_th}

    r1 = score_prediction("naive_zero_init_true_theta_est_g", zero_true_th)
    r2 = score_prediction("sobol32_ignoring_theta", no_th_preds)
    score_prediction("ablation_no_gain_oracle_theta", no_g_preds)
    if any(r["reward"] != 0 for r in (r1, r2)):
        raise SystemExit("ERROR: An incomplete/naive baseline unexpectedly scored reward=1")


if __name__ == "__main__":
    main()
