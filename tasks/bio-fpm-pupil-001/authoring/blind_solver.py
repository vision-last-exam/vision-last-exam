#!/usr/bin/env python3
"""Independent blind joint-calibration solver for bio-fpm-pupil-001.

Reads ONLY /workspace-equivalent inputs under --assets-dir:
  - slide_01.png .. slide_06.png
  - led_geometry.json

Uses NO ground truth and NO specimen fields. Jointly recovers:
  1. LED-array rotation angle theta_deg in [-16, +16] deg
  2. Per-frame LED exposure gains g_m
  3. Six signed OSA/ANSI orthonormal Zernike pupil aberration coefficients
via coarse (theta x Sobol-Zernike) search followed by bounded Brent refinement
on theta coupled with alternating rPIE object updates, optimal per-frame gain
estimation, and Zernike-projected Adam wavefront optimization.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import minimize_scalar
from scipy.stats import qmc


def zernike_basis(lr_size: int, na_pix: float) -> tuple[np.ndarray, np.ndarray]:
    yy, xx = np.mgrid[:lr_size, :lr_size]
    center = (lr_size - 1) / 2.0
    x = (xx - center) / na_pix
    y = (yy - center) / na_pix
    r2 = x * x + y * y
    r = np.sqrt(r2)
    mask = r2 <= 1.0
    th = np.arctan2(y, x)
    z = np.zeros((6, lr_size, lr_size), dtype=np.float64)
    z[0] = np.sqrt(3.0) * (2.0 * r2 - 1.0)
    z[1] = np.sqrt(6.0) * r2 * np.cos(2.0 * th)
    z[2] = np.sqrt(6.0) * r2 * np.sin(2.0 * th)
    z[3] = np.sqrt(8.0) * (3.0 * r2 * r - 2.0 * r) * np.cos(th)
    z[4] = np.sqrt(8.0) * (3.0 * r2 * r - 2.0 * r) * np.sin(th)
    z[5] = np.sqrt(5.0) * (6.0 * r2 * r2 - 6.0 * r2 + 1.0)
    z *= mask[None, :, :]
    return z, mask.astype(np.float64)


def unpack_montage(png_path: Path, rows: int, cols: int, lr_size: int) -> np.ndarray:
    img = np.asarray(Image.open(png_path), dtype=np.float64)
    expected = (rows * lr_size, cols * lr_size)
    if img.shape != expected:
        raise ValueError(f"{png_path}: expected {expected}, got {img.shape}")
    frames = np.zeros((rows * cols, lr_size, lr_size), dtype=np.float64)
    for mi in range(rows * cols):
        rr = mi // cols
        cc = mi % cols
        frames[mi] = img[rr * lr_size : (rr + 1) * lr_size, cc * lr_size : (cc + 1) * lr_size]
    return np.maximum(frames, 0.0)


def make_shift_items(
    shifts_base: list[list[int]],
    theta_deg: float,
    hr_size: int,
    lr_size: int,
) -> list[tuple[tuple[int, int, int, int], np.ndarray | None, np.ndarray | None]]:
    th = np.deg2rad(theta_deg)
    ct, st = float(np.cos(th)), float(np.sin(th))
    cy = hr_size // 2
    cx = hr_size // 2
    half = lr_size // 2
    yy_l, xx_l = np.mgrid[:lr_size, :lr_size]
    items = []
    for dy0, dx0 in shifts_base:
        dy = ct * dy0 - st * dx0
        dx = st * dy0 + ct * dx0
        iy = int(np.floor(dy + 0.5))
        ix = int(np.floor(dx + 0.5))
        fy = dy - iy
        fx = dx - ix
        sl = (cy + iy - half, cy + iy + half, cx + ix - half, cx + ix + half)
        if abs(fy) < 1e-12 and abs(fx) < 1e-12:
            items.append((sl, None, None))
        else:
            ramp = np.exp(-2j * np.pi * (fy * (yy_l - half) + fx * (xx_l - half)) / lr_size)
            items.append((sl, ramp, np.conj(ramp)))
    return items


def _get_patch(o_ft: np.ndarray, item: tuple[tuple[int, int, int, int], np.ndarray | None, np.ndarray | None]) -> np.ndarray:
    (y0, y1, x0, x1), ramp, _ = item
    p = o_ft[y0:y1, x0:x1]
    if ramp is None:
        return p
    return np.fft.fftshift(np.fft.fft2(np.fft.ifft2(np.fft.ifftshift(p), norm="ortho") * ramp, norm="ortho"))


def _add_patch(
    o_ft: np.ndarray,
    item: tuple[tuple[int, int, int, int], np.ndarray | None, np.ndarray | None],
    dp: np.ndarray,
) -> None:
    (y0, y1, x0, x1), ramp, cramp = item
    if ramp is None or cramp is None:
        o_ft[y0:y1, x0:x1] += dp
    else:
        o_ft[y0:y1, x0:x1] += np.fft.fftshift(
            np.fft.fft2(np.fft.ifft2(np.fft.ifftshift(dp), norm="ortho") * cramp, norm="ortho")
        )


def compute_rrmse(
    o_ft: np.ndarray,
    pupil: np.ndarray,
    patterns: list[list[int]],
    sh_items: list[tuple[tuple[int, int, int, int], np.ndarray | None, np.ndarray | None]],
    sq_g: np.ndarray,
    amp_obs: np.ndarray,
) -> float:
    lr_size = pupil.shape[0]
    subaps = [_get_patch(o_ft, it) for it in sh_items]
    pred = np.zeros_like(amp_obs)
    for mi, leds in enumerate(patterns):
        acc = np.zeros((lr_size, lr_size), dtype=np.float64)
        for j in leds:
            u = np.fft.ifft2(np.fft.ifftshift(subaps[j] * pupil), norm="ortho")
            acc += u.real * u.real + u.imag * u.imag
        pred[mi] = sq_g[mi] * np.sqrt(acc)
    return float(np.linalg.norm(pred - amp_obs) / (np.linalg.norm(amp_obs) + 1e-12))


def run_rpie_adam(
    amp_obs: np.ndarray,
    mean_a: float,
    patterns: list[list[int]],
    shifts_base: list[list[int]],
    theta_deg: float,
    z_basis: np.ndarray,
    pmask: np.ndarray,
    hr_size: int,
    c_init: np.ndarray,
    n_loops: int = 12,
    lr_c: float = 0.28,
    update_c: bool = True,
    update_g: bool = True,
    alpha: float = 0.5,
) -> tuple[np.ndarray, float]:
    lr_size = pmask.shape[0]
    sh_items = make_shift_items(shifts_base, theta_deg, hr_size, lr_size)
    c = c_init.astype(np.float64).copy()
    mc = np.zeros(6, dtype=np.float64)
    vc = np.zeros(6, dtype=np.float64)
    step = 0
    sq_g = np.ones(len(patterns), dtype=np.float64)
    o_ft = np.fft.fftshift(np.fft.fft2(np.full((hr_size, hr_size), mean_a, dtype=np.complex128), norm="ortho"))
    for lp in range(n_loops):
        pupil = pmask * np.exp(1j * np.tensordot(c, z_basis, axes=(0, 0)))
        pupil_conj = np.conj(pupil)
        p2 = np.abs(pupil) ** 2
        denom_o = (1.0 - alpha) * p2 + alpha * float(np.max(p2)) + 1e-12
        g_p = np.zeros_like(pupil)
        for mi, leds in enumerate(patterns):
            us = []
            ojs = []
            acc = np.zeros((lr_size, lr_size), dtype=np.float64)
            for j in leds:
                oj = _get_patch(o_ft, sh_items[j])
                u = np.fft.ifft2(np.fft.ifftshift(oj * pupil), norm="ortho")
                ojs.append(oj)
                us.append((j, u))
                acc += u.real * u.real + u.imag * u.imag
            sq_acc = np.sqrt(acc + 1e-12)
            if update_g and lp >= 1:
                sq_g[mi] = float(np.clip(np.sum(amp_obs[mi] * sq_acc) / (np.sum(acc) + 1e-12), 0.5, 2.0))
            ap = sq_g[mi] * sq_acc
            w = amp_obs[mi] / (ap + 1e-12) - 1.0
            for (j, u), oj in zip(us, ojs, strict=True):
                dft = np.fft.fftshift(np.fft.fft2(w * u, norm="ortho"))
                _add_patch(o_ft, sh_items[j], pupil_conj * dft / denom_o)
                if update_c:
                    g_p -= np.conj(oj) * dft
        if update_c and lp >= 3:
            step += 1
            gc = np.tensordot(z_basis, np.imag(g_p * pupil_conj), axes=([1, 2], [0, 1]))
            mc = 0.9 * mc + 0.1 * gc
            vc = 0.999 * vc + 0.001 * (gc * gc)
            dec = max(1.0 - (step / max(n_loops - 3, 1)) * 0.85, 0.04)
            c -= (lr_c * dec) * (mc / (1.0 - 0.9**step)) / (np.sqrt(vc / (1.0 - 0.999**step)) + 1e-8)
    pupil = pmask * np.exp(1j * np.tensordot(c, z_basis, axes=(0, 0)))
    rrmse = compute_rrmse(o_ft, pupil, patterns, sh_items, sq_g, amp_obs)
    return c, rrmse


def solve_slide(
    amp_obs: np.ndarray,
    mean_a: float,
    patterns: list[list[int]],
    shifts_base: list[list[int]],
    theta_bounds: tuple[float, float],
    z_basis: np.ndarray,
    pmask: np.ndarray,
    hr_size: int,
    n_seeds: int = 32,
) -> tuple[np.ndarray, float, float]:
    lb = np.array([-2.5, -1.6, -1.5, -1.3, -1.3, -1.1], dtype=np.float64)
    ub = -lb
    sampler = qmc.Sobol(d=6, scramble=True, seed=0)
    seeds = qmc.scale(sampler.random(n_seeds), lb, ub)

    coarse_thetas = np.linspace(theta_bounds[0], theta_bounds[1], 11)
    candidates: list[tuple[float, float, np.ndarray]] = []
    for th in coarse_thetas:
        best_th = (1e9, float(th), seeds[0])
        for s in seeds:
            c1, r1 = run_rpie_adam(
                amp_obs, mean_a, patterns, shifts_base, float(th), z_basis, pmask, hr_size, s, n_loops=10, lr_c=0.28
            )
            if r1 < best_th[0]:
                best_th = (r1, float(th), c1)
        candidates.append(best_th)
    candidates.sort(key=lambda item: item[0])

    best_r = 1e9
    best_th_final = 0.0
    best_c_final = np.zeros(6, dtype=np.float64)
    for _, th0, c0 in candidates[:3]:
        lo = max(theta_bounds[0], th0 - 2.5)
        hi = min(theta_bounds[1], th0 + 2.5)
        res1 = minimize_scalar(
            lambda th, _c0=c0: run_rpie_adam(
                amp_obs, mean_a, patterns, shifts_base, float(th), z_basis, pmask, hr_size, _c0, n_loops=18, lr_c=0.14
            )[1],
            bounds=(lo, hi),
            method="bounded",
            options={"xatol": 0.05},
        )
        c1, _ = run_rpie_adam(
            amp_obs, mean_a, patterns, shifts_base, float(res1.x), z_basis, pmask, hr_size, c0, n_loops=90, lr_c=0.10
        )
        res2 = minimize_scalar(
            lambda th, _c1=c1: run_rpie_adam(
                amp_obs, mean_a, patterns, shifts_base, float(th), z_basis, pmask, hr_size, _c1, n_loops=24, lr_c=0.05
            )[1],
            bounds=(max(theta_bounds[0], float(res1.x) - 0.5), min(theta_bounds[1], float(res1.x) + 0.5)),
            method="bounded",
            options={"xatol": 0.01},
        )
        cf, rf = run_rpie_adam(
            amp_obs, mean_a, patterns, shifts_base, float(res2.x), z_basis, pmask, hr_size, c1, n_loops=120, lr_c=0.08
        )
        if rf < best_r:
            best_r = rf
            best_th_final = float(res2.x)
            best_c_final = cf
        if best_r < 0.02:
            break
    return best_c_final, best_th_final, best_r


def solve_workspace(
    assets_dir: Path,
    output_path: Path,
    n_seeds: int = 32,
) -> dict[str, dict[str, dict[str, list[float] | float]]]:
    geom = json.loads((assets_dir / "led_geometry.json").read_text(encoding="utf-8"))
    hr_size = int(geom["hr_size"])
    lr_size = int(geom["lr_size"])
    rows, cols = int(geom["montage_grid"][0]), int(geom["montage_grid"][1])
    na_pix = float(geom["na_radius_px"])
    th_bounds = (float(geom["theta_bounds_deg"][0]), float(geom["theta_bounds_deg"][1]))
    shifts_base = geom["led_shifts_yx_px"]
    z_basis, pmask = zernike_basis(lr_size, na_pix)

    slides_out: dict[str, dict[str, list[float] | float]] = {}
    t_all = time.time()
    for sid in sorted(geom["patterns"].keys()):
        pats = geom["patterns"][sid]
        k_leds = len(pats[0])
        frames = unpack_montage(assets_dir / f"{sid}.png", rows, cols, lr_size)
        frames_n = frames / (float(np.mean(frames)) + 1e-12)
        amp_obs = np.sqrt(frames_n)
        mean_a = float(np.sqrt(np.mean(frames_n) / k_leds) * (lr_size / hr_size))
        t0 = time.time()
        c_est, th_est, rrmse = solve_slide(
            amp_obs, mean_a, pats, shifts_base, th_bounds, z_basis, pmask, hr_size, n_seeds=n_seeds
        )
        print(
            f"{sid}: th={th_est:+6.3f}deg rrmse={rrmse:.5f} t={time.time()-t0:.1f}s "
            f"c={np.round(c_est, 4).tolist()}"
        )
        slides_out[sid] = {
            "zernike_rad": [round(float(v), 6) for v in c_est],
            "theta_deg": round(float(th_est), 4),
        }
    print(f"Total blind solve time: {time.time()-t_all:.1f}s")
    payload = {"slides": slides_out}
    output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=32)
    args = parser.parse_args()
    solve_workspace(args.assets_dir, args.output, n_seeds=args.seeds)


if __name__ == "__main__":
    main()
