#!/usr/bin/env python3
"""Fast zero-prior 6-DOF 3D oblique heightfield ray-marching solver + failed 2D CV controls for geo-terrain-multisensor-001 v4."""
from __future__ import annotations

import json
import math
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment, minimize

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"

Z_SCALE_M = 8.0
XY_SCALE_M = 30.0
IMG_SIZE = 192
FOCAL_PX = 260.0


def camera_basis(az_deg: float, tilt_deg: float, roll_deg: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    az, ti, ro = map(math.radians, (az_deg, tilt_deg, roll_deg))
    f = np.array([math.sin(ti) * math.cos(az), math.sin(ti) * math.sin(az), math.cos(ti)], dtype=np.float32)
    r0 = np.cross(f, np.array([0.0, 0.0, -1.0], dtype=np.float32))
    r0 /= np.linalg.norm(r0)
    d0 = np.cross(f, r0)
    d0 /= np.linalg.norm(d0)
    rc = math.cos(ro) * r0 + math.sin(ro) * d0
    dc = -math.sin(ro) * r0 + math.cos(ro) * d0
    return rc, dc, f


def precompute_dem(dem_u8: np.ndarray):
    d128 = cv2.resize(dem_u8, (128, 128), interpolation=cv2.INTER_AREA).astype(np.float32)
    zs128 = cv2.GaussianBlur(d128, (0, 0), 1.0)
    gy128, gx128 = np.gradient(zs128)
    sn128 = np.sqrt(gx128 ** 2 + gy128 ** 2 + 6.0 ** 2)
    ch128 = [
        (-gx128 / sn128).astype(np.float32),
        (-gy128 / sn128).astype(np.float32),
        ((zs128 - cv2.GaussianBlur(zs128, (0, 0), 14.0)) / (zs128.std() + 1e-6)).astype(np.float32),
    ]
    f1 = [np.fft.rfft2(c).astype(np.complex64) for c in ch128]
    f2 = [[np.fft.rfft2(ch128[a] * ch128[b]).astype(np.complex64) for b in range(3)] for a in range(3)]

    z_grid = (dem_u8.astype(np.float32) * Z_SCALE_M).astype(np.float32)
    zs512 = cv2.GaussianBlur(dem_u8.astype(np.float32), (0, 0), 2.0)
    gy512, gx512 = np.gradient(zs512)
    sn512 = np.sqrt(gx512 ** 2 + gy512 ** 2 + 10.0 ** 2)
    nx512 = (-gx512 / sn512).astype(np.float32)
    ny512 = (-gy512 / sn512).astype(np.float32)
    zh512 = ((zs512 - cv2.GaussianBlur(zs512, (0, 0), 40.0)) / (zs512.std() + 1e-6)).astype(np.float32)
    return (f1, f2), (z_grid, nx512, ny512, zh512, float(z_grid.max()))


def eval_3d_r2(
    dem3d: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float],
    q_hp: np.ndarray,
    cx: float,
    cy: float,
    az_deg: float,
    tilt_deg: float,
    roll_deg: float,
    slant_m: float,
    n_steps: int = 44,
    n_bin: int = 5,
) -> float:
    if not (110.0 <= cx <= 402.0 and 110.0 <= cy <= 402.0 and 28.0 <= tilt_deg <= 56.0 and -52.0 <= roll_deg <= 52.0 and 3350.0 <= slant_m <= 5700.0):
        return 0.0
    z_grid, nx, ny, zh, z_max = dem3d
    sz = q_hp.shape[0]
    rc, dc, f = camera_basis(az_deg, tilt_deg, roll_deg)
    x0, y0 = int(cx), int(cy)
    fx_, fy_ = cx - x0, cy - y0
    zt = float(
        (1.0 - fx_) * (1.0 - fy_) * z_grid[y0, x0]
        + fx_ * (1.0 - fy_) * z_grid[y0, x0 + 1]
        + (1.0 - fx_) * fy_ * z_grid[y0 + 1, x0]
        + fx_ * fy_ * z_grid[y0 + 1, x0 + 1]
    )
    T = np.array([cx * XY_SCALE_M, cy * XY_SCALE_M, -zt], dtype=np.float32)
    C = T - np.float32(slant_m) * f
    c0 = (sz - 1) * 0.5
    sc_f = FOCAL_PX * (sz / float(IMG_SIZE))
    idx = (np.arange(sz, dtype=np.float32) - c0) / sc_f
    du, dv = np.meshgrid(idx, idx)
    dx = f[0] + du * rc[0] + dv * dc[0]
    dy = f[1] + du * rc[1] + dv * dc[1]
    dz = f[2] + du * rc[2] + dv * dc[2]
    invn = 1.0 / np.sqrt(dx * dx + dy * dy + dz * dz)
    dx *= invn
    dy *= invn
    dz *= invn
    if float(dz.min()) <= 0.08:
        return 0.0
    t_start = np.maximum(100.0, (-z_max - C[2]) / dz - 40.0)
    t_end = np.minimum(24000.0, (0.0 - C[2]) / dz + 40.0)
    dt = (t_end - t_start) / n_steps
    t_cur = t_start.copy()
    hit = np.zeros((sz, sz), dtype=bool)
    t_lo = t_start.copy()
    t_hi = t_end.copy()
    inv30 = np.float32(1.0 / XY_SCALE_M)
    for _ in range(n_steps):
        px = (C[0] + t_cur * dx) * inv30
        py = (C[1] + t_cur * dy) * inv30
        h = cv2.remap(z_grid, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        below = (-(C[2] + t_cur * dz) <= h) & (~hit)
        t_hi[below] = t_cur[below]
        t_lo[below] = np.maximum(t_start[below], t_cur[below] - dt[below])
        hit |= below
        t_cur += dt
    for _ in range(n_bin):
        tm = 0.5 * (t_lo + t_hi)
        px = (C[0] + tm * dx) * inv30
        py = (C[1] + tm * dy) * inv30
        h = cv2.remap(z_grid, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        below = -(C[2] + tm * dz) <= h
        t_hi[below] = tm[below]
        t_lo[~below] = tm[~below]
    t_hit = 0.5 * (t_lo + t_hi)
    hx = (C[0] + t_hit * dx) * inv30
    hy = (C[1] + t_hit * dy) * inv30
    if float((hit & (hx >= 2.0) & (hx <= 509.0) & (hy >= 2.0) & (hy <= 509.0)).mean()) < 0.96:
        return 0.0
    nx_s = cv2.remap(nx, hx, hy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    ny_s = cv2.remap(ny, hx, hy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    zh_s = cv2.remap(zh, hx, hy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    X = np.column_stack([np.ones(sz * sz, dtype=np.float64), nx_s.ravel(), ny_s.ravel(), zh_s.ravel()])
    y = q_hp.ravel().astype(np.float64)
    y -= y.mean()
    y /= float(np.linalg.norm(y)) + 1e-9
    Q, _ = np.linalg.qr(X)
    return float(np.sum((Q.T @ y)[1:] ** 2))


def rectify_central_homography(q192_hp: np.ndarray, az_deg: float, tilt_deg: float, roll_deg: float, slant_m: float, rad_px: float):
    rc, dc, f = camera_basis(az_deg, tilt_deg, roll_deg)
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float32)
    gx = (xx - 31.5) * 120.0
    gy = (yy - 31.5) * 120.0
    rm = np.hypot(xx - 31.5, yy - 31.5) <= rad_px
    vx = gx + slant_m * f[0]
    vy = gy + slant_m * f[1]
    vz = slant_m * f[2]
    zf = vx * f[0] + vy * f[1] + vz * f[2]
    inv_zf = FOCAL_PX / np.maximum(zf, 10.0)
    u = 95.5 + inv_zf * (vx * rc[0] + vy * rc[1] + vz * rc[2])
    v = 95.5 + inv_zf * (vx * dc[0] + vy * dc[1] + vz * dc[2])
    valid = rm & (u >= 6.0) & (u <= 185.0) & (v >= 6.0) & (v <= 185.0) & (zf > 100.0)
    warped = cv2.remap(q192_hp, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)
    return warped, valid


def refine_6dof_nm(
    dem3d,
    q_hp: np.ndarray,
    p0: tuple[float, float, float, float, float, float],
    scales: tuple[float, float, float, float, float, float],
    maxfev: int = 380,
    n_steps: int = 44,
    n_bin: int = 5,
) -> tuple[float, float, float, float, float, float, float]:
    cx0, cy0, az0, ti0, ro0, sl0 = p0
    sx, sy, saz, sti, sro, ssl = scales

    def unpack(u: np.ndarray):
        cx = cx0 + u[0] * sx
        cy = cy0 + u[1] * sy
        ti = ti0 + u[3] * sti
        # Coupled (az, roll) valley direction u[2] + pure in-plane roll u[4]
        az = (az0 + u[2] * saz) % 360.0
        ro = ro0 - u[2] * saz * math.cos(math.radians(max(24.0, min(60.0, ti)))) + u[4] * sro
        sl = sl0 + u[5] * ssl
        return cx, cy, az, ti, ro, sl

    simplex = np.vstack([np.zeros(6), np.eye(6)])
    res = minimize(
        lambda u: -eval_3d_r2(dem3d, q_hp, *unpack(u), n_steps=n_steps, n_bin=n_bin),
        np.zeros(6),
        method="Nelder-Mead",
        options={"initial_simplex": simplex, "maxfev": maxfev, "xatol": 0.015, "fatol": 1e-4},
    )
    cx, cy, az, ti, ro, sl = unpack(res.x)
    return float(-res.fun), cx, cy, az % 360.0, ti, ro, sl


def run_failed_2d_controls(dem_imgs: dict[str, np.ndarray], tir_imgs: dict[str, np.ndarray], dem_f: list, gt_path: Path) -> None:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))["terrains"]
    d_ids = sorted(dem_imgs.keys())
    t_ids = sorted(tir_imgs.keys())
    n = len(d_ids)

    # Control 1: Intensity + Gradient-Magnitude Histogram Shortcut (proves local contrast norm eliminates statistical shortcuts)
    def hist_feat(img):
        h1 = cv2.calcHist([img], [0], None, [16], [0, 256]).ravel()
        h1 /= h1.sum() + 1e-9
        gx = cv2.Sobel(img, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(img, cv2.CV_32F, 0, 1, ksize=3)
        h2, _ = np.histogram(np.hypot(gx, gy), bins=16, range=(0, 200))
        return np.concatenate([h1, h2 / (h2.sum() + 1e-9)])

    df_h = [hist_feat(dem_imgs[d]) for d in d_ids]
    tf_h = [hist_feat(tir_imgs[t]) for t in t_ids]
    r_h, c_h = linear_sum_assignment(np.array([[np.linalg.norm(a - b) for b in tf_h] for a in df_h]))
    hist_hits = sum(1 for r, c in zip(r_h, c_h) if t_ids[c] == gt[d_ids[r]]["tir_id"])

    # Control 2: ORB keypoint matching
    orb = cv2.ORB_create(nfeatures=600)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    orb_s = np.zeros((n, n))
    for i, did in enumerate(d_ids):
        _, d1 = orb.detectAndCompute(dem_imgs[did], None)
        for j, tid in enumerate(t_ids):
            _, d2 = orb.detectAndCompute(tir_imgs[tid], None)
            if d1 is not None and d2 is not None and len(d1) and len(d2):
                orb_s[i, j] = sum(1 for m in bf.match(d1, d2) if m.distance < 55)
    ri, ci = linear_sum_assignment(-orb_s)
    orb_hits = sum(1 for r, c in zip(ri, ci) if t_ids[c] == gt[d_ids[r]]["tir_id"])

    valid_box = np.zeros((128, 128), dtype=bool)
    valid_box[32:96, 32:96] = True
    yy, xx = np.mgrid[0:64, 0:64]
    rm1 = np.hypot(xx - 31.5, yy - 31.5) <= 14.0
    msk1 = np.zeros((128, 128), dtype=np.float32)
    msk1[:64, :64] = rm1.astype(np.float32)
    fmsk1 = np.conj(np.fft.rfft2(np.roll(np.roll(msk1, -32, 0), -32, 1)))
    N1 = float(rm1.sum())
    Ginv1 = []
    for f1, f2 in dem_f:
        ms = [np.fft.irfft2(f1[a] * fmsk1, s=(128, 128)) / N1 for a in range(3)]
        G = np.zeros((128, 128, 3, 3), dtype=np.float32)
        for a in range(3):
            for b in range(a, 3):
                v = np.fft.irfft2(f2[a][b] * fmsk1, s=(128, 128)) - N1 * ms[a] * ms[b]
                G[:, :, a, b] = G[:, :, b, a] = v
        G[:, :, 0, 0] += 1e-2; G[:, :, 1, 1] += 1e-2; G[:, :, 2, 2] += 1e-2
        Ginv1.append(np.linalg.inv(G).astype(np.float32))
    sim2_mat = np.zeros((n, n))
    for q_idx, tid in enumerate(t_ids):
        p36 = cv2.resize(tir_imgs[tid], (36, 36), interpolation=cv2.INTER_AREA).astype(np.float32)
        p36 -= cv2.GaussianBlur(p36, (0, 0), 6.0)
        tpls = []
        for ang in range(0, 360, 15):
            M = cv2.getRotationMatrix2D((17.5, 17.5), float(ang), 1.0)
            M[0, 2] += 31.5 - 17.5; M[1, 2] += 31.5 - 17.5
            rot = cv2.warpAffine(p36, M, (64, 64))
            vals = rot[rm1]
            tn = np.zeros_like(rot)
            tn[rm1] = (vals - vals.mean()) / (np.linalg.norm(vals - vals.mean()) + 1e-6)
            tpl = np.zeros((128, 128), dtype=np.float32)
            tpl[:64, :64] = tn
            tpls.append(np.roll(np.roll(tpl, -32, 0), -32, 1))
        ftpl_b = np.conj(np.fft.rfft2(np.stack(tpls, axis=0))).astype(np.complex64)
        for d_i, (f1, _) in enumerate(dem_f):
            b0 = np.fft.irfft2(f1[0][None] * ftpl_b, s=(128, 128))
            b1 = np.fft.irfft2(f1[1][None] * ftpl_b, s=(128, 128))
            b2 = np.fft.irfft2(f1[2][None] * ftpl_b, s=(128, 128))
            bvec = np.stack([b0, b1, b2], axis=-1)
            r2 = np.einsum("nijk,ijkl,nijl->nij", bvec, Ginv1[d_i], bvec)
            r2[:, ~valid_box] = 0.0
            sim2_mat[d_i, q_idx] = float(r2.max())
    ri2, ci2 = linear_sum_assignment(-sim2_mat)
    sim2_hits = sum(1 for r, c in zip(ri2, ci2) if t_ids[c] == gt[d_ids[r]]["tir_id"])
    print(f"2D/Shortcut Controls (DEM<->Oblique TIR): Histogram={hist_hits}/{n}, ORB={orb_hits}/{n}, 2D-planar-FFT={sim2_hits}/{n} (all reward=0)")


def solve_sensor_3d(
    d_ids: list[str],
    dem_f: list,
    dem_3d: list,
    qry_imgs: dict[str, np.ndarray],
    label: str,
) -> dict[str, dict[str, object]]:
    q_ids = sorted(qry_imgs.keys())
    n = len(d_ids)
    valid_box = np.zeros((128, 128), dtype=bool)
    valid_box[32:96, 32:96] = True

    slant_grid = (3900.0, 4550.0, 5200.0)
    rad_by_sl = {3900.0: 9.5, 4550.0: 11.0, 5200.0: 12.5}
    tilt_grid = (35.5, 42.5, 49.5)
    roll_grid = (-32.0, 0.0, 32.0)
    yaw_grid = np.arange(0, 360, 12, dtype=np.float32)
    yy64, xx64 = np.mgrid[0:64, 0:64]

    gram_cache = {}
    for sl in slant_grid:
        rm = np.hypot(xx64 - 31.5, yy64 - 31.5) <= rad_by_sl[sl]
        msk = np.zeros((128, 128), dtype=np.float32)
        msk[:64, :64] = rm.astype(np.float32)
        fmsk = np.conj(np.fft.rfft2(np.roll(np.roll(msk, -32, 0), -32, 1)))
        N = float(rm.sum())
        for d_i, (f1, f2) in enumerate(dem_f):
            ms = [np.fft.irfft2(f1[a] * fmsk, s=(128, 128)) / N for a in range(3)]
            G = np.zeros((128, 128, 3, 3), dtype=np.float32)
            for a in range(3):
                for b in range(a, 3):
                    v = np.fft.irfft2(f2[a][b] * fmsk, s=(128, 128)) - N * ms[a] * ms[b]
                    G[:, :, a, b] = G[:, :, b, a] = v
            G[:, :, 0, 0] += 1e-2; G[:, :, 1, 1] += 1e-2; G[:, :, 2, 2] += 1e-2
            gram_cache[(d_i, sl)] = np.linalg.inv(G).astype(np.float32)

    score_mat = np.zeros((n, n), dtype=np.float64)
    top_cands: dict[tuple[int, int], list[tuple[float, float, float, float, float, float, float]]] = {}

    for q_idx, qid in enumerate(q_ids):
        q192 = qry_imgs[qid].astype(np.float32)
        q192_hp = q192 - cv2.GaussianBlur(q192, (0, 0), 26.0)
        q48 = cv2.resize(q192, (48, 48), interpolation=cv2.INTER_AREA).astype(np.float32)
        q48_hp = q48 - cv2.GaussianBlur(q48, (0, 0), 9.0)

        # Build batched FFT templates grouped by slant_m using coupled ground yaw = az + roll*cos(tilt)
        batches_by_sl: dict[float, tuple[np.ndarray, list[tuple[float, float, float]]]] = {}
        for sl in slant_grid:
            rad_px = rad_by_sl[sl]
            tpl_list = []
            meta_list = []
            for ti in tilt_grid:
                cti = math.cos(math.radians(ti))
                for ro in roll_grid:
                    for yaw in yaw_grid:
                        az = float((float(yaw) - ro * cti) % 360.0)
                        w, vmask = rectify_central_homography(q192_hp, az, ti, ro, sl, rad_px)
                        if vmask.sum() < 40:
                            continue
                        vals = w[vmask]
                        tn = np.zeros_like(w, dtype=np.float32)
                        tn[vmask] = (vals - vals.mean()) / (np.linalg.norm(vals - vals.mean()) + 1e-6)
                        tpl = np.zeros((128, 128), dtype=np.float32)
                        tpl[:64, :64] = tn
                        tpl_list.append(np.roll(np.roll(tpl, -32, 0), -32, 1))
                        meta_list.append((ti, ro, az))
            ftpl_all = np.conj(np.fft.rfft2(np.stack(tpl_list, axis=0))).astype(np.complex64)
            batches_by_sl[sl] = (ftpl_all, meta_list)

        for d_i, (f1, _) in enumerate(dem_f):
            picked = []
            for sl, (ftpl_all, meta_list) in batches_by_sl.items():
                Ginv = gram_cache[(d_i, sl)]
                peaks_sl = []
                for start in range(0, len(meta_list), 54):
                    ft = ftpl_all[start : start + 54]
                    b0 = np.fft.irfft2(f1[0][None] * ft, s=(128, 128)).astype(np.float32)
                    b1 = np.fft.irfft2(f1[1][None] * ft, s=(128, 128)).astype(np.float32)
                    b2 = np.fft.irfft2(f1[2][None] * ft, s=(128, 128)).astype(np.float32)
                    r2 = (
                        b0 * (Ginv[:, :, 0, 0] * b0 + 2.0 * Ginv[:, :, 0, 1] * b1 + 2.0 * Ginv[:, :, 0, 2] * b2)
                        + b1 * (Ginv[:, :, 1, 1] * b1 + 2.0 * Ginv[:, :, 1, 2] * b2)
                        + b2 * (Ginv[:, :, 2, 2] * b2)
                    )
                    r2[:, ~valid_box] = 0.0
                    flat = r2.reshape(len(ft), -1)
                    argm = np.argmax(flat, axis=1)
                    vals = flat[np.arange(len(ft)), argm]
                    for k, (val, idx_f) in enumerate(zip(vals, argm)):
                        py, px = divmod(int(idx_f), 128)
                        ti, ro, az = meta_list[start + k]
                        peaks_sl.append((float(val), float(px * 4), float(py * 4), az, ti, ro, sl))
                peaks_sl.sort(key=lambda t: t[0], reverse=True)
                # Equal quota per slant range (prevents small-N mask bias!)
                kept_sl = []
                for p in peaks_sl:
                    if len(kept_sl) >= 20:
                        break
                    if any(
                        math.hypot(p[1] - q[1], p[2] - q[2]) < 14.0
                        and min(abs(p[3] - q[3]) % 360, 360 - abs(p[3] - q[3]) % 360) < 22.0
                        and abs(p[5] - q[5]) < 22.0
                        for q in kept_sl
                    ):
                        continue
                    kept_sl.append(p)
                picked.extend(kept_sl)
            scored3d = []
            for _, cx, cy, az, ti, ro, sl in picked:
                v3 = eval_3d_r2(dem_3d[d_i], q48_hp, cx, cy, az, ti, ro, sl, n_steps=34, n_bin=4)
                scored3d.append((v3, cx, cy, az, ti, ro, sl))
            scored3d.sort(key=lambda t: t[0], reverse=True)
            polished = []
            for _, cx, cy, az, ti, ro, sl in scored3d[:3]:
                res_p = refine_6dof_nm(dem_3d[d_i], q48_hp, (cx, cy, az, ti, ro, sl), (8.0, 8.0, 12.0, 4.5, 8.0, 300.0), maxfev=140, n_steps=34, n_bin=4)
                polished.append(res_p)
            polished.sort(key=lambda t: t[0], reverse=True)
            score_mat[d_i, q_idx] = polished[0][0] if polished else 0.0
            top_cands[(d_i, q_idx)] = polished + scored3d[:3]

    ri, ci = linear_sum_assignment(-score_mat)
    out: dict[str, dict[str, object]] = {}
    for r, c in zip(ri, ci):
        did = d_ids[r]
        qid = q_ids[c]
        q192 = qry_imgs[qid].astype(np.float32)
        q64 = cv2.resize(q192, (64, 64), interpolation=cv2.INTER_AREA).astype(np.float32)
        q64_hp = q64 - cv2.GaussianBlur(q64, (0, 0), 12.0)

        best = (-1.0, 256.0, 256.0, 0.0, 42.0, 0.0, 4400.0)
        for _, cx0, cy0, az0, ti0, ro0, sl0 in top_cands[(r, c)]:
            cand1 = refine_6dof_nm(dem_3d[r], q64_hp, (cx0, cy0, az0, ti0, ro0, sl0), (6.0, 6.0, 10.0, 4.5, 6.0, 260.0), maxfev=360, n_steps=46, n_bin=5)
            cand2 = refine_6dof_nm(dem_3d[r], q64_hp, cand1[1:], (1.8, 1.8, 3.0, 1.5, 2.0, 80.0), maxfev=240, n_steps=56, n_bin=6)
            if cand2[0] > best[0]:
                best = cand2
        bv, bx, by, ba, bt, br, bs = best
        out[did] = {
            "id": qid,
            "cx": round(bx, 2),
            "cy": round(by, 2),
            "azimuth_deg": round(ba % 360.0, 2),
            "off_nadir_deg": round(bt, 2),
            "roll_deg": round(br, 2),
            "slant_range_m": round(bs, 1),
            "r2": round(bv, 3),
        }
        print(f"  [{label}] {did} -> {qid}@({bx:5.1f},{by:5.1f}) az={ba:5.1f} ti={bt:4.1f} ro={br:+5.1f} sl={bs:.0f} | 3D_R2={bv:.3f}")
    return out


def main() -> None:
    t0 = time.time()
    print(f"Environment: Python {platform.python_version()} | numpy {np.__version__} | scipy {scipy.__version__} | opencv {cv2.__version__}")

    dem_imgs = {p.stem: cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in sorted((ASSETS_DIR / "dem").glob("D*.png"))}
    tir_imgs = {p.stem: cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in sorted((ASSETS_DIR / "tir").glob("T*.png"))}
    swir_imgs = {p.stem: cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in sorted((ASSETS_DIR / "swir").glob("S*.png"))}
    assert len(dem_imgs) == 10 and len(tir_imgs) == 10 and len(swir_imgs) == 10

    d_ids = sorted(dem_imgs.keys())
    pre = [precompute_dem(dem_imgs[did]) for did in d_ids]
    dem_f = [p[0] for p in pre]
    dem_3d = [p[1] for p in pre]

    run_failed_2d_controls(dem_imgs, tir_imgs, dem_f, TASK_DIR / "tests" / "gt.json")

    sol_t = solve_sensor_3d(d_ids, dem_f, dem_3d, tir_imgs, "3D DEM<->TIR")
    sol_s = solve_sensor_3d(d_ids, dem_f, dem_3d, swir_imgs, "3D DEM<->SWIR")

    pred_terrains = {}
    for did in d_ids:
        t = sol_t[did]
        s = sol_s[did]
        pred_terrains[did] = {
            "tir_id": t["id"],
            "tir_cx": t["cx"],
            "tir_cy": t["cy"],
            "tir_azimuth_deg": t["azimuth_deg"],
            "tir_off_nadir_deg": t["off_nadir_deg"],
            "tir_roll_deg": t["roll_deg"],
            "tir_slant_range_m": t["slant_range_m"],
            "swir_id": s["id"],
            "swir_cx": s["cx"],
            "swir_cy": s["cy"],
            "swir_azimuth_deg": s["azimuth_deg"],
            "swir_off_nadir_deg": s["off_nadir_deg"],
            "swir_roll_deg": s["roll_deg"],
            "swir_slant_range_m": s["slant_range_m"],
        }

    print(f"Zero-prior 6-DOF 3D oblique solver finished in {time.time() - t0:.2f}s.")
    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        pfile = tdir / "answer.json"
        rfile = tdir / "reward.txt"
        repfile = tdir / "report.json"
        pfile.write_text(json.dumps({"terrains": pred_terrains}, indent=2), encoding="utf-8")
        subprocess.run(
            [sys.executable, str(TASK_DIR / "tests" / "evaluate.py"), "--gt", str(TASK_DIR / "tests" / "gt.json"), "--pred", str(pfile), "--reward", str(rfile), "--report", str(repfile)],
            check=True,
        )
        reward = int(rfile.read_text().strip())
        report = json.loads(repfile.read_text())

    print(
        f"Verifier: reward={reward} | full={report['matched_terrains']}/10 | "
        f"TIR id={report['matched_tir_id']}/10 full={report['matched_tir_full']}/10 "
        f"(pos={report['max_tir_pos_err_px']}px, az={report['max_tir_az_err_deg']}d, ti={report['max_tir_tilt_err_deg']}d, ro={report['max_tir_roll_err_deg']}d, sl={report['max_tir_slant_err_m']}m) | "
        f"SWIR id={report['matched_swir_id']}/10 full={report['matched_swir_full']}/10 "
        f"(pos={report['max_swir_pos_err_px']}px, az={report['max_swir_az_err_deg']}d, ti={report['max_swir_tilt_err_deg']}d, ro={report['max_swir_roll_err_deg']}d, sl={report['max_swir_slant_err_m']}m)"
    )
    assert reward == 1, f"Blind 3D solver did not achieve reward=1: {report}"


if __name__ == "__main__":
    main()
