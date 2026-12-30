#!/usr/bin/env python3
"""Blind physics-based reference oracle for med-thorax-plane-bundle-001.

Reads ONLY /workspace/slice_01.png .. slice_16.png (zero GT, zero volumes):
1. Assigns exactly 4 slices to each of the 4 declared clinical CT windows via
   balanced optimal assignment on FOV intensity percentiles.
2. Maps each of the 96 cross-window pairs onto their exact common clamped
   Hounsfield interval [max(lo_i, lo_j), min(hi_i, hi_j)], proposes candidate
   1D intersection chords using vectorized shifted Radon correlation/RMSE at
   coarse scale (sigma=1.6 px, dtheta=2.5 deg, drho=2.5 px, peak RSS < 300 MB),
   and refines top proposals with 3-stage multiscale Nelder-Mead
   (sigma 1.6 -> 0.7 -> 0.0 px).
3. Enforces exact 3D tetrahedral closure (2D/3D triple-vertex shift agreement,
   dual-plane Gauss-Lagrange spherical-trig dihedral consistency, and rank-3
   Gram feasibility) across all 256 cross-window quadruples to recover the
   unique disjoint 4-bundle partition and emit /workspace/answer.json.
"""

from __future__ import annotations

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, permutations
from pathlib import Path

import numpy as np
import scipy.ndimage as ndi
from PIL import Image
from scipy.optimize import linear_sum_assignment, minimize

WINDOWS: list[tuple[str, float, float]] = [
    ("soft", -160.0, 240.0),
    ("med", -400.0, 600.0),
    ("bone", -300.0, 1100.0),
    ("lung", -1000.0, 400.0),
]
WIN_BOUNDS = {name: (lo, hi) for name, lo, hi in WINDOWS}
FOV_R = 108.0


def load_slices(ws: Path) -> tuple[list[str], list[np.ndarray]]:
    names = sorted(p.name for p in ws.glob("slice_*.png"))
    if len(names) != 16:
        raise RuntimeError(f"Expected 16 slice_*.png files in {ws}, found {len(names)}")
    imgs = [np.asarray(Image.open(ws / nm).convert("L"), dtype=np.float32) for nm in names]
    return names, imgs


def assign_windows(imgs: list[np.ndarray]) -> list[str]:
    n = imgs[0].shape[0]
    half = (n - 1) / 2.0
    g = np.linspace(-half, half, n)
    uu, vv = np.meshgrid(g, g, indexing="xy")
    fov = (uu**2 + vv**2) <= (FOV_R - 1.0) ** 2

    feats = []
    for im in imgs:
        px = im[fov]
        nz = px[px > 5]
        p90 = float(np.percentile(px, 90))
        med_nz = float(np.median(nz)) if nz.size else 0.0
        f255 = float((px >= 254).mean())
        feats.append((p90, med_nz, f255))

    cost = np.zeros((16, 16), dtype=np.float64)
    targets = {
        "soft": (180.0, 134.0, 0.025),
        "med": (136.0, 115.0, 0.004),
        "bone": (80.0, 64.0, 0.0005),
        "lung": (206.0, 185.0, 0.008),
    }
    for i, (p90, med_nz, f255) in enumerate(feats):
        for w_idx, (wname, _, _) in enumerate(WINDOWS):
            tp90, tmed, tf = targets[wname]
            c = ((p90 - tp90) / 25.0) ** 2 + ((med_nz - tmed) / 25.0) ** 2 + ((f255 - tf) / 0.012) ** 2
            for s in range(4):
                cost[i, w_idx * 4 + s] = c
    _, col_ind = linear_sum_assignment(cost)
    return [WINDOWS[col // 4][0] for col in col_ind]


def to_common_hu(im: np.ndarray, lo: float, hi: float, c_lo: float, c_hi: float) -> np.ndarray:
    hu = (im / 255.0) * (hi - lo) + lo
    return np.clip((hu - c_lo) / (c_hi - c_lo), 0.0, 1.0).astype(np.float32)


def refine_chord(
    f0: np.ndarray,
    f1: np.ndarray,
    m0: np.ndarray,
    m1: np.ndarray,
    g0: np.ndarray,
    g1: np.ndarray,
    th0: float,
    r0: float,
    th1: float,
    r1: float,
    sh_px: float,
    rev: bool,
    half: float,
) -> tuple[float, float, float, float, float, float, float, bool]:
    n_s = 192
    ss = np.linspace(-FOV_R + 2.0, FOV_R - 2.0, n_s)
    sgn = -1.0 if rev else 1.0
    max_r2 = (FOV_R - 2.0) ** 2

    def make_obj(a_img: np.ndarray, b_img: np.ndarray):
        def obj(params: np.ndarray) -> float:
            a0, p0, a1, p1, sh = params
            if abs(p0) > 65.0 or abs(p1) > 65.0 or abs(sh) > 45.0:
                return 1.0
            c0, s0 = np.cos(np.radians(a0)), np.sin(np.radians(a0))
            c1, s1 = np.cos(np.radians(a1)), np.sin(np.radians(a1))
            x0 = p0 * c0 - ss * s0 + half
            y0 = p0 * s0 + ss * c0 + half
            ss1 = sgn * (ss - sh)
            x1 = p1 * c1 - ss1 * s1 + half
            y1 = p1 * s1 + ss1 * c1 + half
            ok = (((x0 - half) ** 2 + (y0 - half) ** 2) <= max_r2) & (((x1 - half) ** 2 + (y1 - half) ** 2) <= max_r2)
            if ok.sum() < 135:
                return 1.0
            v0 = ndi.map_coordinates(a_img, [y0[ok], x0[ok]], order=1, mode="constant", cval=0.0)
            v1 = ndi.map_coordinates(b_img, [y1[ok], x1[ok]], order=1, mode="constant", cval=0.0)
            if float(v0.std()) < 0.08 or float(v1.std()) < 0.08:
                return 1.0
            return float(np.sqrt(np.mean((v0 - v1) ** 2)))

        return obj

    r1_opt = minimize(
        make_obj(g0, g1),
        np.array([th0, r0, th1, r1, sh_px], dtype=np.float64),
        method="Nelder-Mead",
        options={"xatol": 0.15, "fatol": 5e-4, "maxiter": 140},
    )
    r2_opt = minimize(
        make_obj(m0, m1),
        r1_opt.x,
        method="Nelder-Mead",
        options={"xatol": 0.08, "fatol": 2e-4, "maxiter": 140},
    )
    res = minimize(
        make_obj(f0, f1),
        r2_opt.x,
        method="Nelder-Mead",
        options={"xatol": 0.03, "fatol": 1e-4, "maxiter": 220},
    )
    a0, p0, a1, p1, sh = [float(x) for x in res.x]
    a0 = a0 % 360.0
    if a0 >= 180.0:
        a0 -= 180.0
        p0 = -p0
        rev = not rev
        sh = -sh
    a1 = a1 % 360.0
    if a1 >= 180.0:
        a1 -= 180.0
        p1 = -p1
        rev = not rev

    sgn = -1.0 if rev else 1.0
    c0, s0 = np.cos(np.radians(a0)), np.sin(np.radians(a0))
    c1, s1 = np.cos(np.radians(a1)), np.sin(np.radians(a1))
    x0 = p0 * c0 - ss * s0 + half
    y0 = p0 * s0 + ss * c0 + half
    ss1 = sgn * (ss - sh)
    x1 = p1 * c1 - ss1 * s1 + half
    y1 = p1 * s1 + ss1 * c1 + half
    ok = (((x0 - half) ** 2 + (y0 - half) ** 2) <= max_r2) & (((x1 - half) ** 2 + (y1 - half) ** 2) <= max_r2)
    v0 = ndi.map_coordinates(f0, [y0[ok], x0[ok]], order=1, mode="constant", cval=0.0)
    v1 = ndi.map_coordinates(f1, [y1[ok], x1[ok]], order=1, mode="constant", cval=0.0)
    rmse = float(np.sqrt(np.mean((v0 - v1) ** 2))) if ok.sum() >= 135 else 1.0
    denom = float(np.sqrt(max(float(v0.std()) * float(v1.std()), 1e-6)))
    nrmse = rmse / denom
    return rmse, nrmse, a0, p0, a1, p1, sh, rev


def find_pair_candidates(
    im0: np.ndarray,
    im1: np.ndarray,
    w0: str,
    w1: str,
    topk_refine: int = 84,
    keep_top: int = 12,
) -> list[dict]:
    lo0, hi0 = WIN_BOUNDS[w0]
    lo1, hi1 = WIN_BOUNDS[w1]
    c_lo, c_hi = max(lo0, lo1), min(hi0, hi1)
    f0 = to_common_hu(im0, lo0, hi0, c_lo, c_hi)
    f1 = to_common_hu(im1, lo1, hi1, c_lo, c_hi)
    n = f0.shape[0]
    half = (n - 1) / 2.0

    m0 = ndi.gaussian_filter(f0, 0.7)
    m1 = ndi.gaussian_filter(f1, 0.7)
    g0 = ndi.gaussian_filter(f0, 1.6)
    g1 = ndi.gaussian_filter(f1, 1.6)

    thetas = np.arange(0.0, 180.0, 2.5)
    rhos = np.arange(-45.0, 45.1, 2.5)
    n_s = 64
    ss = np.linspace(-FOV_R + 4.0, FOV_R - 4.0, n_s)
    step_px = (2.0 * (FOV_R - 4.0)) / (n_s - 1)
    max_r2 = (FOV_R - 4.0) ** 2

    def build(f: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        lines = np.empty((len(thetas) * len(rhos), n_s), dtype=np.float32)
        masks = np.empty_like(lines)
        idx = 0
        for th in thetas:
            ct, st = np.cos(np.radians(th)), np.sin(np.radians(th))
            xs = rhos[:, None] * ct - ss[None, :] * st + half
            ys = rhos[:, None] * st + ss[None, :] * ct + half
            ok = ((xs - half) ** 2 + (ys - half) ** 2) <= max_r2
            lines[idx : idx + len(rhos)] = ndi.map_coordinates(f, [ys, xs], order=1, mode="constant", cval=0.0)
            masks[idx : idx + len(rhos)] = ok.astype(np.float32)
            idx += len(rhos)
        cnt = masks.sum(axis=1)
        mu = (lines * masks).sum(axis=1) / np.maximum(cnt, 1.0)
        sd = np.sqrt(((lines - mu[:, None]) ** 2 * masks).sum(axis=1) / np.maximum(cnt, 1.0))
        keep = np.where((cnt >= int(0.72 * n_s)) & (sd >= 0.08))[0]
        return lines[keep], masks[keep], keep

    a_all, ma_all, i0 = build(g0)
    b_all, mb_all, i1 = build(g1)
    max_sh = int(np.ceil(32.0 / step_px))
    min_ov = float(int(0.66 * n_s))

    raw_nrmse: list[tuple[float, float, float, float, float, float, float, bool]] = []
    raw_rmse: list[tuple[float, float, float, float, float, float, float, bool]] = []
    for rev in (False, True):
        br_all = b_all[:, ::-1] if rev else b_all
        mbr_all = mb_all[:, ::-1] if rev else mb_all
        for sh in range(-max_sh, max_sh + 1):
            if sh >= 0:
                a, ma, b, mb = a_all[:, sh:], ma_all[:, sh:], br_all[:, : n_s - sh], mbr_all[:, : n_s - sh]
            else:
                a, ma, b, mb = a_all[:, : n_s + sh], ma_all[:, : n_s + sh], br_all[:, -sh:], mbr_all[:, -sh:]
            n_ov = ma @ mb.T
            a1, a2 = a * ma, (a * a) * ma
            b1, b2 = b * mb, (b * b) * mb
            sa2 = a2 @ mb.T
            sb2 = ma @ b2.T
            sab = a1 @ b1.T
            sa = a1 @ mb.T
            sb = ma @ b1.T
            den = np.maximum(n_ov, 1.0)
            va = np.maximum(sa2 / den - (sa / den) ** 2, 0.0)
            vb = np.maximum(sb2 / den - (sb / den) ** 2, 0.0)
            mse = np.maximum((sa2 + sb2 - 2.0 * sab) / den, 0.0)
            rmse = np.sqrt(mse)
            # Rank by both RMSE and 1 - Pearson r (via MSE / (va + vb)).
            corr_err = mse / np.maximum(va + vb, 1e-4)
            valid = (n_ov >= min_ov) & (va >= 0.008) & (vb >= 0.008) & (rmse <= 0.11)
            if not np.any(valid):
                continue

            for arr, bucket in ((corr_err, raw_nrmse), (rmse, raw_rmse)):
                sc = np.where(valid, arr, 1e9).ravel()
                k_take = min(20, sc.size)
                top_idx = np.argpartition(sc, k_take)[:k_take]
                for idx in top_idx:
                    val = float(sc[idx])
                    if val < 1.0:
                        ia, ib = divmod(int(idx), corr_err.shape[1])
                        oa, ob = int(i0[ia]), int(i1[ib])
                        bucket.append((
                            float(corr_err.ravel()[idx]),
                            float(rmse.ravel()[idx]),
                            float(thetas[oa // len(rhos)]),
                            float(rhos[oa % len(rhos)]),
                            float(thetas[ob // len(rhos)]),
                            float(rhos[ob % len(rhos)]),
                            float(sh * step_px),
                            rev,
                        ))

    raw_nrmse.sort(key=lambda x: x[0])
    raw_rmse.sort(key=lambda x: x[1])
    chosen: list[tuple] = []
    for k in range(max(len(raw_nrmse), len(raw_rmse))):
        for bucket in (raw_nrmse, raw_rmse):
            if k >= len(bucket):
                continue
            c = bucket[k]
            if all(
                not (
                    abs((c[2] - p[2] + 90.0) % 180.0 - 90.0) < 6.0
                    and abs((c[4] - p[4] + 90.0) % 180.0 - 90.0) < 6.0
                    and abs(c[3] - p[3]) < 6.0
                    and abs(c[5] - p[5]) < 6.0
                )
                for p in chosen
            ):
                chosen.append(c)
            if len(chosen) >= topk_refine:
                break
        if len(chosen) >= topk_refine:
            break

    refined: list[dict] = []
    for c in chosen:
        rmse, nrmse, a0, p0, a1, p1, sh, rev = refine_chord(
            f0, f1, m0, m1, g0, g1, c[2], c[3], c[4], c[5], c[6], c[7], half
        )
        if rmse > 0.045:
            continue
        if any(
            abs((a0 - r["a0"] + 90.0) % 180.0 - 90.0) < 3.5
            and abs((a1 - r["a1"] + 90.0) % 180.0 - 90.0) < 3.5
            and abs(p0 - r["p0"]) < 3.5
            and abs(p1 - r["p1"]) < 3.5
            for r in refined
        ):
            continue
        refined.append({
            "rmse": rmse,
            "nrmse": nrmse,
            "a0": a0,
            "p0": p0,
            "a1": a1,
            "p1": p1,
            "sh": sh,
            "rev": rev,
        })
    refined.sort(key=lambda r: (r["rmse"], r["nrmse"]))
    by_nr = sorted(refined, key=lambda r: r["nrmse"])
    merged: list[dict] = []
    for k in range(len(refined)):
        for src in (refined, by_nr):
            cand = src[k]
            if cand not in merged:
                merged.append(cand)
            if len(merged) >= keep_top:
                break
        if len(merged) >= keep_top:
            break
    return merged


def chord_frame(a_deg: float, rho: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    th = np.radians(a_deg)
    n2 = np.array([np.cos(th), np.sin(th)], dtype=np.float64)
    d2 = np.array([-np.sin(th), np.cos(th)], dtype=np.float64)
    return rho * n2, d2, n2


def score_tetrahedron(
    quad: tuple[int, int, int, int],
    edge_cands: dict[tuple[int, int], list[dict]],
) -> tuple[float, list[float]] | None:
    q = tuple(sorted(quad))
    pairs = list(combinations(range(4), 2))
    lists = [edge_cands[(q[a], q[b])] for a, b in pairs]
    if any(len(lst) == 0 for lst in lists):
        return None

    def get_line(cand: dict, u_idx: int, v_idx: int):
        _, d0, n0 = chord_frame(cand["a0"], cand["p0"])
        _, d1, n1 = chord_frame(cand["a1"], cand["p1"])
        sgn = -1.0 if cand["rev"] else 1.0
        if q[u_idx] < q[v_idx]:
            return (d0, n0, cand["p0"], 0.0, 1.0), (d1, n1, cand["p1"], cand["sh"], sgn)
        return (d1, n1, cand["p1"], cand["sh"], sgn), (d0, n0, cand["p0"], 0.0, 1.0)

    def intersect_2d(l1, l2):
        d1, n1, r1, sh1, sg1 = l1
        d2, n2, r2, sh2, sg2 = l2
        den1 = sg1 * float(np.dot(d1, n2))
        den2 = sg2 * float(np.dot(d2, n1))
        if abs(den1) < 0.20 or abs(den2) < 0.20:
            return None
        s1 = sh1 + (r2 - r1 * float(np.dot(n1, n2))) / den1
        s2 = sh2 + (r1 - r2 * float(np.dot(n2, n1))) / den2
        return s1, s2

    def pair_dot(e1_x, e2_x, e1_y, e2_y, e1_z, e2_z) -> float:
        s1 = float(e1_x[0] * e2_x[1] - e1_x[1] * e2_x[0])
        s2 = float(e1_y[0] * e2_y[1] - e1_y[1] * e2_y[0])
        c1 = float(np.dot(e1_x, e2_x))
        c2 = float(np.dot(e1_y, e2_y))
        c3 = float(np.dot(e1_z, e2_z))
        return (c3 - c1 * c2) / (s1 * s2)

    def tri_residual(c_ij, c_ik, c_jk, a: int, b: int, c: int):
        la_ab, lb_ab = get_line(c_ij, a, b)
        la_ac, lc_ac = get_line(c_ik, a, c)
        lb_bc, lc_bc = get_line(c_jk, b, c)
        r_a = intersect_2d(la_ab, la_ac)
        r_b = intersect_2d(lb_ab, lb_bc)
        r_c = intersect_2d(lc_ac, lc_bc)
        if r_a is None or r_b is None or r_c is None:
            return None
        res_px = max(abs(r_a[0] - r_b[0]), abs(r_a[1] - r_c[0]), abs(r_b[1] - r_c[1]))
        if res_px > 6.0:
            return None
        eab_a, eac_a = la_ab[4] * la_ab[0], la_ac[4] * la_ac[0]
        eab_b, ebc_b = lb_ab[4] * lb_ab[0], lb_bc[4] * lb_bc[0]
        eac_c, ebc_c = lc_ac[4] * lc_ac[0], lc_bc[4] * lc_bc[0]
        sa = float(eab_a[0] * eac_a[1] - eab_a[1] * eac_a[0])
        sb = float(eab_b[0] * ebc_b[1] - eab_b[1] * ebc_b[0])
        sc = float(eac_c[0] * ebc_c[1] - eac_c[1] * ebc_c[0])
        if min(abs(sa), abs(sb), abs(sc)) < 0.25:
            return None
        d_ab = pair_dot(eab_a, eac_a, eab_b, ebc_b, eac_c, ebc_c)
        d_ac = pair_dot(eac_a, eab_a, eac_c, ebc_c, eab_b, ebc_b)
        d_bc = pair_dot(ebc_b, eab_b, ebc_c, eac_c, eab_a, eac_a)
        if max(abs(d_ab), abs(d_ac), abs(d_bc)) > 1.06:
            return None
        return res_px, d_ab, d_ac, d_bc

    tri_012 = []
    for c01 in lists[0]:
        for c02 in lists[1]:
            for c12 in lists[3]:
                tr = tri_residual(c01, c02, c12, 0, 1, 2)
                if tr is not None:
                    tri_012.append((tr, c01, c02, c12))
    if not tri_012:
        return None

    best_score = 1e9
    best_diheds = None
    for tr012, c01, c02, c12 in tri_012:
        res0, d01_a, d02_a, d12_a = tr012
        for c03 in lists[2]:
            for c13 in lists[4]:
                tr013 = tri_residual(c01, c03, c13, 0, 1, 3)
                if tr013 is None:
                    continue
                res1, d01_b, d03_a, d13_a = tr013
                if abs(
                    np.degrees(np.arccos(np.clip(d01_a, -1.0, 1.0)))
                    - np.degrees(np.arccos(np.clip(d01_b, -1.0, 1.0)))
                ) > 5.0:
                    continue
                for c23 in lists[5]:
                    tr023 = tri_residual(c02, c03, c23, 0, 2, 3)
                    if tr023 is None:
                        continue
                    tr123 = tri_residual(c12, c13, c23, 1, 2, 3)
                    if tr123 is None:
                        continue
                    res2, d02_b, d03_b, d23_a = tr023
                    res3, d12_b, d13_b, d23_b = tr123
                    pairs_d = [
                        (d01_a, d01_b),
                        (d02_a, d02_b),
                        (d03_a, d03_b),
                        (d12_a, d12_b),
                        (d13_a, d13_b),
                        (d23_a, d23_b),
                    ]
                    ang_diffs = [
                        abs(np.degrees(np.arccos(np.clip(da, -1.0, 1.0))) - np.degrees(np.arccos(np.clip(db, -1.0, 1.0))))
                        for da, db in pairs_d
                    ]
                    if max(ang_diffs) > 5.0:
                        continue
                    dots = [0.5 * (da + db) for da, db in pairs_d]
                    g_mat = np.eye(4)
                    for idx_e, (ia, ib) in enumerate(pairs):
                        g_mat[ia, ib] = g_mat[ib, ia] = np.clip(dots[idx_e], -1.0, 1.0)
                    eigs = np.linalg.eigvalsh(g_mat)
                    if abs(eigs[0]) > 0.08:
                        continue
                    mean_rmse = float(np.mean([c["rmse"] for c in (c01, c02, c03, c12, c13, c23)]))
                    max_res_px = max(res0, res1, res2, res3)
                    sc = mean_rmse * 100.0 + max_res_px * 0.5 + max(ang_diffs) * 0.5 + abs(eigs[0]) * 20.0
                    if sc < best_score:
                        best_score = sc
                        best_diheds = [float(np.degrees(np.arccos(np.clip(x, -1.0, 1.0)))) for x in dots]
    if best_diheds is None:
        return None
    return best_score, best_diheds



def predict_missing_edge_from_tri_pair(
    c_ab: dict,
    c_ac: dict,
    c_bc: dict,
    c_ad: dict,
    c_bd: dict,
    local_order: tuple[int, int, int, int],
    q: tuple[int, int, int, int],
    im_c: np.ndarray,
    im_d: np.ndarray,
    w_c: str,
    w_d: str,
) -> tuple[float, list[float], dict[str, float]] | None:
    """Given 5 matched chords (ab, ac, bc, ad, bd), solve the exact 3D pose of
    all 4 planes (up to global SO(3)), predict the exact 6th chord (c, d) in
    closed form, verify it directly on (im_c, im_d) common-HU pixels, and return
    (score, diheds_in_sorted_q_order, c_cd_dict).
    """
    a, b, c, d = local_order

    def get_dir_pt(cand: dict, u_loc: int, v_loc: int):
        _, d0, n0 = chord_frame(cand["a0"], cand["p0"])
        _, d1, n1 = chord_frame(cand["a1"], cand["p1"])
        sg = -1.0 if cand["rev"] else 1.0
        if q[u_loc] < q[v_loc]:
            return (d0, n0, cand["p0"], 0.0, 1.0), (d1, n1, cand["p1"], cand["sh"], sg)
        return (d1, n1, cand["p1"], cand["sh"], sg), (d0, n0, cand["p0"], 0.0, 1.0)

    def inter(l1, l2):
        d1, n1, r1, sh1, sg1 = l1
        d2, n2, r2, sh2, sg2 = l2
        den1 = sg1 * float(np.dot(d1, n2))
        den2 = sg2 * float(np.dot(d2, n1))
        if abs(den1) < 0.20 or abs(den2) < 0.20:
            return None
        s1 = sh1 + (r2 - r1 * float(np.dot(n1, n2))) / den1
        s2 = sh2 + (r1 - r2 * float(np.dot(n2, n1))) / den2
        return s1, s2

    def pair_dot(e1_x, e2_x, e1_y, e2_y, e1_z, e2_z) -> float:
        s1 = float(e1_x[0] * e2_x[1] - e1_x[1] * e2_x[0])
        s2 = float(e1_y[0] * e2_y[1] - e1_y[1] * e2_y[0])
        c1 = float(np.dot(e1_x, e2_x))
        c2 = float(np.dot(e1_y, e2_y))
        c3 = float(np.dot(e1_z, e2_z))
        return (c3 - c1 * c2) / (s1 * s2)

    def check_tri(cand_12, cand_13, cand_23, u1: int, u2: int, u3: int):
        l1_12, l2_12 = get_dir_pt(cand_12, u1, u2)
        l1_13, l3_13 = get_dir_pt(cand_13, u1, u3)
        l2_23, l3_23 = get_dir_pt(cand_23, u2, u3)
        r1, r2, r3 = inter(l1_12, l1_13), inter(l2_12, l2_23), inter(l3_13, l3_23)
        if r1 is None or r2 is None or r3 is None:
            return None
        res_px = max(abs(r1[0] - r2[0]), abs(r1[1] - r3[0]), abs(r2[1] - r3[1]))
        if res_px > 5.0:
            return None
        e12_1, e13_1 = l1_12[4] * l1_12[0], l1_13[4] * l1_13[0]
        e12_2, e23_2 = l2_12[4] * l2_12[0], l2_23[4] * l2_23[0]
        e13_3, e23_3 = l3_13[4] * l3_13[0], l3_23[4] * l3_23[0]
        if min(
            abs(float(e12_1[0] * e13_1[1] - e12_1[1] * e13_1[0])),
            abs(float(e12_2[0] * e23_2[1] - e12_2[1] * e23_2[0])),
            abs(float(e13_3[0] * e23_3[1] - e13_3[1] * e23_3[0])),
        ) < 0.25:
            return None
        d12 = pair_dot(e12_1, e13_1, e12_2, e23_2, e13_3, e23_3)
        d13 = pair_dot(e13_1, e12_1, e13_3, e23_3, e12_2, e23_2)
        d23 = pair_dot(e23_2, e12_2, e23_3, e13_3, e12_1, e13_1)
        if max(abs(d12), abs(d13), abs(d23)) > 1.05:
            return None
        # Compute 2D vertex point on plane u1, u2, u3
        p_u1 = l1_12[2] * l1_12[1] + l1_12[4] * (r1[0] - l1_12[3]) * l1_12[0]
        p_u2 = l2_12[2] * l2_12[1] + l2_12[4] * (r2[0] - l2_12[3]) * l2_12[0]
        p_u3 = l3_13[2] * l3_13[1] + l3_13[4] * (r3[0] - l3_13[3]) * l3_13[0]
        return res_px, d12, d13, d23, e12_1, e13_1, e23_2, e13_3, e23_3, p_u1, p_u2, p_u3

    t1 = check_tri(c_ab, c_ac, c_bc, a, b, c)
    if t1 is None:
        return None
    t2 = check_tri(c_ab, c_ad, c_bd, a, b, d)
    if t2 is None:
        return None
    ang_ab_1 = float(np.degrees(np.arccos(np.clip(t1[1], -1.0, 1.0))))
    ang_ab_2 = float(np.degrees(np.arccos(np.clip(t2[1], -1.0, 1.0))))
    if abs(ang_ab_1 - ang_ab_2) > 4.0:
        return None

    # Embed planes (a, b, c, d) in 3D with plane a = xy-plane (n_a = +z, p_abc = origin).
    cos_ab = float(np.clip(0.5 * (t1[1] + t2[1]), -1.0, 1.0))
    sin_ab = float(np.sqrt(max(1.0 - cos_ab * cos_ab, 0.0)))
    # Frame for plane a: u_a = (1,0,0), v_a = (0,1,0), n_a = (0,0,1), origin = -p_abc
    e_ab_a, e_ac_a = t1[4], t1[5]
    e_ad_a = t2[5]
    # Re-extract cleanly from check_tri return tuples:
    la_ab, lb_ab = get_dir_pt(c_ab, a, b)
    la_ac, lc_ac = get_dir_pt(c_ac, a, c)
    lb_bc, lc_bc = get_dir_pt(c_bc, b, c)
    la_ad, ld_ad = get_dir_pt(c_ad, a, d)
    lb_bd, ld_bd = get_dir_pt(c_bd, b, d)

    def embed_plane_from_frame(d2_line: np.ndarray, p2_ref: np.ndarray, d3_line: np.ndarray, p3_ref: np.ndarray, n3: np.ndarray):
        # Find SO(2) orthonormal frame (u3, v3) inside plane perpendicular to n3 so that
        # d2_line[0]*u3 + d2_line[1]*v3 == d3_line
        # and u3 x v3 == n3!
        w3 = np.cross(n3, d3_line)
        # d2_line = (cx, cy) => u3 = cx*d3 - cy*w3, v3 = cy*d3 + cx*w3
        cx, cy = float(d2_line[0]), float(d2_line[1])
        u3 = cx * d3_line - cy * w3
        v3 = cy * d3_line + cx * w3
        origin3 = p3_ref - (float(p2_ref[0]) * u3 + float(p2_ref[1]) * v3)
        return u3, v3, n3, origin3

    u_a = np.array([1.0, 0.0, 0.0])
    v_a = np.array([0.0, 1.0, 0.0])
    n_a = np.array([0.0, 0.0, 1.0])
    o_a = np.zeros(3)

    d3_ab = np.array([e_ab_a[0], e_ab_a[1], 0.0])
    p3_abc = np.array([t1[9][0], t1[9][1], 0.0])
    p3_abd = np.array([t2[9][0], t2[9][1], 0.0])

    # Sign of (d3_ab x n_a) . n_b follows (e_ab_a x e_ac_a) vs (e_ab_b x e_bc_b):
    # n_a x n_b is parallel to d3_ab; specifically:
    #   n_b = cos_ab * n_a + sgn_b * sin_ab * (n_a x d3_ab)
    # Check: n_a x n_b = sgn_b * sin_ab * (n_a x (n_a x d3_ab)) = -sgn_b * sin_ab * d3_ab!
    # Wait: verify with e_ab = (n_a x n_b) / |n_a x n_b| = +d3_ab => n_a x n_b = +sin_ab * d3_ab
    # Cross with d3_ab: Wait, pick both signs? No, direct formula using a vector perpendicular to d3_ab:
    perp_ab = np.cross(n_a, d3_ab)  # lies in plane a, perp to d3_ab
    # Check both +sin_ab and -sin_ab against exact t1[1] and t1[2] and t1[3] (only 1 sign satisfies all 3!)
    best_embed = None
    best_gerr = 1e9
    for sb in (1.0, -1.0):
        n_b = cos_ab * n_a + sb * sin_ab * perp_ab
        n_b /= np.linalg.norm(n_b)
        e_ab_b_dir = lb_ab[4] * lb_ab[0]
        u_b, v_b, n_b, o_b = embed_plane_from_frame(e_ab_b_dir, t1[10], d3_ab, p3_abc, n_b)
        # Verify p3_abd agrees with t2[10] in plane b
        p_abd_check = o_b + t2[10][0] * u_b + t2[10][1] * v_b
        err_abd = float(np.linalg.norm(p_abd_check - p3_abd))
        if err_abd > 6.0:
            continue
        # Embed plane c using (e_ac in a, e_ac in c) and (e_bc in b, e_bc in c)!
        d3_ac = e_ac_a[0] * u_a + e_ac_a[1] * v_a
        e_bc_b_dir = lb_bc[4] * lb_bc[0]
        d3_bc = e_bc_b_dir[0] * u_b + e_bc_b_dir[1] * v_b
        n_c = np.cross(d3_ac, d3_bc)
        if np.linalg.norm(n_c) < 0.20:
            continue
        n_c /= np.linalg.norm(n_c)
        # Fix sign of n_c using oriented 2D cross product in plane c: (e_ac_c x e_bc_c)_z > 0 <=> (d3_ac x d3_bc).n_c > 0
        e_ac_c_dir = lc_ac[4] * lc_ac[0]
        e_bc_c_dir = lc_bc[4] * lc_bc[0]
        if (e_ac_c_dir[0] * e_bc_c_dir[1] - e_ac_c_dir[1] * e_bc_c_dir[0]) < 0.0:
            n_c = -n_c
        u_c, v_c, n_c, o_c = embed_plane_from_frame(e_ac_c_dir, t1[11], d3_ac, p3_abc, n_c)
        # Verify consistency of n_a.n_c, n_b.n_c with t1[2], t1[3]
        gerr = max(abs(float(np.dot(n_a, n_c)) - t1[2]), abs(float(np.dot(n_b, n_c)) - t1[3]))
        # Embed plane d identically using (d3_ad, d3_bd)!
        d3_ad = e_ad_a[0] * u_a + e_ad_a[1] * v_a
        e_bd_b_dir = lb_bd[4] * lb_bd[0]
        d3_bd = e_bd_b_dir[0] * u_b + e_bd_b_dir[1] * v_b
        n_d = np.cross(d3_ad, d3_bd)
        if np.linalg.norm(n_d) < 0.20:
            continue
        n_d /= np.linalg.norm(n_d)
        e_ad_d_dir = ld_ad[4] * ld_ad[0]
        e_bd_d_dir = ld_bd[4] * ld_bd[0]
        if (e_ad_d_dir[0] * e_bd_d_dir[1] - e_ad_d_dir[1] * e_bd_d_dir[0]) < 0.0:
            n_d = -n_d
        u_d, v_d, n_d, o_d = embed_plane_from_frame(e_ad_d_dir, t2[11], d3_ad, p3_abd, n_d)
        gerr = max(gerr, abs(float(np.dot(n_a, n_d)) - t2[2]), abs(float(np.dot(n_b, n_d)) - t2[3]))
        if gerr < best_gerr:
            best_gerr = gerr
            best_embed = {
                a: (u_a, v_a, n_a, o_a),
                b: (u_b, v_b, n_b, o_b),
                c: (u_c, v_c, n_c, o_c),
                d: (u_d, v_d, n_d, o_d),
            }

    if best_embed is None or best_gerr > 0.08:
        return None

    uc, vc, nc, oc = best_embed[c]
    ud, vd, nd, od = best_embed[d]
    ang_cd = float(np.degrees(np.arccos(np.clip(float(np.dot(nc, nd)), -1.0, 1.0))))
    if ang_cd < 15.0 or ang_cd > 165.0:
        return None

    # Predict exact intersection line (c, d) directly in 2D image coordinates!
    d3_cd = np.cross(nc, nd)
    d3_cd /= np.linalg.norm(d3_cd)
    p0_cd = np.linalg.solve(np.vstack([nc, nd, d3_cd]), [float(np.dot(nc, oc)), float(np.dot(nd, od)), float(np.dot(d3_cd, 0.5 * (oc + od)))])

    def to_line_par(o_p, u_p, v_p):
        p2 = np.array([float(np.dot(p0_cd - o_p, u_p)), float(np.dot(p0_cd - o_p, v_p))])
        d2 = np.array([float(np.dot(d3_cd, u_p)), float(np.dot(d3_cd, v_p))])
        d2 /= np.linalg.norm(d2)
        n2 = np.array([-d2[1], d2[0]])
        rho = float(np.dot(p2, n2))
        ang = float(np.degrees(np.arctan2(n2[1], n2[0])) % 360.0)
        sg = 1.0
        if ang >= 180.0:
            ang -= 180.0
            rho = -rho
            sg = -1.0
        _, d_loc, _ = chord_frame(ang, rho)
        return ang, rho, float(np.dot(p2, d_loc)), sg

    ac, rc, sc_p, gc = to_line_par(oc, uc, vc)
    ad, rd, sd_p, gd = to_line_par(od, ud, vd)
    rs = gc * gd
    sh_cd = sc_p - rs * sd_p
    rev_cd = rs < 0

    # Verify predicted chord DIRECTLY on (im_c, im_d) pixels!
    lo0, hi0 = WIN_BOUNDS[w_c]
    lo1, hi1 = WIN_BOUNDS[w_d]
    c_lo, c_hi = max(lo0, lo1), min(hi0, hi1)
    f0 = to_common_hu(im_c, lo0, hi0, c_lo, c_hi)
    f1 = to_common_hu(im_d, lo1, hi1, c_lo, c_hi)
    m0, m1 = ndi.gaussian_filter(f0, 0.7), ndi.gaussian_filter(f1, 0.7)
    g0, g1 = ndi.gaussian_filter(f0, 1.4), ndi.gaussian_filter(f1, 1.4)
    half = (f0.shape[0] - 1) / 2.0
    rmse, nrmse, *_ = refine_chord(f0, f1, m0, m1, g0, g1, ac, rc, ad, rd, sh_cd, rev_cd, half)
    if rmse > 0.032 or nrmse > 0.14:
        return None

    # Compute exact 6 dihedral angles in sorted local index order (0..3)
    dots = []
    for ia, ib in combinations(range(4), 2):
        dots.append(float(np.dot(best_embed[ia][2], best_embed[ib][2])))
    diheds = [float(np.degrees(np.arccos(np.clip(x, -1.0, 1.0)))) for x in dots]
    mean_rmse = float(np.mean([c_ab["rmse"], c_ac["rmse"], c_bc["rmse"], c_ad["rmse"], c_bd["rmse"], rmse]))
    sc_val = mean_rmse * 100.0 + max(t1[0], t2[0]) * 0.5 + best_gerr * 20.0
    return sc_val, diheds, {"rmse": rmse, "nrmse": nrmse, "gerr": best_gerr}



def complete_quad_from_5_edges(
    q: tuple[int, int, int, int],
    edge_cands: dict[tuple[int, int], list[dict]],
    imgs: list[np.ndarray],
    wins: list[str],
) -> tuple[float, list[float]] | None:
    """Fast pruned 5->6 tetrahedral completion across all 6 missing-edge choices."""
    def ec_get(u: int, v: int) -> list[dict]:
        uu, vv = (u, v) if q[u] < q[v] else (v, u)
        return edge_cands[(q[uu], q[vv])]

    def get_dir_pt(cand: dict, u_loc: int, v_loc: int):
        _, d0, n0 = chord_frame(cand["a0"], cand["p0"])
        _, d1, n1 = chord_frame(cand["a1"], cand["p1"])
        sg = -1.0 if cand["rev"] else 1.0
        if q[u_loc] < q[v_loc]:
            return (d0, n0, cand["p0"], 0.0, 1.0), (d1, n1, cand["p1"], cand["sh"], sg)
        return (d1, n1, cand["p1"], cand["sh"], sg), (d0, n0, cand["p0"], 0.0, 1.0)

    def inter(l1, l2):
        d1, n1, r1, sh1, sg1 = l1
        d2, n2, r2, sh2, sg2 = l2
        den1 = sg1 * float(np.dot(d1, n2))
        den2 = sg2 * float(np.dot(d2, n1))
        if abs(den1) < 0.20 or abs(den2) < 0.20:
            return None
        return sh1 + (r2 - r1 * float(np.dot(n1, n2))) / den1, sh2 + (r1 - r2 * float(np.dot(n2, n1))) / den2

    def pair_dot(e1_x, e2_x, e1_y, e2_y, e1_z, e2_z) -> float:
        s1 = float(e1_x[0] * e2_x[1] - e1_x[1] * e2_x[0])
        s2 = float(e1_y[0] * e2_y[1] - e1_y[1] * e2_y[0])
        return (float(np.dot(e1_z, e2_z)) - float(np.dot(e1_x, e2_x)) * float(np.dot(e1_y, e2_y))) / (s1 * s2)

    def valid_tri(c12, c13, c23, u1: int, u2: int, u3: int) -> float | None:
        l1_12, l2_12 = get_dir_pt(c12, u1, u2)
        l1_13, l3_13 = get_dir_pt(c13, u1, u3)
        l2_23, l3_23 = get_dir_pt(c23, u2, u3)
        r1, r2, r3 = inter(l1_12, l1_13), inter(l2_12, l2_23), inter(l3_13, l3_23)
        if r1 is None or r2 is None or r3 is None:
            return None
        if max(abs(r1[0] - r2[0]), abs(r1[1] - r3[0]), abs(r2[1] - r3[1])) > 5.0:
            return None
        e12_1, e13_1 = l1_12[4] * l1_12[0], l1_13[4] * l1_13[0]
        e12_2, e23_2 = l2_12[4] * l2_12[0], l2_23[4] * l2_23[0]
        e13_3, e23_3 = l3_13[4] * l3_13[0], l3_23[4] * l3_23[0]
        if min(
            abs(float(e12_1[0] * e13_1[1] - e12_1[1] * e13_1[0])),
            abs(float(e12_2[0] * e23_2[1] - e12_2[1] * e23_2[0])),
            abs(float(e13_3[0] * e23_3[1] - e13_3[1] * e23_3[0])),
        ) < 0.25:
            return None
        d12 = pair_dot(e12_1, e13_1, e12_2, e23_2, e13_3, e23_3)
        if abs(d12) > 1.05:
            return None
        return float(np.degrees(np.arccos(np.clip(d12, -1.0, 1.0))))

    best_comp: tuple[float, list[float]] | None = None
    for missing_pair in combinations(range(4), 2):
        c_l, d_l = missing_pair
        a_l, b_l = [x for x in range(4) if x not in missing_pair]
        lab, lac, lbc, lad, lbd = ec_get(a_l, b_l), ec_get(a_l, c_l), ec_get(b_l, c_l), ec_get(a_l, d_l), ec_get(b_l, d_l)
        if not all([lab, lac, lbc, lad, lbd]):
            continue
        for cab in lab:
            tris_c = []
            for cac in lac:
                for cbc in lbc:
                    ang1 = valid_tri(cab, cac, cbc, a_l, b_l, c_l)
                    if ang1 is not None:
                        tris_c.append((ang1, cac, cbc))
            if not tris_c:
                continue
            tris_d = []
            for cad in lad:
                for cbd in lbd:
                    ang2 = valid_tri(cab, cad, cbd, a_l, b_l, d_l)
                    if ang2 is not None:
                        tris_d.append((ang2, cad, cbd))
            if not tris_d:
                continue
            for ang1, cac, cbc in tris_c:
                for ang2, cad, cbd in tris_d:
                    if abs(ang1 - ang2) > 4.0:
                        continue
                    comp = predict_missing_edge_from_tri_pair(
                        cab, cac, cbc, cad, cbd,
                        (a_l, b_l, c_l, d_l), q,
                        imgs[q[c_l]], imgs[q[d_l]],
                        wins[q[c_l]], wins[q[d_l]],
                    )
                    if comp is not None and (best_comp is None or comp[0] < best_comp[0]):
                        best_comp = (comp[0], comp[1])
    return best_comp


def solve(ws: Path, out_path: Path) -> None:
    t0 = time.time()
    names, imgs = load_slices(ws)
    wins = assign_windows(imgs)
    by_win: dict[str, list[int]] = {w[0]: [] for w in WINDOWS}
    for i, w in enumerate(wins):
        by_win[w].append(i)
    print("Assigned windows:", {names[i]: wins[i] for i in range(16)}, flush=True)

    pairs_to_run = [(i, j) for i in range(16) for j in range(i + 1, 16) if wins[i] != wins[j]]
    edge_cands: dict[tuple[int, int], list[dict]] = {}

    def worker(pair: tuple[int, int]) -> tuple[tuple[int, int], list[dict]]:
        i, j = pair
        return pair, find_pair_candidates(imgs[i], imgs[j], wins[i], wins[j])

    with ThreadPoolExecutor(max_workers=2) as ex:
        for k, (pair, cands) in enumerate(ex.map(worker, pairs_to_run)):
            edge_cands[pair] = cands
            if (k + 1) % 24 == 0:
                print(f"  matched {k + 1}/{len(pairs_to_run)} pairs ({time.time() - t0:.1f}s)", flush=True)

    quad_scores: dict[tuple[int, int, int, int], tuple[float, list[float]]] = {}
    s_l, m_l, b_l, lu_l = by_win["soft"], by_win["med"], by_win["bone"], by_win["lung"]
    for a in s_l:
        for b in m_l:
            for c in b_l:
                for d in lu_l:
                    q0, q1, q2, q3 = sorted((a, b, c, d))
                    q = (q0, q1, q2, q3)
                    res = score_tetrahedron(q, edge_cands)
                    if res is None:
                        # Exact 5->6 closed-form tetrahedral completion + direct pixel verification!
                        best_comp = None
                        best_comp = complete_quad_from_5_edges(q, edge_cands, imgs, wins)
                        res = best_comp
                    if res is not None:
                        quad_scores[q] = res
    print(f"Valid closed 3D quadruples: {len(quad_scores)} ({time.time() - t0:.1f}s)", flush=True)

    best_total = 1e18
    best_part = None
    for pm in permutations(range(4)):
        for pb in permutations(range(4)):
            for pl in permutations(range(4)):
                qs: list[tuple[int, int, int, int]] = []
                for k in range(4):
                    x0, x1, x2, x3 = sorted((s_l[k], m_l[pm[k]], b_l[pb[k]], lu_l[pl[k]]))
                    qs.append((x0, x1, x2, x3))
                if all(q in quad_scores for q in qs):
                    tot = sum(quad_scores[q][0] for q in qs)
                    if tot < best_total:
                        best_total = tot
                        best_part = qs

    if best_part is None:
        raise RuntimeError("No complete closed 4-bundle partition found!")

    bundles = []
    for q in sorted(best_part, key=lambda x: names[x[0]]):
        _, diheds = quad_scores[q]
        idx_sorted = sorted(q, key=lambda i: names[i])
        snames = [names[i] for i in idx_sorted]
        d_map = {
            f"{names[idx_sorted[ia]]}__{names[idx_sorted[ib]]}": round(diheds[idx_e], 2)
            for idx_e, (ia, ib) in enumerate(combinations(range(4), 2))
        }
        bundles.append({"slices": snames, "dihedral_deg": d_map})

    out_path.write_text(json.dumps({"bundles": bundles}, indent=2) + "\n", encoding="utf-8")
    print(f"Solved in {time.time() - t0:.1f}s (total score={best_total:.3f}) -> {out_path}", flush=True)


if __name__ == "__main__":
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    out = Path(os.environ.get("VLE_ANSWER_PATH", str(ws / "answer.json")))
    solve(ws, out)
