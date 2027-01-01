#!/usr/bin/env python3
"""Comprehensive anti-leakage, PNG hygiene, isotropic spectral audit,
same-modality convention self-check, and cross-modal classical-CV red-team suite
for `phys-mars-thermal-001`."""
from __future__ import annotations

import json
import math
import pathlib
import struct
from typing import Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.optimize import linear_sum_assignment
from scipy.stats import spearmanr

TASK_ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = TASK_ROOT / "environment" / "assets"
GT = json.loads((TASK_ROOT / "tests" / "ground_truth.json").read_text(encoding="utf-8"))
POOL = json.loads((TASK_ROOT / "authoring" / "pool20_manifest.json").read_text(encoding="utf-8"))

INFERNO_RGB = cv2.cvtColor(
    cv2.applyColorMap(np.arange(256, dtype=np.uint8).reshape(256, 1), cv2.COLORMAP_INFERNO),
    cv2.COLOR_BGR2RGB,
).reshape(256, 3).astype(np.float32)


def decode_inferno_scalar(rgb: np.ndarray) -> np.ndarray:
    """Invert inferno RGB image back to scalar nighttime thermal-IR radiance [0, 255]."""
    h, w, _ = rgb.shape
    flat = rgb.reshape(-1, 3).astype(np.float32)
    d2 = ((flat[:, None, :] - INFERNO_RGB[None, :, :]) ** 2).sum(axis=2)
    idx = np.argmin(d2, axis=1).astype(np.float32).reshape(h, w)
    idx[rgb.sum(axis=2) == 0] = 0.0
    return idx


def check_png_chunks(path: pathlib.Path) -> List[str]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    allowed = {b"IHDR", b"IDAT", b"IEND"}
    bad = []
    while pos < len(data):
        ln = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        if ctype not in allowed:
            bad.append(ctype.decode("ascii", errors="replace"))
        pos += 12 + ln
    return bad


def isotropic_spectral_peak_angle(img_gray: np.ndarray, radius: int) -> Tuple[float, float]:
    h, w = img_gray.shape
    yy, xx = np.mgrid[0:h, 0:w]
    cy, cx = h / 2.0, w / 2.0
    r = np.hypot(xx - cx, yy - cy)
    win = np.clip(1.0 - np.maximum(0.0, (r - (radius - 12)) / 10.0), 0.0, 1.0)
    g = img_gray.astype(np.float64)
    x = (g - g[r < radius - 10].mean()) * win

    fy, fx = np.mgrid[0:h, 0:w]
    fr = np.hypot(fx - cx, fy - cy)
    ang = np.degrees(np.arctan2(fy - cy, fx - cx)) % 90.0
    ring = (fr >= h * 0.22) & (fr <= h * 0.44)
    ang_r = np.deg2rad(ang[ring] * 4.0)

    F = np.abs(np.fft.fftshift(np.fft.fft2(x))) ** 2
    psd_ang = (np.degrees(np.arctan2((F[ring] * np.sin(ang_r)).sum(), (F[ring] * np.cos(ang_r)).sum())) % 360.0) / 4.0

    dog = g - gaussian_filter(g, 1.0, mode="reflect")
    le = (dog * dog) * win
    F2 = np.abs(np.fft.fftshift(np.fft.fft2(le - le.mean()))) ** 2
    cyc_ang = (np.degrees(np.arctan2((F2[ring] * np.sin(ang_r)).sum(), (F2[ring] * np.cos(ang_r)).sum())) % 360.0) / 4.0
    return float(psd_ang), float(cyc_ang)


def mod90_dist(a: float, b: float) -> float:
    d = abs((a - b) % 90.0)
    return min(d, 90.0 - d)


def scalar_feature_bank(gray: np.ndarray) -> Dict[str, np.ndarray]:
    f = gray.astype(np.float32)
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.hypot(gx, gy)
    dog_fine = cv2.GaussianBlur(f, (0, 0), 1.0) - cv2.GaussianBlur(f, (0, 0), 3.0)
    dog_med = cv2.GaussianBlur(f, (0, 0), 2.0) - cv2.GaussianBlur(f, (0, 0), 6.0)
    u8 = np.clip(f, 0, 255).astype(np.uint8)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 4)).apply(u8).astype(np.float32)
    lap = np.abs(cv2.Laplacian(cv2.GaussianBlur(f, (0, 0), 1.0), cv2.CV_32F))
    loc_std = np.sqrt(np.maximum(cv2.GaussianBlur(f * f, (0, 0), 2.5) - cv2.GaussianBlur(f, (0, 0), 2.5) ** 2, 0.0))
    sq_dev = (f - np.median(f)) ** 2
    return {
        "scalar": f,
        "clahe": clahe,
        "grad": grad,
        "dog_fine": dog_fine,
        "dog_med": dog_med,
        "abs_lap": lap,
        "loc_std": loc_std,
        "sq_dev": sq_dev,
    }


def main() -> None:
    print("=== 1. Planetary separation & PNG metadata hygiene ===")
    sites = POOL["sites"]
    for q in sorted(set(s["quad"] for s in sites)):
        pts = [(s["x0_m"], s["y0_m"]) for s in sites if s["quad"] == q]
        if len(pts) > 1:
            dmin = min(math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) for i in range(len(pts)) for j in range(i + 1, len(pts)))
            fov_m = 2.0 * float(POOL["sites"][0]["half_m"])
            print(f"  {q}: min center sep = {dmin/1e3:.1f} km (buffer >= {(dmin - fov_m)/1e3:.1f} km)")
            assert dmin >= 200000.0

    ctx_ids = [f"ctx_{i:02d}" for i in range(1, 17)]
    nir_ids = [f"nir_{i:02d}" for i in range(1, 17)]
    bad_chunks = 0
    for cid in ctx_ids:
        bad_chunks += len(check_png_chunks(ASSETS / "ctx" / f"{cid}.png"))
    for nid in nir_ids:
        bad_chunks += len(check_png_chunks(ASSETS / "nir" / f"{nid}.png"))
    print(f"  Unexpected PNG chunks: {bad_chunks}/32")
    assert bad_chunks == 0

    ctx_imgs = [np.array(Image.open(ASSETS / "ctx" / f"{cid}.png"))[:, :, 0] for cid in ctx_ids]
    nir_imgs = [np.array(Image.open(ASSETS / "nir" / f"{nid}.png")) for nid in nir_ids]
    nir_scalars = [decode_inferno_scalar(im) for im in nir_imgs]
    ctx_idx_map = {cid: idx for idx, cid in enumerate(ctx_ids)}

    gt_align = GT["alignments"]
    flips_t = sum(1 for v in gt_align.values() if v["flip"])
    print(f"  Flip balance: {flips_t} true / {16 - flips_t} false")
    assert flips_t == 8

    ctx_bytes = [(ASSETS / "ctx" / f"{gt_align[n]['ctx_id']}.png").stat().st_size for n in nir_ids]
    nir_bytes = [(ASSETS / "nir" / f"{n}.png").stat().st_size for n in nir_ids]
    rho, pval = spearmanr(ctx_bytes, nir_bytes)
    print(f"  PNG file-size Spearman rho = {rho:+.3f} (p={pval:.3f})")

    ctx_psd_0, ctx_cyc_0, ctx_psd_gt, ctx_cyc_gt = [], [], [], []
    ctx_true_ang = {v["ctx_id"]: float(v.get("ctx_disc_angle_deg", 0.0)) for v in gt_align.values()}
    for cid, im in zip(ctx_ids, ctx_imgs):
        pa, ca = isotropic_spectral_peak_angle(im, 114)
        ctx_psd_0.append(mod90_dist(pa, 0.0))
        ctx_cyc_0.append(mod90_dist(ca, 0.0))
        ctx_psd_gt.append(mod90_dist(pa, ctx_true_ang[cid]))
        ctx_cyc_gt.append(mod90_dist(ca, ctx_true_ang[cid]))

    nir_psd_0, nir_cyc_0, nir_psd_gt, nir_cyc_gt = [], [], [], []
    for nid, sc in zip(nir_ids, nir_scalars):
        pa, ca = isotropic_spectral_peak_angle(sc, 48)
        ge = gt_align[nid]
        tot_ang = float(ge.get("ctx_disc_angle_deg", 0.0)) - float(ge["angle_deg"])
        nir_psd_0.append(mod90_dist(pa, 0.0))
        nir_cyc_0.append(mod90_dist(ca, 0.0))
        nir_psd_gt.append(mod90_dist(pa, tot_ang))
        nir_cyc_gt.append(mod90_dist(ca, tot_ang))

    print(
        f"  Isotropic spectral dist vs 0/90 (random=22.5°): "
        f"CTX psd={np.mean(ctx_psd_0):.1f}°/cyc={np.mean(ctx_cyc_0):.1f}°, "
        f"NIR psd={np.mean(nir_psd_0):.1f}°/cyc={np.mean(nir_cyc_0):.1f}°"
    )
    print(
        f"  Isotropic spectral dist vs true_ang%90 (random=22.5°): "
        f"CTX psd={np.mean(ctx_psd_gt):.1f}°/cyc={np.mean(ctx_cyc_gt):.1f}°, "
        f"NIR psd={np.mean(nir_psd_gt):.1f}°/cyc={np.mean(nir_cyc_gt):.1f}°"
    )

    # 2. Mandatory same-modality convention self-check (CTX_sub <-> CTX_full)
    print("\n=== 2. Mandatory same-modality CTX_sub <-> CTX_full convention self-check ===")
    ys, xs = np.mgrid[0:52, 0:52]
    sm = (((xs - 26) ** 2 + (ys - 26) ** 2) <= 22 ** 2).astype(np.float32)
    vc_y, vc_x = np.mgrid[0:69, 0:69]
    valid_c = ((vc_x - 34) ** 2 + (vc_y - 34) ** 2) <= 28 ** 2

    ctx_half = [cv2.resize(im, (120, 120), interpolation=cv2.INTER_AREA).astype(np.float32) for im in ctx_imgs]
    self_ok = 0
    for nid in nir_ids:
        ge = gt_align[nid]
        oi = ctx_idx_map[ge["ctx_id"]]
        cx, cy = float(ge["center"][0]), float(ge["center"][1])
        fl = bool(ge["flip"])
        ang = float(ge["angle_deg"])
        s_rel = float(ge["rel_scale"])
        yn_f, xn_f = np.mgrid[0:104, 0:104].astype(np.float32)
        u = xn_f - 52.0; v = yn_f - 52.0
        u_p = -u if fl else u
        tm = math.radians(ang)
        ox = (cx + s_rel * (math.cos(tm) * u_p - math.sin(tm) * v)).astype(np.float32)
        oy = (cy + s_rel * (math.sin(tm) * u_p + math.cos(tm) * v)).astype(np.float32)
        ctx_sub = cv2.remap(ctx_imgs[oi], ox, oy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        ctx_sub_h = cv2.resize(ctx_sub, (52, 52), interpolation=cv2.INTER_AREA).astype(np.float32)

        best_sc, best_p = -1e9, None
        for tfl in [False, True]:
            tf = np.fliplr(ctx_sub_h) if tfl else ctx_sub_h
            for tang in range(0, 360, 10):
                tr = cv2.warpAffine(tf, cv2.getRotationMatrix2D((26.0, 26.0), -tang, 1.0), (52, 52), flags=cv2.INTER_LINEAR)
                vals = tr[sm > 0]
                tn = ((tr - vals.mean()) / (vals.std() + 1e-6)) * sm
                for cand_o in range(16):
                    r = ctx_half[cand_o]
                    m1 = cv2.filter2D(r, cv2.CV_32F, sm / sm.sum())
                    m2 = cv2.filter2D(r * r, cv2.CV_32F, sm / sm.sum())
                    std = np.sqrt(np.maximum(m2 - m1 * m1, 1e-6))
                    cc = cv2.matchTemplate(r, tn, cv2.TM_CCORR)
                    zn = cc / (sm.sum() * std[26:95, 26:95] + 1e-6)
                    zn[~valid_c] = -1e9
                    _, mv, _, ml = cv2.minMaxLoc(zn)
                    if mv > best_sc:
                        best_sc = mv
                        best_p = (cand_o, (ml[0] + 26) * 2.0, (ml[1] + 26) * 2.0, tfl, tang)
        po, px, py, pfl, pang = best_p
        aerr = min(abs(pang - ang) % 360.0, 360.0 - abs(pang - ang) % 360.0)
        if po == oi and pfl == fl and math.hypot(px - cx, py - cy) <= 18.0 and aerr <= 15.0:
            self_ok += 1
    print(f"  Same-modality self-check: {self_ok}/16 ({100.0 * self_ok / 16:.1f}%)")
    assert self_ok == 16

    # 3. Cross-modal 128-config 5-DoF ZNCC + Global + SIFT/ORB RANSAC Red-Team
    print("\n=== 3. Cross-modal Classical-CV Red-Team (128 ZNCC + Global + SIFT/ORB) ===")
    of = [scalar_feature_bank(cv2.resize(im, (120, 120), interpolation=cv2.INTER_AREA)) for im in ctx_imgs]
    sf = [scalar_feature_bank(cv2.resize(sc, (52, 52), interpolation=cv2.INTER_AREA)) for sc in nir_scalars]

    best = (0, 0, "")
    n_cfg = 0
    for ck in of[0]:
        rmaps = []
        for oi in range(16):
            r = of[oi][ck].astype(np.float32)
            m1 = cv2.filter2D(r, cv2.CV_32F, sm / sm.sum())
            m2 = cv2.filter2D(r * r, cv2.CV_32F, sm / sm.sum())
            rmaps.append((r, np.sqrt(np.maximum(m2 - m1 * m1, 1e-6))))
        for nk in sf[0]:
            for sign in [1.0, -1.0]:
                n_cfg += 1
                sc_mat = np.full((16, 16), -1e9)
                preds = {}
                for si in range(16):
                    t0 = sf[si][nk] * sign
                    for fl in [False, True]:
                        tf = np.fliplr(t0) if fl else t0
                        for ang in range(0, 360, 15):
                            tr = cv2.warpAffine(tf, cv2.getRotationMatrix2D((26.0, 26.0), -ang, 1.0), (52, 52), flags=cv2.INTER_LINEAR)
                            v = tr[sm > 0]
                            if v.std() < 1e-4:
                                continue
                            tn = ((tr - v.mean()) / (v.std() + 1e-6)) * sm
                            for oi in range(16):
                                r, std = rmaps[oi]
                                cc = cv2.matchTemplate(r, tn, cv2.TM_CCORR)
                                zn = cc / (sm.sum() * std[26:95, 26:95] + 1e-6)
                                zn[~valid_c] = -1e9
                                _, mv, _, ml = cv2.minMaxLoc(zn)
                                if mv > sc_mat[si, oi]:
                                    sc_mat[si, oi] = mv
                                    preds[(si, oi)] = ((ml[0] + 26) * 2.0, (ml[1] + 26) * 2.0, fl, ang)
                ri, ci = linear_sum_assignment(-sc_mat)
                id_ok, full_ok = 0, 0
                for si, oi in zip(ri, ci):
                    ge = gt_align[nir_ids[si]]
                    if ctx_ids[oi] == ge["ctx_id"]:
                        id_ok += 1
                        px, py, pfl, pang = preds[(si, oi)]
                        aerr = min(abs(pang - ge["angle_deg"]) % 360.0, 360.0 - abs(pang - ge["angle_deg"]) % 360.0)
                        if pfl == ge["flip"] and math.hypot(px - ge["center"][0], py - ge["center"][1]) <= 18.0 and aerr <= 15.0:
                            full_ok += 1
                if (full_ok, id_ok) > (best[0], best[1]):
                    best = (full_ok, id_ok, f"{ck} <-> {nk} ({sign:+.0f})")
                if full_ok >= 3 or id_ok >= 5:
                    print(f"  NOTABLE: {ck} <-> {nk} ({sign:+.0f}): id={id_ok}/16, full={full_ok}/16")

    # Global texture/histogram descriptor attack
    ctx_vecs, nir_vecs = [], []
    m_c = ((np.mgrid[0:240, 0:240][1] - 120) ** 2 + (np.mgrid[0:240, 0:240][0] - 120) ** 2) <= 108 ** 2
    m_n = ((np.mgrid[0:104, 0:104][1] - 52) ** 2 + (np.mgrid[0:104, 0:104][0] - 52) ** 2) <= 44 ** 2
    for im in ctx_imgs:
        f = im.astype(np.float32)
        g = np.hypot(cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3))
        p = f[m_c]
        ctx_vecs.append([p.mean(), p.std(), g[m_c].mean(), g[m_c].std(), np.percentile(p, 90) - np.percentile(p, 10)])
    for sc in nir_scalars:
        g = np.hypot(cv2.Sobel(sc, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(sc, cv2.CV_32F, 0, 1, ksize=3))
        p = sc[m_n]
        nir_vecs.append([p.mean(), p.std(), g[m_n].mean(), g[m_n].std(), np.percentile(p, 90) - np.percentile(p, 10)])
    cv_a = np.array(ctx_vecs); cv_a = (cv_a - cv_a.mean(0)) / (cv_a.std(0) + 1e-6)
    nv_a = np.array(nir_vecs); nv_a = (nv_a - nv_a.mean(0)) / (nv_a.std(0) + 1e-6)
    ri, ci = linear_sum_assignment(-(nv_a @ cv_a.T))
    glob_id = sum(1 for si, oi in zip(ri, ci) if ctx_ids[oi] == gt_align[nir_ids[si]]["ctx_id"])

    # SIFT + Flip + RANSAC attack
    sift = cv2.SIFT_create(nfeatures=800)
    bf = cv2.BFMatcher(cv2.NORM_L2)
    ctx_kp = [sift.detectAndCompute(im, None) for im in ctx_imgs]
    sift_mat = np.zeros((16, 16))
    for si, sc in enumerate(nir_scalars):
        mg = np.clip(sc, 0, 255).astype(np.uint8)
        for fl in [False, True]:
            k1, d1 = sift.detectAndCompute(np.fliplr(mg) if fl else mg, None)
            if d1 is None or len(k1) < 4:
                continue
            for oi in range(16):
                k2, d2 = ctx_kp[oi]
                if d2 is None or len(k2) < 4:
                    continue
                matches = bf.knnMatch(d1, d2, k=2)
                good = [m for m, n in matches if m.distance < 0.78 * n.distance]
                if len(good) >= 4:
                    pts1 = np.float32([k1[m.queryIdx].pt for m in good])
                    pts2 = np.float32([k2[m.trainIdx].pt for m in good])
                    _, inl = cv2.estimateAffinePartial2D(pts1, pts2, method=cv2.RANSAC, ransacReprojThreshold=8.0)
                    cnt = int(inl.sum()) if inl is not None else 0
                    if cnt > sift_mat[si, oi]:
                        sift_mat[si, oi] = cnt
    ri, ci = linear_sum_assignment(-sift_mat)
    sift_id = sum(1 for si, oi in zip(ri, ci) if ctx_ids[oi] == gt_align[nir_ids[si]]["ctx_id"])

    print(f"  Global texture descriptor ID match: {glob_id}/16")
    print(f"  SIFT+Flip+RANSAC ID match: {sift_id}/16")
    print(f"  PEAK across {n_cfg} 5-DoF ZNCC attacks: FULL={best[0]}/16 ({100.0*best[0]/16:.1f}%), ID={best[1]}/16 via {best[2]}")
    print("CHECK COMPLETE!")


if __name__ == "__main__":
    main()
