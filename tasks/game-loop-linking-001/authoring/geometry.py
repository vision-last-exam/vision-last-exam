"""Reconstruct the five centerlines from the original Vision Hard-Bench v4 scene."""
from __future__ import annotations

import math
from typing import List, Tuple

import numpy as np


def _has_self_intersection_fast(pts: np.ndarray, closed: bool) -> bool:
    p1 = pts if closed else pts[:-1]
    p2 = np.roll(pts, -1, axis=0) if closed else pts[1:]
    m = len(p1)
    d = p2 - p1
    denom = d[:, None, 0] * d[None, :, 1] - d[:, None, 1] * d[None, :, 0]
    diff = p1[None, :, :] - p1[:, None, :]
    safe_d = np.where(np.abs(denom) > 1e-9, denom, 1.0)
    t = (diff[:, :, 0] * d[None, :, 1] - diff[:, :, 1] * d[None, :, 0]) / safe_d
    u = (diff[:, :, 0] * d[:, None, 1] - diff[:, :, 1] * d[:, None, 0]) / safe_d
    idx = np.arange(m)
    dist_idx = np.abs(idx[:, None] - idx[None, :])
    if closed:
        dist_idx = np.minimum(dist_idx, m - dist_idx)
    valid = (np.abs(denom) > 1e-9) & (dist_idx >= 3) & (t > 0.0) & (t < 1.0) & (u > 0.0) & (u < 1.0)
    return bool(np.any(valid))


def _find_curve_crossings(curves_2d: List[np.ndarray], closed: bool) -> List[Tuple[int, float, int, float, np.ndarray, float]]:
    crossings = []
    n_c = len(curves_2d)
    for i in range(n_c):
        ci = curves_2d[i]
        p1 = ci if closed else ci[:-1]
        p2 = np.roll(ci, -1, axis=0) if closed else ci[1:]
        d1 = p2 - p1
        n1 = np.linalg.norm(d1, axis=-1)
        for j in range(i + 1, n_c):
            cj = curves_2d[j]
            p3 = cj if closed else cj[:-1]
            p4 = np.roll(cj, -1, axis=0) if closed else cj[1:]
            d2 = p4 - p3
            n2 = np.linalg.norm(d2, axis=-1)
            denom = d1[:, None, 0] * d2[None, :, 1] - d1[:, None, 1] * d2[None, :, 0]
            diff = p3[None, :, :] - p1[:, None, :]
            safe_d = np.where(np.abs(denom) > 1e-9, denom, 1.0)
            t = (diff[:, :, 0] * d2[None, :, 1] - diff[:, :, 1] * d2[None, :, 0]) / safe_d
            u = (diff[:, :, 0] * d1[:, None, 1] - diff[:, :, 1] * d1[:, None, 0]) / safe_d
            hit = (np.abs(denom) > 1e-9) & (t > 0.0) & (t < 1.0) & (u > 0.0) & (u < 1.0)
            si_arr, sj_arr = np.nonzero(hit)
            for si, sj in zip(si_arr.tolist(), sj_arr.tolist()):
                tv, uv = float(t[si, sj]), float(u[si, sj])
                pt = p1[si] + tv * d1[si]
                sin_ang = float(abs(denom[si, sj]) / (n1[si] * n2[sj] + 1e-12))
                crossings.append((i, si + tv, j, sj + uv, pt, sin_ang))
    return crossings


def _gauss_linking_number(c1: np.ndarray, c2: np.ndarray) -> float:
    r1 = 0.5 * (c1 + np.roll(c1, -1, axis=0))
    dr1 = np.roll(c1, -1, axis=0) - c1
    r2 = 0.5 * (c2 + np.roll(c2, -1, axis=0))
    dr2 = np.roll(c2, -1, axis=0) - c2
    diff = r1[:, None, :] - r2[None, :, :]
    dist3 = (np.linalg.norm(diff, axis=-1) ** 3) + 1e-12
    cross = np.cross(dr1[:, None, :], dr2[None, :, :])
    return float(np.sum(np.sum(diff * cross, axis=-1) / dist3) / (4.0 * math.pi))


def _apply_crossing_arches(curves_2d, crossings, over_choices, radius: float, closed: bool) -> List[np.ndarray]:
    y_base = radius + 0.005
    arch_h = radius * 2.55
    curves_3d = []
    for c2 in curves_2d:
        m = len(c2)
        c3 = np.zeros((m, 3), dtype=np.float32)
        c3[:, 0] = c2[:, 0]
        c3[:, 2] = c2[:, 1]
        c3[:, 1] = y_base
        curves_3d.append(c3)

    for (i, fi, j, fj, _, _), choice in zip(crossings, over_choices):
        over_c = i if choice == 0 else j
        center_f = fi if choice == 0 else fj
        m = len(curves_3d[over_c])
        idx = np.arange(m, dtype=np.float64)
        d = np.minimum(np.abs(idx - center_f), m - np.abs(idx - center_f)) if closed else np.abs(idx - center_f)
        seg_len = float(np.linalg.norm(curves_2d[over_c][1] - curves_2d[over_c][0]))
        sigma_idx = max(1.8, 0.24 / max(seg_len, 1e-4))
        bump = arch_h * np.exp(-0.5 * (d / sigma_idx) ** 2)
        curves_3d[over_c][:, 1] = np.maximum(curves_3d[over_c][:, 1], y_base + bump.astype(np.float32))

    min_sep = radius * 2.12
    for _ in range(14):
        moved = False
        for i in range(len(curves_3d)):
            for j in range(i + 1, len(curves_3d)):
                diff = curves_3d[i][:, None, :] - curves_3d[j][None, :, :]
                dist = np.linalg.norm(diff, axis=-1)
                mi, mj = divmod(int(np.argmin(dist)), len(curves_3d[j]))
                d_min = float(dist[mi, mj])
                if d_min < min_sep:
                    lift = i if curves_3d[i][mi, 1] >= curves_3d[j][mj, 1] else j
                    ck = mi if lift == i else mj
                    m = len(curves_3d[lift])
                    idx = np.arange(m, dtype=np.float64)
                    d = np.minimum(np.abs(idx - ck), m - np.abs(idx - ck)) if closed else np.abs(idx - ck)
                    curves_3d[lift][:, 1] += (((min_sep - d_min) + 0.012) * np.exp(-0.5 * (d / 2.4) ** 2)).astype(np.float32)
                    moved = True
        if not moved:
            break
    return curves_3d


def geometry():
    problem_id = "link5_01"
    seed = 10101
    rng = np.random.default_rng(seed)
    radius = 0.088
    M = 180
    ts = np.linspace(0.0, 2.0 * math.pi, M, endpoint=False)
    pair_keys = {(i, j): f"{chr(65+i)}{chr(65+j)}" for i in range(5) for j in range(i + 1, 5)}

    best = None
    best_sc = -1.0
    for _attempt in range(350):
        curves_2d = []
        base_rot = float(rng.uniform(0, 6.28))
        ok_self = True
        for k in range(5):
            ang = base_rot + k * (2.0 * math.pi / 5.0) + float(rng.uniform(-0.15, 0.15))
            cx = 0.62 * math.cos(ang) + float(rng.uniform(-0.15, 0.15))
            cz = 0.50 * math.sin(ang) + float(rng.uniform(-0.15, 0.15))
            a = float(rng.uniform(2.75, 3.20))
            b = float(rng.uniform(1.22, 1.55))
            p2 = float(rng.uniform(0, 6.28))
            p3 = float(rng.uniform(0, 6.28))
            lx = a * np.cos(ts) + 0.28 * np.cos(2.0 * ts + p2)
            lz = b * np.sin(ts) + 0.28 * np.sin(2.0 * ts + p3) + 0.12 * np.sin(3.0 * ts + p2)
            rot_k = ang + math.pi * 0.28 + float(rng.uniform(-0.20, 0.20))
            ca, sa = math.cos(rot_k), math.sin(rot_k)
            wx, wz = cx + lx * ca - lz * sa, cz + lx * sa + lz * ca
            pts = np.stack([wx, wz], axis=-1)
            if np.max(np.abs(wx)) > 4.75 or np.max(np.abs(wz)) > 3.75:
                ok_self = False
                break
            if _has_self_intersection_fast(pts, closed=True):
                ok_self = False
                break
            curves_2d.append(pts)
        if not ok_self:
            continue

        crossings = _find_curve_crossings(curves_2d, closed=True)
        n_cr = len(crossings)
        if not (30 <= n_cr <= 48):
            continue
        min_sin = min(c[5] for c in crossings)
        cr_pts = np.array([c[4] for c in crossings])
        min_sep = float((np.linalg.norm(cr_pts[:, None, :] - cr_pts[None, :, :], axis=-1) + np.eye(n_cr) * 99.0).min())
        if min_sin < 0.18 or min_sep < 0.15:
            continue
        sc = min_sep * 2.5 + min_sin
        if sc <= best_sc:
            continue

        choices = [int(rng.integers(0, 2)) for _ in range(n_cr)]
        c3d = _apply_crossing_arches(curves_2d, crossings, choices, radius, closed=True)
        got = {}
        exact_ok = True
        for (i, j), name in pair_keys.items():
            lk = _gauss_linking_number(c3d[i], c3d[j])
            if abs(lk - round(lk)) > 0.04:
                exact_ok = False
                break
            got[name] = abs(int(round(lk)))
        if exact_ok and (3 <= sum(1 for v in got.values() if v >= 1) <= 8) and max(got.values()) >= 1:
            best_sc = sc
            best = (c3d, crossings, got)

    if best is None:
        raise RuntimeError(f"Failed to synthesize 5-loop link {problem_id}")

    curves_3d, crossings, got_lk = best
    cr_pts_2d = np.array([c[4] for c in crossings])
    clasp_pts = []
    for i in range(5):
        pts2 = curves_3d[i][:, [0, 2]]
        best_idx, best_d = 0, -1.0
        for idx in range(M):
            p = pts2[idx]
            d_cr = float(np.min(np.linalg.norm(cr_pts_2d - p, axis=-1)))
            d_ot = min(float(np.min(np.linalg.norm(curves_3d[j][:, [0, 2]] - p, axis=-1))) for j in range(5) if j != i)
            sc = min(d_cr, d_ot)
            if sc > best_d:
                best_d, best_idx = sc, idx
        clasp_pts.append(curves_3d[i][best_idx])

    return curves_3d, clasp_pts, radius, got_lk
