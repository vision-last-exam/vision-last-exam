#!/usr/bin/env python3
"""Comprehensive anti-leakage, PNG hygiene, isotropic spectral audit,
same-modality convention self-check, and cross-modal classical-CV red-team suite
for `med-orion-hemif-001`."""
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

# Exact 256-entry Viridis RGB LUT to let red-team invert viridis -> scalar intensity cleanly
VIRIDIS_RGB = cv2.cvtColor(
    cv2.applyColorMap(np.arange(256, dtype=np.uint8).reshape(256, 1), cv2.COLORMAP_VIRIDIS),
    cv2.COLOR_BGR2RGB,
).reshape(256, 3).astype(np.float32)


def decode_viridis_scalar(rgb: np.ndarray) -> np.ndarray:
    """Invert viridis RGB image back to scalar fluorescence intensity [0, 255]."""
    h, w, _ = rgb.shape
    flat = rgb.reshape(-1, 3).astype(np.float32)
    # Distance to all 256 LUT colors
    d2 = ((flat[:, None, :] - VIRIDIS_RGB[None, :, :]) ** 2).sum(axis=2)
    idx = np.argmin(d2, axis=1).astype(np.float32).reshape(h, w)
    # Preserve pure black outside mask as 0
    zero_mask = (rgb.sum(axis=2) == 0)
    idx[zero_mask] = 0.0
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
    """Measure orientation mod 90 of residual resampling grid using isotropic DoG + PSD."""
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

    # 1. PSD high-frequency annular orientation mod 90
    F = np.abs(np.fft.fftshift(np.fft.fft2(x))) ** 2
    psd_ang = (np.degrees(np.arctan2((F[ring] * np.sin(ang_r)).sum(), (F[ring] * np.cos(ang_r)).sum())) % 360.0) / 4.0

    # 2. Isotropic cyclostationary DoG-energy orientation mod 90 (rotation-invariant filter)
    dog = g - gaussian_filter(g, 1.0, mode="reflect")
    le = (dog * dog) * win
    F2 = np.abs(np.fft.fftshift(np.fft.fft2(le - le.mean()))) ** 2
    cyc_ang = (np.degrees(np.arctan2((F2[ring] * np.sin(ang_r)).sum(), (F2[ring] * np.cos(ang_r)).sum())) % 360.0) / 4.0
    return float(psd_ang), float(cyc_ang)


def mod90_dist(a: float, b: float) -> float:
    d = abs((a - b) % 90.0)
    return min(d, 90.0 - d)


def he_feature_bank(rgb: np.ndarray) -> Dict[str, np.ndarray]:
    od = -np.log(np.clip(rgb.astype(np.float32), 1.0, 255.0) / 256.0)
    H = od @ np.array([0.650, 0.704, 0.286], dtype=np.float32)
    E = od @ np.array([0.072, 0.990, 0.105], dtype=np.float32)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.hypot(gx, gy)
    gx_h = cv2.Sobel(H, cv2.CV_32F, 1, 0, ksize=3)
    gy_h = cv2.Sobel(H, cv2.CV_32F, 0, 1, ksize=3)
    grad_h = np.hypot(gx_h, gy_h)
    return {
        "inv_gray": 255.0 - gray,
        "H_stain": H,
        "E_stain": E,
        "H_minus_E": H - E,
        "lab_a": lab[:, :, 1],
        "lab_b": lab[:, :, 2],
        "grad_gray": grad,
        "grad_H": grad_h,
        "dog_H": cv2.GaussianBlur(H, (0, 0), 1.5) - cv2.GaussianBlur(H, (0, 0), 5.0),
    }


def mif_feature_bank(scalar: np.ndarray) -> Dict[str, np.ndarray]:
    f = scalar.astype(np.float32)
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.hypot(gx, gy)
    dog = cv2.GaussianBlur(f, (0, 0), 1.2) - cv2.GaussianBlur(f, (0, 0), 4.0)
    u8 = np.clip(f, 0, 255).astype(np.uint8)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 4)).apply(u8).astype(np.float32)
    bw25 = (f > 25.0).astype(np.float32)
    bw70 = (f > 70.0).astype(np.float32)
    log_f = np.log1p(np.maximum(f, 0.0))
    lap = np.abs(cv2.Laplacian(cv2.GaussianBlur(f, (0, 0), 1.0), cv2.CV_32F))
    return {
        "scalar": f,
        "log_scalar": log_f,
        "clahe": clahe,
        "bw25": bw25,
        "bw70": bw70,
        "grad": grad,
        "dog": dog,
        "abs_lap": lap,
    }


def main() -> None:
    print("=== 1. Pool separation & PNG metadata hygiene ===")
    sites = POOL["sites"]
    for sl in sorted(set(s["slide"] for s in sites)):
        pts = [(s["cx"], s["cy"]) for s in sites if s["slide"] == sl]
        dmin = min(math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) for i in range(len(pts)) for j in range(i + 1, len(pts)))
        print(f"  {sl}: min center sep = {dmin:.1f} px (buffer >= {dmin - 3072:.1f} px)")
        assert dmin >= 4800.0

    he_ids = [f"he_{i:02d}" for i in range(1, 17)]
    mif_ids = [f"mif_{i:02d}" for i in range(1, 17)]
    bad_chunks = 0
    for hid in he_ids:
        bad_chunks += len(check_png_chunks(ASSETS / "he" / f"{hid}.png"))
    for mid in mif_ids:
        bad_chunks += len(check_png_chunks(ASSETS / "mif" / f"{mid}.png"))
    print(f"  Unexpected PNG chunks: {bad_chunks}/32")
    assert bad_chunks == 0

    he_imgs = [np.array(Image.open(ASSETS / "he" / f"{hid}.png")) for hid in he_ids]
    mif_imgs = [np.array(Image.open(ASSETS / "mif" / f"{mid}.png")) for mid in mif_ids]
    mif_scalars = [decode_viridis_scalar(im) for im in mif_imgs]
    he_idx_map = {hid: idx for idx, hid in enumerate(he_ids)}

    gt_align = GT["alignments"]
    flips_t = sum(1 for v in gt_align.values() if v["flip"])
    print(f"  Flip balance: {flips_t} true / {16 - flips_t} false")
    assert flips_t == 8

    he_bytes = [(ASSETS / "he" / f"{gt_align[m]['he_id']}.png").stat().st_size for m in mif_ids]
    mif_bytes = [(ASSETS / "mif" / f"{m}.png").stat().st_size for m in mif_ids]
    rho, pval = spearmanr(he_bytes, mif_bytes)
    print(f"  PNG file-size Spearman rho = {rho:+.3f} (p={pval:.3f})")

    # Isotropic spectral anisotropy check vs both 0/90 and ground-truth rotation mod 90
    he_psd_0, he_cyc_0, he_psd_gt, he_cyc_gt = [], [], [], []
    he_true_ang = {v["he_id"]: float(v.get("he_disc_angle_deg", 0.0)) for v in gt_align.values()}
    for hid, im in zip(he_ids, he_imgs):
        pa, ca = isotropic_spectral_peak_angle(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), 114)
        he_psd_0.append(mod90_dist(pa, 0.0))
        he_cyc_0.append(mod90_dist(ca, 0.0))
        he_psd_gt.append(mod90_dist(pa, he_true_ang[hid]))
        he_cyc_gt.append(mod90_dist(ca, he_true_ang[hid]))

    mif_psd_0, mif_cyc_0, mif_psd_gt, mif_cyc_gt = [], [], [], []
    for mid, sc in zip(mif_ids, mif_scalars):
        pa, ca = isotropic_spectral_peak_angle(sc, 48)
        ge = gt_align[mid]
        tot_ang = float(ge.get("he_disc_angle_deg", 0.0)) - float(ge["angle_deg"])
        mif_psd_0.append(mod90_dist(pa, 0.0))
        mif_cyc_0.append(mod90_dist(ca, 0.0))
        mif_psd_gt.append(mod90_dist(pa, tot_ang))
        mif_cyc_gt.append(mod90_dist(ca, tot_ang))

    print(
        f"  Isotropic spectral dist vs 0/90 (random=22.5°): "
        f"HE psd={np.mean(he_psd_0):.1f}°/cyc={np.mean(he_cyc_0):.1f}°, "
        f"MIF psd={np.mean(mif_psd_0):.1f}°/cyc={np.mean(mif_cyc_0):.1f}°"
    )
    print(
        f"  Isotropic spectral dist vs true_ang%90 (random=22.5°): "
        f"HE psd={np.mean(he_psd_gt):.1f}°/cyc={np.mean(he_cyc_gt):.1f}°, "
        f"MIF psd={np.mean(mif_psd_gt):.1f}°/cyc={np.mean(mif_cyc_gt):.1f}°"
    )

    # 2. Mandatory same-modality geometric convention self-check
    print("\n=== 2. Mandatory same-modality H&E_sub <-> H&E_full convention self-check ===")
    ys, xs = np.mgrid[0:52, 0:52]
    sm = (((xs - 26) ** 2 + (ys - 26) ** 2) <= 22 ** 2).astype(np.float32)
    vc_y, vc_x = np.mgrid[0:69, 0:69]
    valid_c = ((vc_x - 34) ** 2 + (vc_y - 34) ** 2) <= 28 ** 2

    he_half = [cv2.cvtColor(cv2.resize(im, (120, 120), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY).astype(np.float32) for im in he_imgs]
    self_ok = 0
    for mid in mif_ids:
        ge = gt_align[mid]
        oi = he_idx_map[ge["he_id"]]
        cx, cy = float(ge["center"][0]), float(ge["center"][1])
        fl = bool(ge["flip"])
        ang = float(ge["angle_deg"])
        s_rel = float(ge["rel_scale"])
        ym_f, xm_f = np.mgrid[0:104, 0:104].astype(np.float32)
        u = xm_f - 52.0; v = ym_f - 52.0
        u_p = -u if fl else u
        tm = math.radians(ang)
        ox = (cx + s_rel * (math.cos(tm) * u_p - math.sin(tm) * v)).astype(np.float32)
        oy = (cy + s_rel * (math.sin(tm) * u_p + math.cos(tm) * v)).astype(np.float32)
        he_sub = cv2.remap(he_imgs[oi], ox, oy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        he_sub_g = cv2.cvtColor(cv2.resize(he_sub, (52, 52), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY).astype(np.float32)

        best_sc, best_p = -1e9, None
        for tfl in [False, True]:
            tf = np.fliplr(he_sub_g) if tfl else he_sub_g
            for tang in range(0, 360, 10):
                tr = cv2.warpAffine(tf, cv2.getRotationMatrix2D((26.0, 26.0), -tang, 1.0), (52, 52), flags=cv2.INTER_LINEAR)
                vals = tr[sm > 0]
                tn = ((tr - vals.mean()) / (vals.std() + 1e-6)) * sm
                for cand_o in range(16):
                    r = he_half[cand_o]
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

    # 3. Cross-modal 144-config 5-DoF ZNCC + Global + SIFT/ORB RANSAC Red-Team (using exact viridis-decoded scalar!)
    print("\n=== 3. Cross-modal Classical-CV Red-Team (144 ZNCC + Global + SIFT/ORB) ===")
    of = [he_feature_bank(cv2.resize(im, (120, 120), interpolation=cv2.INTER_AREA)) for im in he_imgs]
    sf = [mif_feature_bank(cv2.resize(sc, (52, 52), interpolation=cv2.INTER_AREA)) for sc in mif_scalars]

    best = (0, 0, "")
    n_cfg = 0
    for hk in of[0]:
        rmaps = []
        for oi in range(16):
            r = of[oi][hk].astype(np.float32)
            m1 = cv2.filter2D(r, cv2.CV_32F, sm / sm.sum())
            m2 = cv2.filter2D(r * r, cv2.CV_32F, sm / sm.sum())
            rmaps.append((r, np.sqrt(np.maximum(m2 - m1 * m1, 1e-6))))
        for mk in sf[0]:
            for sign in [1.0, -1.0]:
                n_cfg += 1
                sc_mat = np.full((16, 16), -1e9)
                preds = {}
                for si in range(16):
                    t0 = sf[si][mk] * sign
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
                    ge = gt_align[mif_ids[si]]
                    if he_ids[oi] == ge["he_id"]:
                        id_ok += 1
                        px, py, pfl, pang = preds[(si, oi)]
                        aerr = min(abs(pang - ge["angle_deg"]) % 360.0, 360.0 - abs(pang - ge["angle_deg"]) % 360.0)
                        if pfl == ge["flip"] and math.hypot(px - ge["center"][0], py - ge["center"][1]) <= 18.0 and aerr <= 15.0:
                            full_ok += 1
                if (full_ok, id_ok) > (best[0], best[1]):
                    best = (full_ok, id_ok, f"{hk} <-> {mk} ({sign:+.0f})")
                if full_ok >= 3 or id_ok >= 5:
                    print(f"  NOTABLE: {hk} <-> {mk} ({sign:+.0f}): id={id_ok}/16, full={full_ok}/16")

    # Global descriptor correlation attack
    he_vecs, mif_vecs = [], []
    m_he = ((np.mgrid[0:240, 0:240][1] - 120) ** 2 + (np.mgrid[0:240, 0:240][0] - 120) ** 2) <= 108 ** 2
    m_mif = ((np.mgrid[0:104, 0:104][1] - 52) ** 2 + (np.mgrid[0:104, 0:104][0] - 52) ** 2) <= 44 ** 2
    for im in he_imgs:
        od = -np.log(np.clip(im[m_he].astype(np.float32), 1.0, 255.0) / 256.0)
        H = od @ np.array([0.650, 0.704, 0.286])
        E = od @ np.array([0.072, 0.990, 0.105])
        he_vecs.append([H.mean(), H.std(), E.mean(), E.std(), (H > np.percentile(H, 75)).mean()])
    for sc in mif_scalars:
        p = sc[m_mif]
        mif_vecs.append([p.mean(), p.std(), (p > 25).mean(), (p > 80).mean(), np.percentile(p, 90)])
    hv = np.array(he_vecs); hv = (hv - hv.mean(0)) / (hv.std(0) + 1e-6)
    mv = np.array(mif_vecs); mv = (mv - mv.mean(0)) / (mv.std(0) + 1e-6)
    ri, ci = linear_sum_assignment(-(mv @ hv.T))
    glob_id = sum(1 for si, oi in zip(ri, ci) if he_ids[oi] == gt_align[mif_ids[si]]["he_id"])

    # SIFT + Flip + RANSAC attack on decoded scalar
    sift = cv2.SIFT_create(nfeatures=800)
    bf = cv2.BFMatcher(cv2.NORM_L2)
    he_kp = [sift.detectAndCompute(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), None) for im in he_imgs]
    sift_mat = np.zeros((16, 16))
    for si, sc in enumerate(mif_scalars):
        mg = np.clip(sc, 0, 255).astype(np.uint8)
        for fl in [False, True]:
            k1, d1 = sift.detectAndCompute(np.fliplr(mg) if fl else mg, None)
            if d1 is None or len(k1) < 4:
                continue
            for oi in range(16):
                k2, d2 = he_kp[oi]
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
    sift_id = sum(1 for si, oi in zip(ri, ci) if he_ids[oi] == gt_align[mif_ids[si]]["he_id"])

    print(f"  Global stain/fluorescence descriptor ID match: {glob_id}/16")
    print(f"  SIFT+Flip+RANSAC ID match: {sift_id}/16")
    print(f"  PEAK across {n_cfg} 5-DoF ZNCC attacks: FULL={best[0]}/16 ({100.0*best[0]/16:.1f}%), ID={best[1]}/16 via {best[2]}")
    print("CHECK COMPLETE!")


if __name__ == "__main__":
    main()
