#!/usr/bin/env python3
"""Independent 100% blind 3D oblate-spheroid and ring-plane ray-optics oracle.

Reads ONLY /workspace/obs_01.png .. obs_12.png and universal physical constants
of Saturn and the Cassini ISS Wide Angle Camera (zero GT, ephemeris, or timestamp
access), jointly inverts 3D camera pose (cx, cy, roll, B_obs, R_eq_px) and solar
geometry (|B_sun|, delta_lambda) via coarse-to-fine 3D pinhole ray tracing, and
orders all 12 captures strictly by ascending recovered |B_sun|.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import minimize

# Universal physical constants (Saturn & Cassini ISS WAC 1024x1024)
R_EQ = 60268.0
R_POL = 54364.0
F_P = R_POL / R_EQ
IFOV = 59.749e-6
F_PX_1024 = 1.0 / IFOV

RC_IN = 74500.0 / R_EQ
RB_IN = 92000.0 / R_EQ
RB_OUT = 117580.0 / R_EQ
RA_IN = 122170.0 / R_EQ
RA_OUT = 136775.0 / R_EQ

ASINH_K = 8.0
ASINH_DENOM = math.asinh(ASINH_K * 1.15)


def ring_tau(r: np.ndarray) -> np.ndarray:
    """Standard textbook radial normal optical depth profile tau(r / R_EQ)."""
    tau = np.zeros_like(r, dtype=np.float32)
    tau[(r >= RC_IN) & (r < RB_IN)] = 0.14
    tau[(r >= RB_IN) & (r < RB_OUT)] = 1.85
    tau[(r >= RB_OUT) & (r < RA_IN)] = 0.08
    tau[(r >= RA_IN) & (r <= RA_OUT)] = 0.55
    return tau


def render_saturn_2ch(
    height: int,
    width: int,
    cx: float,
    cy: float,
    theta_deg: float,
    b_obs_deg: float,
    r_eq_px: float,
    b_sun_deg: float,
    dlam_deg: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Exact 3D pinhole ray-traced oblate spheroid + ring-plane shadow channels."""
    scale = 1024.0 / width
    f_px = F_PX_1024 / scale
    dist = f_px / max(r_eq_px, 10.0)

    bo = math.radians(b_obs_deg)
    bs = math.radians(max(abs(b_sun_deg), 0.15))
    dl = math.radians(dlam_deg)
    th = math.radians(theta_deg)

    ox, oy, oz = math.cos(bo), 0.0, math.sin(bo)
    cam_x, cam_y, cam_z = dist * ox, dist * oy, dist * oz
    kx, ky, kz = -ox, -oy, -oz
    u0x, u0y, u0z = 0.0, 1.0, 0.0
    v0x, v0y, v0z = -math.sin(bo), 0.0, math.cos(bo)
    sx = math.cos(bs) * math.cos(dl)
    sy = math.cos(bs) * math.sin(dl)
    sz = math.sin(bs)

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    dx = xx - cx
    dy = yy - cy
    ct, st = math.cos(th), math.sin(th)
    u = dx * ct + dy * st
    v = -dx * st + dy * ct

    rx = f_px * kx + u * u0x + v * v0x
    ry = f_px * ky + u * u0y + v * v0y
    rz = f_px * kz + u * u0z + v * v0z
    inv_n = 1.0 / np.sqrt(rx * rx + ry * ry + rz * rz)
    rx *= inv_n
    ry *= inv_n
    rz *= inv_n

    inv_fp2 = 1.0 / (F_P * F_P)
    a_coef = rx * rx + ry * ry + rz * rz * inv_fp2
    b_coef = 2.0 * (cam_x * rx + cam_y * ry + cam_z * rz * inv_fp2)
    c_coef = cam_x * cam_x + cam_y * cam_y + cam_z * cam_z * inv_fp2 - 1.0
    disc = b_coef * b_coef - 4.0 * a_coef * c_coef
    hit_p = disc >= 0.0
    t_p = np.full((height, width), 1e9, dtype=np.float32)
    if np.any(hit_p):
        t0 = (-b_coef - np.sqrt(np.maximum(disc, 0.0))) / (2.0 * a_coef)
        valid_p = hit_p & (t0 > 0.0)
        t_p = np.where(valid_p, t0, 1e9)
        hit_p = valid_p

    img_p = np.zeros((height, width), dtype=np.float32)
    if np.any(hit_p):
        px = cam_x + t_p * rx
        py = cam_y + t_p * ry
        pz = cam_z + t_p * rz
        nx, ny, nz = px, py, pz * inv_fp2
        ni = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
        nx *= ni
        ny *= ni
        nz *= ni
        mu0 = nx * sx + ny * sy + nz * sz
        mu = -(nx * rx + ny * ry + nz * rz)
        lit_p = hit_p & (mu0 > 0.0) & (mu > 0.0)
        base_p = np.where(lit_p, (np.maximum(mu0, 0.0) ** 0.65) * (np.maximum(mu, 0.0) ** 0.15), 0.0)
        ts = -pz / sz
        in_sh = lit_p & (ts > 0.0)
        r_sh = np.sqrt((px + ts * sx) ** 2 + (py + ts * sy) ** 2)
        tau_sh = np.where(in_sh, ring_tau(r_sh), 0.0)
        img_p = base_p * np.exp(-tau_sh / max(math.sin(bs), 0.01))

    t_r = np.where(np.abs(rz) > 1e-7, -cam_z / np.where(np.abs(rz) > 1e-7, rz, 1.0), 1e9)
    ring_x = cam_x + t_r * rx
    ring_y = cam_y + t_r * ry
    rr = np.sqrt(ring_x * ring_x + ring_y * ring_y)
    hit_r = (t_r > 0.0) & (rr >= RC_IN) & (rr <= RA_OUT)

    img_r = np.zeros((height, width), dtype=np.float32)
    alpha_r = np.zeros((height, width), dtype=np.float32)
    if np.any(hit_r):
        tau_r = np.where(hit_r, ring_tau(rr), 0.0)
        sin_bo = max(abs(math.sin(bo)), 0.008)
        alpha_r = np.where(hit_r, 1.0 - np.exp(-tau_r / sin_bo), 0.0)
        a_s = sx * sx + sy * sy + sz * sz * inv_fp2
        b_s = 2.0 * (ring_x * sx + ring_y * sy)
        c_s = ring_x * ring_x + ring_y * ring_y - 1.0
        discs = b_s * b_s - 4.0 * a_s * c_s
        in_sat_sh = hit_r & (discs >= 0.0) & (b_s < 0.0)
        if b_obs_deg >= 0.0:
            r_b = (1.0 - np.exp(-tau_r / max(math.sin(bs), 0.05))) * (
                0.35 + 0.65 * np.minimum(tau_r, 1.2) / 1.2
            )
        else:
            r_b = tau_r * np.exp(-0.9 * tau_r) * 2.5
        img_r = np.where(hit_r & (~in_sat_sh), r_b, 0.0)

    r_front = hit_r & (t_r < t_p)
    ch_p = np.where(r_front & hit_p, (1.0 - alpha_r) * img_p, np.where(hit_p & (~r_front), img_p, 0.0))
    ch_r = np.where(r_front, alpha_r * img_r, np.where(hit_r & (~hit_p), img_r, 0.0))
    return ch_p.astype(np.float32), ch_r.astype(np.float32)


def _ncc(a: np.ndarray, b: np.ndarray) -> float:
    am = a - a.mean()
    bm = b - b.mean()
    denom = float(np.sqrt((am * am).sum() * (bm * bm).sum())) + 1e-12
    return float((am * bm).sum()) / denom


def _compose_and_score(
    obs: np.ndarray,
    obs_lin: np.ndarray,
    obs_gx: np.ndarray,
    obs_gy: np.ndarray,
    obs_gmag: np.ndarray,
    ch_p: np.ndarray,
    ch_r: np.ndarray,
    b_obs_deg: float,
    fine: bool = False,
) -> float:
    a11 = float((ch_p * ch_p).sum()) + 1e-6
    a22 = float((ch_r * ch_r).sum()) + 1e-6
    a12 = float((ch_p * ch_r).sum())
    b1 = float((ch_p * obs_lin).sum())
    b2 = float((ch_r * obs_lin).sum())
    det = a11 * a22 - a12 * a12
    if det > 1e-9:
        wp = max(0.08, (a22 * b1 - a12 * b2) / det)
        wr = (-a12 * b1 + a11 * b2) / det
    else:
        wp = max(0.08, b1 / a11)
        wr = 0.0

    if b_obs_deg >= 0.0:
        wr = min(max(wr, 0.30 * wp), 1.35 * wp)
    else:
        wr = min(max(wr, 0.015 * wp), 0.25 * wp)

    pred = np.clip(np.arcsinh(ASINH_K * (wp * ch_p + wr * ch_r)) / ASINH_DENOM, 0.0, 1.0).astype(np.float32)
    s0 = _ncc(obs, pred)
    if not fine:
        return s0
    gx = cv2.Sobel(pred, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(pred, cv2.CV_32F, 0, 1, ksize=3)
    gmag = np.hypot(gx, gy)
    s1 = _ncc(obs_gmag, gmag)
    s2 = 0.5 * (_ncc(obs_gx, gx) + _ncc(obs_gy, gy))
    return 0.45 * s0 + 0.30 * s1 + 0.25 * s2


ObsCache = tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]


def _precompute_obs_cache(u8: np.ndarray, size: int) -> ObsCache:
    im = cv2.resize(u8.astype(np.float32) / 255.0, (size, size), interpolation=cv2.INTER_AREA)
    im_lin = (np.sinh(im * ASINH_DENOM) / ASINH_K).astype(np.float32)
    gx = cv2.Sobel(im, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(im, cv2.CV_32F, 0, 1, ksize=3)
    gmag = np.hypot(gx, gy)
    return im, im_lin, gx, gy, gmag


def _detect_limb_hypotheses_blind(u8: np.ndarray) -> list[tuple[float, float, float]]:
    f = u8.astype(np.float32) / 255.0
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=5)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=5)
    gmag = np.hypot(gx, gy)

    hyps: list[tuple[float, float, float]] = []
    configs = [(125, 31, 17, 10000), (75, 13, 19, 12000), (45, 5, 11, 6000)]
    for thr, open_k, close_k, min_area in configs:
        mask = (u8 > thr).astype(np.uint8)
        if open_k > 0:
            mask = cv2.morphologyEx(
                mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_k, open_k))
            )
        if close_k > 0:
            mask = cv2.morphologyEx(
                mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_k, close_k))
            )
        n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
        pmask = np.zeros_like(mask)
        for idx in range(1, n_lbl):
            if stats[idx, cv2.CC_STAT_AREA] >= min_area:
                pmask[labels == idx] = 1
        if int(pmask.sum()) < 4000:
            continue
        edge = cv2.dilate(pmask, np.ones((3, 3), np.uint8)) - pmask
        edge[:10, :] = 0
        edge[-10:, :] = 0
        edge[:, :10] = 0
        edge[:, -10:] = 0
        ys, xs = np.where(edge > 0)
        if xs.size < 40:
            continue
        gvals = gmag[ys, xs]
        keep = gvals >= np.percentile(gvals, 35)
        ys_k, xs_k = ys[keep], xs[keep]
        if xs_k.size < 30:
            continue
        gxn = gx[ys_k, xs_k]
        gyn = gy[ys_k, xs_k]
        gn = np.hypot(gxn, gyn) + 1e-8
        gxn /= gn
        gyn /= gn
        ox = np.clip(np.rint(xs_k - 12.0 * gxn).astype(int), 0, 1023)
        oy = np.clip(np.rint(ys_k - 12.0 * gyn).astype(int), 0, 1023)
        dark_out = u8[oy, ox] < 45
        if int(dark_out.sum()) >= 30:
            xs_k, ys_k = xs_k[dark_out], ys_k[dark_out]
            gxn, gyn = gxn[dark_out], gyn[dark_out]
        pts = np.stack([xs_k.astype(np.float64), ys_k.astype(np.float64)], axis=1)
        rng = np.random.default_rng(2026 + thr)
        best_inl = -1
        best_c: tuple[float, float, float] | None = None
        n_pts = len(pts)
        for _ in range(1800):
            idx = rng.choice(n_pts, size=3, replace=False)
            ax, ay = float(pts[idx[0], 0]), float(pts[idx[0], 1])
            bx, by = float(pts[idx[1], 0]), float(pts[idx[1], 1])
            cx_, cy_ = float(pts[idx[2], 0]), float(pts[idx[2], 1])
            d = 2.0 * (ax * (by - cy_) + bx * (cy_ - ay) + cx_ * (ay - by))
            if abs(d) < 1e-3:
                continue
            ux = (
                (ax * ax + ay * ay) * (by - cy_)
                + (bx * bx + by * by) * (cy_ - ay)
                + (cx_ * cx_ + cy_ * cy_) * (ay - by)
            ) / d
            uy = (
                (ax * ax + ay * ay) * (cx_ - bx)
                + (bx * bx + by * by) * (ax - cx_)
                + (cx_ * cx_ + cy_ * cy_) * (bx - ax)
            ) / d
            rad = math.hypot(ax - ux, ay - uy)
            if not (210.0 <= rad <= 750.0 and -350.0 <= ux <= 1374.0 and -350.0 <= uy <= 1374.0):
                continue
            dists = np.hypot(pts[:, 0] - ux, pts[:, 1] - uy)
            dot = ((ux - pts[:, 0]) * gxn + (uy - pts[:, 1]) * gyn) / (dists + 1e-6)
            inl = int(((np.abs(dists - rad) < 14.0) & (dot > 0.72)).sum())
            if inl > best_inl:
                best_inl = inl
                best_c = (ux, uy, rad)
        if best_c is not None and best_inl >= 25:
            ux, uy, rad = best_c
            dists = np.hypot(pts[:, 0] - ux, pts[:, 1] - uy)
            dot = ((ux - pts[:, 0]) * gxn + (uy - pts[:, 1]) * gyn) / (dists + 1e-6)
            inl_m = (np.abs(dists - rad) < 16.0) & (dot > 0.72)
            if int(inl_m.sum()) >= 20:
                p_in = pts[inl_m]
                a_mat = np.column_stack([2.0 * p_in[:, 0], 2.0 * p_in[:, 1], np.ones(len(p_in))])
                sol, _, _, _ = np.linalg.lstsq(a_mat, p_in[:, 0] ** 2 + p_in[:, 1] ** 2, rcond=None)
                cx_r, cy_r = float(sol[0]), float(sol[1])
                r_r = float(math.sqrt(max(float(sol[2]) + cx_r**2 + cy_r**2, 1.0)))
                if 200.0 <= r_r <= 760.0 and -350.0 <= cx_r <= 1374.0 and -350.0 <= cy_r <= 1374.0:
                    ux, uy, rad = cx_r, cy_r, r_r
            if all(math.hypot(ux - h[0], uy - h[1]) > 50.0 or abs(rad - h[2]) > 50.0 for h in hyps):
                hyps.append((ux, uy, rad))
            rad_eq = min(740.0, rad * 1.10)
            if all(math.hypot(ux - h[0], uy - h[1]) > 50.0 or abs(rad_eq - h[2]) > 50.0 for h in hyps):
                hyps.append((ux, uy, rad_eq))

    if not hyps:
        hyps.append((512.0, 512.0, 400.0))
    return hyps[:5]


def _detect_ring_orientations_blind(u8: np.ndarray) -> list[float]:
    f = cv2.resize(u8.astype(np.float32) / 255.0, (256, 256), interpolation=cv2.INTER_AREA)
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) + 90.0) % 180.0
    m = mag > np.percentile(mag, 85)
    hist, edges = np.histogram(ang[m], bins=36, range=(0.0, 180.0), weights=mag[m])
    hist_s = np.roll(hist, -1) * 0.25 + hist * 0.5 + np.roll(hist, 1) * 0.25
    peaks: list[float] = []
    for idx in np.argsort(hist_s)[::-1]:
        deg = float(edges[idx] + 2.5)
        if all(min(abs(deg - p), 180.0 - abs(deg - p)) >= 12.0 for p in peaks):
            peaks.append(deg)
        if len(peaks) >= 4:
            break
    return peaks


Seed = tuple[float, float, float, float, float, float, float, float]


def _refine_and_evaluate(
    seeds: list[Seed], c128: ObsCache, c256: ObsCache, c512: ObsCache
) -> tuple[float, np.ndarray]:
    refined_128: list[tuple[float, np.ndarray]] = []
    for _, cx0, cy0, r0, th, bo, bs, dl in seeds:
        x0 = np.array([cx0 / 8.0, cy0 / 8.0, th, bo, r0 / 8.0, bs, dl], dtype=np.float64)

        def loss128(p: np.ndarray) -> float:
            cx_, cy_, th_, bo_, r_, bs_, dl_ = (float(v) for v in p)
            if not (24.0 <= r_ <= 98.0 and -60.0 <= bo_ <= 60.0 and 0.4 <= bs_ <= 27.8):
                return 2.0
            if not (-55.0 <= cx_ <= 183.0 and -55.0 <= cy_ <= 183.0):
                return 2.0
            cp, cr = render_saturn_2ch(128, 128, cx_, cy_, th_, bo_, r_, bs_, dl_)
            return -_compose_and_score(*c128, cp, cr, bo_, fine=True)

        res = minimize(loss128, x0, method="Powell", options={"maxiter": 45, "ftol": 1e-4, "xtol": 5e-3})
        refined_128.append((-float(res.fun), res.x))

    refined_128.sort(key=lambda x: x[0], reverse=True)

    top_128: list[tuple[float, np.ndarray]] = [refined_128[0]]
    for sc, p in refined_128[1:]:
        if len(top_128) < 3:
            top_128.append((sc, p))
        elif all(float(p[3]) * float(q[3]) >= 0.0 for _, q in top_128):
            continue
        elif len(top_128) < 4:
            top_128.append((sc, p))

    candidates_256: list[tuple[float, np.ndarray]] = []
    for _, p128 in top_128:
        bo_variants = [float(p128[3])]
        if abs(float(p128[3])) < 8.0:
            bo_variants.append(-1.5 if float(p128[3]) >= 0.0 else 0.6)
        for bo_init in bo_variants:
            p256_base = p128.copy()
            p256_base[0] *= 2.0
            p256_base[1] *= 2.0
            p256_base[4] *= 2.0
            p256_base[3] = bo_init
            sweep_bs = np.linspace(0.7, 27.0, 34)
            sweep_sc = []
            for bs_try in sweep_bs:
                cp, cr = render_saturn_2ch(
                    256,
                    256,
                    float(p256_base[0]),
                    float(p256_base[1]),
                    float(p256_base[2]),
                    float(p256_base[3]),
                    float(p256_base[4]),
                    float(bs_try),
                    float(p256_base[6]),
                )
                sweep_sc.append(_compose_and_score(*c256, cp, cr, float(p256_base[3]), fine=True))
            bs_peaks: list[float] = []
            for idx in np.argsort(sweep_sc)[::-1]:
                bval = float(sweep_bs[idx])
                if all(abs(bval - bp) >= 4.5 for bp in bs_peaks):
                    bs_peaks.append(bval)
                if len(bs_peaks) >= 2:
                    break
            for bp in bs_peaks:
                p256 = p256_base.copy()
                p256[5] = bp

                def loss256(p: np.ndarray) -> float:
                    cx_, cy_, th_, bo_, r_, bs_, dl_ = (float(v) for v in p)
                    if not (48.0 <= r_ <= 196.0 and -60.0 <= bo_ <= 60.0 and 0.4 <= bs_ <= 27.8):
                        return 2.0
                    if not (-110.0 <= cx_ <= 366.0 and -110.0 <= cy_ <= 366.0):
                        return 2.0
                    cp, cr = render_saturn_2ch(256, 256, cx_, cy_, th_, bo_, r_, bs_, dl_)
                    return -_compose_and_score(*c256, cp, cr, bo_, fine=True)

                res = minimize(loss256, p256, method="Powell", options={"maxiter": 35, "ftol": 5e-5, "xtol": 2e-3})
                candidates_256.append((-float(res.fun), res.x))

    candidates_256.sort(key=lambda x: x[0], reverse=True)

    top_256: list[tuple[float, np.ndarray]] = []
    for sc, p in candidates_256:
        if all(abs(float(p[5]) - float(q[5])) >= 2.5 or abs(float(p[3]) - float(q[3])) >= 5.0 for _, q in top_256):
            top_256.append((sc, p))
        if len(top_256) >= 2:
            break

    best_sc_512 = -1e9
    best_p_512 = top_256[0][1].copy()
    best_p_512[0] *= 2.0
    best_p_512[1] *= 2.0
    best_p_512[4] *= 2.0

    for _, p256 in top_256:
        p512 = p256.copy()
        p512[0] *= 2.0
        p512[1] *= 2.0
        p512[4] *= 2.0
        grid_bs = np.unique(
            np.concatenate(
                [
                    np.linspace(0.7, 26.8, 28),
                    np.linspace(max(0.5, float(p512[5]) - 2.0), min(27.5, float(p512[5]) + 2.0), 21),
                ]
            )
        )
        b_sc = -1e9
        b_bs = float(p512[5])
        for bs_t in grid_bs:
            cp, cr = render_saturn_2ch(
                512,
                512,
                float(p512[0]),
                float(p512[1]),
                float(p512[2]),
                float(p512[3]),
                float(p512[4]),
                float(bs_t),
                float(p512[6]),
            )
            sc_t = _compose_and_score(*c512, cp, cr, float(p512[3]), fine=True)
            if sc_t > b_sc:
                b_sc = sc_t
                b_bs = float(bs_t)
        p512[5] = b_bs

        def loss512(p: np.ndarray) -> float:
            cx_, cy_, th_, bo_, r_, bs_, dl_ = (float(v) for v in p)
            if not (96.0 <= r_ <= 392.0 and -60.0 <= bo_ <= 60.0 and 0.4 <= bs_ <= 27.8):
                return 2.0
            cp, cr = render_saturn_2ch(512, 512, cx_, cy_, th_, bo_, r_, bs_, dl_)
            return -_compose_and_score(*c512, cp, cr, bo_, fine=True)

        res512 = minimize(loss512, p512, method="Powell", options={"maxiter": 14, "ftol": 5e-5, "xtol": 2e-3})
        sc512 = -float(res512.fun)
        if sc512 > best_sc_512:
            best_sc_512 = sc512
            best_p_512 = res512.x

    return best_sc_512, best_p_512


def _run_coarse_search(
    circle_hyps: list[tuple[float, float, float]], full_thetas: list[float], c64: ObsCache, n_seeds: int = 10
) -> list[Seed]:
    bobs_grid = [-35.0, -24.0, -12.0, -1.5, 0.5, 13.0, 26.0, 38.0]
    dlam_grid = [-105.0, -60.0, -15.0, 15.0, 60.0, 105.0]
    coarse_hits: list[Seed] = []
    for cx0, cy0, r0 in circle_hyps:
        cx64, cy64, r64 = cx0 / 16.0, cy0 / 16.0, r0 / 16.0
        for th in full_thetas:
            for bo in bobs_grid:
                for dl in dlam_grid:
                    cp, cr = render_saturn_2ch(64, 64, cx64, cy64, th, bo, r64, 14.0, dl)
                    sc = _compose_and_score(*c64, cp, cr, bo, fine=False)
                    if sc > 0.65:
                        best_bs_sc = _compose_and_score(*c64, cp, cr, bo, fine=True)
                        best_bs = 14.0
                        for bs_t in (5.0, 22.0):
                            cp2, cr2 = render_saturn_2ch(64, 64, cx64, cy64, th, bo, r64, bs_t, dl)
                            sc2 = _compose_and_score(*c64, cp2, cr2, bo, fine=True)
                            if sc2 > best_bs_sc:
                                best_bs_sc = sc2
                                best_bs = bs_t
                        coarse_hits.append((best_bs_sc, cx0, cy0, r0, th, bo, best_bs, dl))
    coarse_hits.sort(key=lambda x: x[0], reverse=True)
    seeds: list[Seed] = []
    for h in coarse_hits:
        _, cx0, cy0, r0, th, bo, _, dl = h
        if all(
            not (
                min(abs(th - th2) % 360.0, 360.0 - (abs(th - th2) % 360.0)) < 18.0
                and abs(bo - bo2) < 10.0
                and (bo * bo2 >= 0.0)
                and abs(dl - dl2) < 35.0
                and math.hypot(cx0 - cx2, cy0 - cy2) < 80.0
                and abs(r0 - r2) < 80.0
            )
            for _, cx2, cy2, r2, th2, bo2, _, dl2 in seeds
        ):
            seeds.append(h)
        if len(seeds) >= n_seeds:
            break
    return seeds


def solve_single_image_blind(task: tuple[str, str]) -> tuple[str, dict[str, Any]]:
    oid, img_path = task
    ti = time.time()
    u8 = np.array(Image.open(img_path), dtype=np.uint8)
    circle_hyps = _detect_limb_hypotheses_blind(u8)
    theta_peaks = _detect_ring_orientations_blind(u8)

    c48 = _precompute_obs_cache(u8, 48)
    c64 = _precompute_obs_cache(u8, 64)
    c128 = _precompute_obs_cache(u8, 128)
    c256 = _precompute_obs_cache(u8, 256)
    c512 = _precompute_obs_cache(u8, 512)

    cand_thetas: list[float] = []
    for t in theta_peaks + [0.0, 20.0, 40.0, 60.0, 80.0, 100.0, 120.0, 140.0, 160.0]:
        if all(min(abs(t - c), 180.0 - abs(t - c)) >= 10.0 for c in cand_thetas):
            cand_thetas.append(t)
    full_thetas = cand_thetas + [t + 180.0 for t in cand_thetas]

    seeds = _run_coarse_search(circle_hyps, full_thetas, c64, n_seeds=10)
    best_sc = -1e9
    p_opt: np.ndarray | None = None
    if seeds:
        best_sc, p_opt = _refine_and_evaluate(seeds, c128, c256, c512)

    # Self-diagnostic physical residual check: if fit score < 0.78, run symmetric 4x4 blind global grid
    used_fallback = False
    if best_sc < 0.78 or p_opt is None:
        used_fallback = True
        fb_thetas: list[float] = []
        for t in theta_peaks[:4] + [0.0, 30.0, 60.0, 90.0, 120.0, 150.0]:
            if all(min(abs(t - c), 180.0 - abs(t - c)) >= 12.0 for c in fb_thetas):
                fb_thetas.append(t)
        fb_thetas = fb_thetas + [t + 180.0 for t in fb_thetas]

        grid_hyps: list[tuple[float, float, float]] = [(512.0, 512.0, r) for r in (320.0, 450.0, 600.0)]
        for gx in (128.0, 360.0, 664.0, 896.0):
            for gy in (128.0, 360.0, 664.0, 896.0):
                grid_hyps.append((gx, gy, 630.0))

        fb_hits: list[Seed] = []
        for cx0, cy0, r0 in grid_hyps:
            cx48, cy48, r48 = cx0 * (48.0 / 1024.0), cy0 * (48.0 / 1024.0), r0 * (48.0 / 1024.0)
            for th in fb_thetas:
                for bo in (-30.0, -14.0, -1.5, 13.0, 36.0):
                    for dl in (-100.0, -55.0, -12.0, 12.0, 55.0, 100.0):
                        cp, cr = render_saturn_2ch(48, 48, cx48, cy48, th, bo, r48, 12.0, dl)
                        sc = _compose_and_score(*c48, cp, cr, bo, fine=False)
                        if sc > 0.62:
                            sc_f = _compose_and_score(*c48, cp, cr, bo, fine=True)
                            fb_hits.append((sc_f, cx0, cy0, r0, th, bo, 12.0, dl))
        fb_hits.sort(key=lambda x: x[0], reverse=True)
        fb_seeds: list[Seed] = []
        for h in fb_hits:
            _, cx0, cy0, _, th, bo, _, _ = h
            if all(
                not (
                    min(abs(th - th2) % 360.0, 360.0 - (abs(th - th2) % 360.0)) < 18.0
                    and abs(bo - bo2) < 12.0
                    and (bo * bo2 >= 0.0)
                    and math.hypot(cx0 - cx2, cy0 - cy2) < 150.0
                )
                for _, cx2, cy2, _, th2, bo2, _, _ in fb_seeds
            ):
                fb_seeds.append(h)
            if len(fb_seeds) >= 8:
                break
        if fb_seeds:
            sc_fb, p_fb = _refine_and_evaluate(fb_seeds, c128, c256, c512)
            if sc_fb > best_sc or p_opt is None:
                best_sc = sc_fb
                p_opt = p_fb

    if p_opt is None:
        raise RuntimeError(f"Blind solver failed to converge on {oid}")

    return oid, {
        "score": round(best_sc, 4),
        "fallback": used_fallback,
        "cx_1024": round(float(p_opt[0] * 2.0), 1),
        "cy_1024": round(float(p_opt[1] * 2.0), 1),
        "theta_deg": round(float(p_opt[2] % 360.0), 2),
        "B_obs_est": round(float(p_opt[3]), 2),
        "R_eq_px_1024": round(float(p_opt[4] * 2.0), 1),
        "D_est_Mkm": round(float(R_EQ * F_PX_1024 / (p_opt[4] * 2.0) / 1e6), 3),
        "abs_B_sun_est": round(float(p_opt[5]), 3),
        "dlam_est": round(float(p_opt[6]), 2),
        "elapsed_s": round(time.time() - ti, 1),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run blind 3D physics oracle on Saturn assets.")
    parser.add_argument(
        "--assets-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "environment" / "assets",
    )
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    t0 = time.time()
    tasks = [(f"obs_{i:02d}", str(args.assets_dir / f"obs_{i:02d}.png")) for i in range(1, 13)]
    preds: dict[str, dict[str, Any]] = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for oid, res in ex.map(solve_single_image_blind, tasks):
            preds[oid] = res
            print(
                f"{oid}: |Bs|_est={res['abs_B_sun_est']:5.2f} deg | |Bo|_est={abs(res['B_obs_est']):4.1f} deg | "
                f"D_est={res['D_est_Mkm']:.2f}M km | sc={res['score']:.3f} | {res['elapsed_s']:.1f}s",
                flush=True,
            )

    ordered_ids = sorted(preds.keys(), key=lambda o: float(preds[o]["abs_B_sun_est"]))
    summary = {
        "ordered_ids": ordered_ids,
        "elapsed_total_s": round(time.time() - t0, 1),
        "per_observation": preds,
    }
    print(f"Blind oracle ordered_ids: {ordered_ids}")
    if args.out is not None:
        args.out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
