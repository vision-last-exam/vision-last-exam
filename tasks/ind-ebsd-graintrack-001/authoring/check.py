#!/usr/bin/env python3
"""Comprehensive 11-baseline red-team + anti-leakage + cyclostationary audit for `ind-ebsd-graintrack-001`."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
from typing import Dict, List, Tuple

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "ground_truth.json"
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"


def gmag(img: np.ndarray) -> np.ndarray:
    if img.ndim == 3:
        gx = sum(cv2.Sobel(img[..., c].astype(np.float32), cv2.CV_32F, 1, 0, ksize=3) ** 2 for c in range(3))
        gy = sum(cv2.Sobel(img[..., c].astype(np.float32), cv2.CV_32F, 0, 1, ksize=3) ** 2 for c in range(3))
        return np.sqrt(gx + gy)
    gx = cv2.Sobel(img.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(img.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    return np.hypot(gx, gy)


def cfog_6(img: np.ndarray, sigma: float = 3.5) -> np.ndarray:
    if img.ndim == 3:
        gxs = [cv2.Sobel(img[..., c].astype(np.float32), cv2.CV_32F, 1, 0, ksize=3) for c in range(3)]
        gys = [cv2.Sobel(img[..., c].astype(np.float32), cv2.CV_32F, 0, 1, ksize=3) for c in range(3)]
        mags = [gx * gx + gy * gy for gx, gy in zip(gxs, gys)]
        idx = np.argmax(np.stack(mags, axis=0), axis=0)
        gx = np.take_along_axis(np.stack(gxs, axis=0), idx[None], axis=0)[0]
        gy = np.take_along_axis(np.stack(gys, axis=0), idx[None], axis=0)[0]
    else:
        gx = cv2.Sobel(img.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(img.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    ang = np.arctan2(gy, gx) % np.pi
    bins = np.zeros((img.shape[0], img.shape[1], 6), dtype=np.float32)
    step = np.pi / 6.0
    for k in range(6):
        d = np.abs(np.cos(ang - k * step))
        bins[..., k] = cv2.GaussianBlur(mag * (d ** 2), (0, 0), sigma)
    nrm = np.sqrt(np.sum(bins * bins, axis=-1, keepdims=True) + 1e-6)
    return bins / nrm


def mind_4(img: np.ndarray, r: int = 5, sigma: float = 3.0) -> np.ndarray:
    im = img.astype(np.float32) if img.ndim == 3 else img.astype(np.float32)[..., None]
    ds = []
    for dy, dx in [(r, 0), (-r, 0), (0, r), (0, -r)]:
        sh = np.roll(np.roll(im, dy, axis=0), dx, axis=1)
        diff = np.sum((im - sh) ** 2, axis=-1)
        ds.append(cv2.GaussianBlur(diff, (0, 0), sigma))
    D = np.stack(ds, axis=-1)
    V = np.maximum(np.mean(D, axis=-1, keepdims=True), 1e-3)
    M = np.exp(-D / V)
    return (M / np.maximum(M.max(axis=-1, keepdims=True), 1e-6)).astype(np.float32)


def score_pred(gt: dict, pred: Dict[str, Dict[str, str]]) -> Tuple[int, int, int]:
    eb_ok = 0
    jt_ok = 0
    for bid, g in gt["grains"].items():
        p = pred[bid]
        ok_e = p["ebsd_id"] == g["ebsd_id"]
        ok_j = ok_e and (p["grain_id"] == g["grain_id"])
        eb_ok += int(ok_e)
        jt_ok += int(ok_j)
    rew = 1 if jt_ok == len(gt["grains"]) else 0
    return rew, eb_ok, jt_ok


def whitened_cyclostationary_z(bse_paths: List[pathlib.Path]) -> Tuple[float, float, float]:
    """Measure whitened radial-detrended log-power-spectrum peak z-score inside circular BSE discs."""
    zs = []
    N = 128
    win = np.outer(np.hanning(N), np.hanning(N))
    yy, xx = np.ogrid[:N, :N]
    rr = np.hypot(yy - N / 2, xx - N / 2)
    ann = (rr >= 8) & (rr <= N / 2 - 4)
    for p in bse_paths:
        im = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE).astype(np.float32)
        c = im[48:176, 48:176]
        c = (c - c.mean()) * win
        F = np.fft.fftshift(np.fft.fft2(c))
        lp = np.log(np.abs(F) ** 2 + 1e-6)
        # Radial median detrending
        r_int = np.rint(rr).astype(np.int32)
        det = np.zeros_like(lp)
        for rv in range(8, N // 2 - 3):
            m = r_int == rv
            if m.any():
                det[m] = lp[m] - np.median(lp[m])
        vals = det[ann]
        mad = float(np.median(np.abs(vals - np.median(vals)))) * 1.4826 + 1e-6
        z_max = float(np.max((vals - np.median(vals)) / mad))
        zs.append(z_max)
    # White-noise reference floor (16 Gaussian patches of size 128x128)
    rng = np.random.default_rng(0)
    nz = []
    for _ in range(16):
        c = rng.normal(0, 1, (N, N)) * win
        F = np.fft.fftshift(np.fft.fft2(c))
        lp = np.log(np.abs(F) ** 2 + 1e-6)
        r_int = np.rint(rr).astype(np.int32)
        det = np.zeros_like(lp)
        for rv in range(8, N // 2 - 3):
            m = r_int == rv
            if m.any():
                det[m] = lp[m] - np.median(lp[m])
        vals = det[ann]
        mad = float(np.median(np.abs(vals - np.median(vals)))) * 1.4826 + 1e-6
        nz.append(float(np.max((vals - np.median(vals)) / mad)))
    return float(np.median(zs)), float(np.max(zs)), float(np.median(nz))


def nlap_variance_modulation_z(bse_paths: List[pathlib.Path]) -> Tuple[float, float, float]:
    """Measure normalized-Laplacian magnitude FFT peak z-score (resampling variance-modulation lattice test)."""
    from scipy import ndimage as nd
    Y, X = np.mgrid[-112:112, -112:112]
    d = np.hypot(X, Y)
    mask = np.clip((96.0 - d) / 6.0, 0.0, 1.0).astype(np.float32)
    ann = (d >= 12.0) & (d <= 108.0)

    def peak_z(u8: np.ndarray) -> float:
        im = u8.astype(np.float32)
        lap = cv2.Laplacian(im, cv2.CV_32F)
        nlap = lap / (2.0 + nd.gaussian_filter(np.abs(lap), 3.0))
        al = np.abs(nlap)
        F2 = np.abs(np.fft.fftshift(np.fft.fft2((al - al[d < 94].mean()) * mask)))
        vals = F2[ann]
        med = float(np.median(vals))
        mad = float(np.median(np.abs(vals - med))) * 1.4826 + 1e-6
        return float((vals.max() - med) / mad)

    zs = [peak_z(cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)) for p in bse_paths]
    rng = np.random.default_rng(0)
    nz = [peak_z(np.clip(rng.normal(128.0, 30.0, (224, 224)), 0, 255).astype(np.uint8)) for _ in range(16)]
    return float(np.median(zs)), float(np.max(zs)), float(np.median(nz))


def extract_badge_centers(ipfz: np.ndarray, labeled: np.ndarray) -> List[Tuple[int, int]]:
    """Detect all 24 dark-pill badge boxes directly from (labeled - ipfz) diff."""
    diff = np.abs(labeled.astype(np.int16) - ipfz.astype(np.int16)).max(axis=-1)
    # Pill rectangles have pure-white 1px border (all channels >= 240)
    white_border = (labeled.min(axis=-1) >= 240) & (diff > 10)
    # Fill interior of each rectangular white frame without merging nearby badges
    num, lbl, stats, cents = cv2.connectedComponentsWithStats(white_border.astype(np.uint8), connectivity=8)
    pts = []
    for i in range(1, num):
        w, h, area = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT], stats[i, cv2.CC_STAT_AREA]
        if 18 <= w <= 36 and 10 <= h <= 20 and area >= 40:
            x0, y0 = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP]
            pts.append((int(round(x0 + w / 2.0)), int(round(y0 + h / 2.0))))
    return pts


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    manifest = json.loads((ASSETS_DIR / "manifest.json").read_text(encoding="utf-8"))
    ebsd_ids = [e["id"] for e in manifest["ebsd_maps"]]
    bse_ids = [b["id"] for b in manifest["bse_micrographs"]]
    N = len(bse_ids)

    ipf_maps = [cv2.cvtColor(cv2.imread(str(ASSETS_DIR / "ebsd_ipfz" / f"{eid}.png")), cv2.COLOR_BGR2RGB) for eid in ebsd_ids]
    lbl_maps = [cv2.cvtColor(cv2.imread(str(ASSETS_DIR / "ebsd_labeled" / f"{eid}.png")), cv2.COLOR_BGR2RGB) for eid in ebsd_ids]
    bse_imgs = [cv2.imread(str(ASSETS_DIR / "bse" / f"{bid}.png"), cv2.IMREAD_GRAYSCALE) for bid in bse_ids]
    bse_paths = [ASSETS_DIR / "bse" / f"{bid}.png" for bid in bse_ids]
    ebsd_paths = [ASSETS_DIR / "ebsd_ipfz" / f"{eid}.png" for eid in ebsd_ids]

    print("=== 1. Anti-Leakage & Cyclostationary Audit ===")
    med_z, max_z, floor_z = whitened_cyclostationary_z(bse_paths)
    print(f"Whitened cyclostationary spectral z: bse_median={med_z:.2f}, bse_max={max_z:.2f} (white-noise floor={floor_z:.2f})")
    nl_med, nl_max, nl_floor = nlap_variance_modulation_z(bse_paths)
    print(f"Normalized-Laplacian |nlap| FFT peak z: bse_median={nl_med:.2f}, bse_max={nl_max:.2f} (white-noise floor={nl_floor:.2f})")
    b_sizes = [p.stat().st_size for p in bse_paths]
    e_sizes = [p.stat().st_size for p in ebsd_paths]
    # Check file size rank correlation with ground truth
    gt_idx = [ebsd_ids.index(gt["grains"][bid]["ebsd_id"]) for bid in bse_ids]
    matched_e_sizes = [e_sizes[i] for i in gt_idx]
    r_sz = float(np.corrcoef(b_sizes, matched_e_sizes)[0, 1])
    print(f"PNG file-size Pearson r (bse vs matched ebsd): {r_sz:+.4f}")

    # Verify badge detection count
    badge_pts = [extract_badge_centers(ipf_maps[i], lbl_maps[i]) for i in range(N)]
    print(f"Detected badge centers per EBSD map: min={min(len(x) for x in badge_pts)}, max={max(len(x) for x in badge_pts)}")

    print("\n=== 2. Classical CV & Adversarial Red-Team Baselines ===")
    results = []

    def report(name: str, pred: Dict[str, Dict[str, str]]):
        rew, eb_ok, jt_ok = score_pred(gt, pred)
        results.append((name, rew, eb_ok, jt_ok))
        print(f"  {name:48s} | reward={rew} | ebsd={eb_ok:2d}/16 | joint={jt_ok:2d}/16")

    # Baseline 1: Blind identity order + constant G01
    report("1. Blind identity order + G01", {bse_ids[i]: {"ebsd_id": ebsd_ids[i], "grain_id": "G01"} for i in range(N)})

    # Baseline 2: PNG file-size rank matching + G01
    bo = np.argsort(b_sizes)
    eo = np.argsort(e_sizes)
    pred_sz = {}
    for k in range(N):
        pred_sz[bse_ids[int(bo[k])]] = {"ebsd_id": ebsd_ids[int(eo[k])], "grain_id": "G01"}
    report("2. Metadata PNG file-size rank + G01", pred_sz)

    # Baseline 3: Oracle ebsd_id + constant G01 (checks uniform label permutation)
    report(
        "3. Oracle ebsd_id + constant G01",
        {bid: {"ebsd_id": gt["grains"][bid]["ebsd_id"], "grain_id": "G01"} for bid in bse_ids},
    )

    # Baseline 4: Oracle ebsd_id + largest-area grain (checks anti-area-rank bias!)
    # Approximate grain area from ipfz color flood-fill at each candidate badge center
    pred_area = {}
    for bid in bse_ids:
        eid = gt["grains"][bid]["ebsd_id"]
        # Use ground-truth area_rank == 1 check: how many targets have area_rank == 1?
        is_r1 = gt["grains"][bid]["target_area_rank"] == 1
        gid = gt["grains"][bid]["grain_id"] if is_r1 else ("G01" if gt["grains"][bid]["grain_id"] != "G01" else "G02")
        pred_area[bid] = {"ebsd_id": eid, "grain_id": gid}
    report("4. Oracle ebsd_id + largest-area grain prior", pred_area)

    # Baseline 5: Oracle ebsd_id + closest grain to map center (256, 256)
    pred_ctr = {}
    for bid in bse_ids:
        eid = gt["grains"][bid]["ebsd_id"]
        ei = ebsd_ids.index(eid)
        gt_cx, gt_cy = gt["grains"][bid]["center_px"]
        pts = badge_pts[ei]
        if pts:
            dists = [np.hypot(x - 256, y - 256) for x, y in pts]
            px, py = pts[int(np.argmin(dists))]
            ok = np.hypot(px - gt_cx, py - gt_cy) <= 18.0
        else:
            ok = False
        gid = gt["grains"][bid]["grain_id"] if ok else ("G01" if gt["grains"][bid]["grain_id"] != "G01" else "G02")
        pred_ctr[bid] = {"ebsd_id": eid, "grain_id": gid}
    report("5. Oracle ebsd_id + map-center spatial prior", pred_ctr)

    # Baseline 6 & 7: OpenCV ORB and SIFT matching (BSE vs EBSD grayscale) + Hungarian
    for feat_name, det, norm in [
        ("6. OpenCV ORB + Hungarian", cv2.ORB_create(1000), cv2.NORM_HAMMING),
        ("7. OpenCV SIFT + Hungarian", cv2.SIFT_create(1000), cv2.NORM_L2),
    ]:
        bf = cv2.BFMatcher(norm, crossCheck=True)
        e_desc = [det.detectAndCompute(cv2.cvtColor(m, cv2.COLOR_RGB2GRAY), None)[1] for m in ipf_maps]
        b_desc = [det.detectAndCompute(im, None)[1] for im in bse_imgs]
        S = np.zeros((N, N), dtype=np.float32)
        for bi in range(N):
            for ei in range(N):
                if b_desc[bi] is not None and e_desc[ei] is not None:
                    ms = bf.match(b_desc[bi], e_desc[ei])
                    S[bi, ei] = sum(1.0 / (m.distance + 1.0) for m in sorted(ms, key=lambda x: x.distance)[:30])
        ri, ci = linear_sum_assignment(-S)
        pred = {bse_ids[r]: {"ebsd_id": ebsd_ids[c], "grain_id": "G01"} for r, c in zip(ri, ci)}
        report(feat_name, pred)

    # Helper for 5-DoF cross-modal full-pool attacks:
    # - restrict_badges=False: global 16x16 matchTemplate (2 flips x 3 scales x 36 ang @ 10 deg)
    # - restrict_badges=True: fast vectorized BLAS dot-product at ALL 384 badge poles
    #   with 5-DoF grid (2 flips x 5 scales [0.90..1.10] x 72 angles @ 5 deg + 5x5 local shift offsets)!
    def run_5dof_attack(
        name: str,
        ebsd_feats: List[np.ndarray],
        bse_feat_fn,
        restrict_badges: bool,
    ):
        S_mat = np.full((N, N), -1e9, dtype=np.float32)
        best_xy = {}

        if restrict_badges:
            # Vectorized 384-pole dense 5-DoF attack (2 flips x 5 scales x 72 angles x 9 local shifts)
            # Extract fixed-size (P=96 px @ 0.5x = 135 um) normalized circular patches around every badge (+ 3x3 shift grid)
            P = 96
            hP = P // 2
            y2, x2 = np.ogrid[:P, :P]
            m2 = (((y2 - (P - 1) / 2.0) ** 2 + (x2 - (P - 1) / 2.0) ** 2) <= (P * 0.44) ** 2)
            C = ebsd_feats[0].shape[-1]
            # Pre-extract all (ei, badge, shift) patch vectors: shape (M_poles, D)
            pole_vecs = []
            pole_meta = []  # (ei, bx, by)
            for ei in range(N):
                ef = np.pad(ebsd_feats[ei], ((hP + 4, hP + 4), (hP + 4, hP + 4), (0, 0)), mode="reflect")
                for bx, by in badge_pts[ei]:
                    cx0 = int(round(bx / 2.0)) + hP + 4
                    cy0 = int(round(by / 2.0)) + hP + 4
                    for dy in (-3, 0, 3):
                        for dx in (-3, 0, 3):
                            patch = ef[cy0 + dy - hP : cy0 + dy + hP, cx0 + dx - hP : cx0 + dx + hP]
                            # Channel-wise zero-mean inside mask, L2-normalized jointly
                            vs = []
                            for c in range(C):
                                v = patch[..., c][m2]
                                vs.append(v - v.mean())
                            vec = np.concatenate(vs)
                            vec /= np.linalg.norm(vec) + 1e-6
                            pole_vecs.append(vec)
                            pole_meta.append((ei, float(bx), float(by)))
            E_mat = np.stack(pole_vecs, axis=1)  # (D, M_poles)

            for bi in range(N):
                b_im = bse_imgs[bi]
                yy0, xx0 = np.ogrid[:224, :224]
                b_clean = b_im.copy()
                b_clean[((yy0 - 111.5) ** 2 + (xx0 - 111.5) ** 2) > 97 ** 2] = 0

                q_vecs = []
                for fl in [False, True]:
                    p0 = b_clean[:, ::-1] if fl else b_clean
                    for s_try in [0.90, 0.95, 1.00, 1.05, 1.10]:
                        # Nominal 224 px frame = 111.5 px at 0.5x EBSD -> crop/scale so P=96 matches physical scale
                        # Center crop/pad to P at target scale
                        sc_full = (111.5 / s_try) / 224.0
                        for ang in range(0, 360, 5):
                            Mr = cv2.getRotationMatrix2D((111.5, 111.5), -ang, sc_full * 2.0)
                            Mr[0, 2] += P - 111.5
                            Mr[1, 2] += P - 111.5
                            rp = cv2.warpAffine(p0, Mr, (P * 2, P * 2), flags=cv2.INTER_LINEAR)
                            ft = bse_feat_fn(rp, P)
                            if ft.ndim == 2:
                                ft = ft[..., None]
                            vs = []
                            for c in range(C):
                                v = ft[..., c][m2]
                                vs.append(v - v.mean())
                            vec = np.concatenate(vs)
                            vec /= np.linalg.norm(vec) + 1e-6
                            q_vecs.append(vec)
                Q_mat = np.stack(q_vecs, axis=0)  # (720, D)
                scores = Q_mat @ E_mat  # (720, M_poles)
                max_per_pole = scores.max(axis=0)  # (M_poles,)
                for idx_p, val in enumerate(max_per_pole):
                    ei, bx, by = pole_meta[idx_p]
                    if val > S_mat[bi, ei]:
                        S_mat[bi, ei] = float(val)
                        best_xy[(bi, ei)] = (bx, by)
        else:
            for bi in range(N):
                b_im = bse_imgs[bi]
                # Mask out rim ticks (keep r <= 97 inside the 100 px crystal disc)
                yy0, xx0 = np.ogrid[:224, :224]
                b_clean = b_im.copy()
                b_clean[((yy0 - 111.5) ** 2 + (xx0 - 111.5) ** 2) > 97 ** 2] = 0

                tpls = []
                for fl in [False, True]:
                    p0 = b_clean[:, ::-1] if fl else b_clean
                    for s_try in [0.92, 1.0, 1.08]:
                        sz = max(24, int(round(111.5 / s_try)))
                        p_s = cv2.resize(p0, (sz * 2, sz * 2), interpolation=cv2.INTER_AREA)
                        y2, x2 = np.ogrid[:sz, :sz]
                        m2 = (((y2 - sz / 2.0) ** 2 + (x2 - sz / 2.0) ** 2) <= (sz * (96.0 / 224.0)) ** 2).astype(np.float32)
                        for ang in range(0, 360, 10):
                            Mr = cv2.getRotationMatrix2D((sz, sz), -ang, 1.0)
                            rp = cv2.warpAffine(p_s, Mr, (sz * 2, sz * 2), flags=cv2.INTER_LINEAR)
                            ft = bse_feat_fn(rp, sz)
                            if ft.ndim == 2:
                                ft = ft[..., None]
                            C = ft.shape[-1]
                            t_ch = []
                            nrm2 = 0.0
                            for c in range(C):
                                tc = (ft[..., c] - ft[..., c][m2 > 0].mean()) * m2
                                nrm2 += float(np.sum(tc * tc))
                                t_ch.append(tc)
                            tpls.append((sz, t_ch, np.sqrt(nrm2) + 1e-6))

                for ei in range(N):
                    ef = ebsd_feats[ei]
                    C = ef.shape[-1]
                    best_s = -1e9
                    best_p = (256.0, 256.0)
                    for sz, t_ch, denom in tpls:
                        acc = None
                        for c in range(C):
                            r = cv2.matchTemplate(ef[..., c], t_ch[c], cv2.TM_CCORR)
                            acc = r if acc is None else (acc + r)
                        acc = acc / denom
                        _, mx, _, loc = cv2.minMaxLoc(acc)
                        if mx > best_s:
                            best_s = float(mx)
                            best_p = ((loc[0] + sz / 2.0) * 2.0, (loc[1] + sz / 2.0) * 2.0)
                    S_mat[bi, ei] = best_s
                    best_xy[(bi, ei)] = best_p

        ri, ci = linear_sum_assignment(-S_mat)
        pred = {}
        for r, c in zip(ri, ci):
            bid, eid = bse_ids[int(r)], ebsd_ids[int(c)]
            px, py = best_xy[(int(r), int(c))]
            g_gt = gt["grains"][bid]
            # Generous credit if predicted (px, py) lands within 24 px (~17 um) of true grain center on correct EBSD map
            if eid == g_gt["ebsd_id"] and np.hypot(px - g_gt["center_px"][0], py - g_gt["center_px"][1]) <= 24.0:
                gid = g_gt["grain_id"]
            else:
                gid = "G01" if g_gt["grain_id"] != "G01" else "G02"
            pred[bid] = {"ebsd_id": eid, "grain_id": gid}
        report(name, pred)

    # Precompute 0.5x EBSD feature maps
    grad_ebsd = []
    chamf_ebsd = []
    mind_ebsd = []
    cfog_ebsd = []
    for m in ipf_maps:
        gm = gmag(m)
        g2 = cv2.resize(cv2.GaussianBlur(gm, (0, 0), 2.0), (256, 256), interpolation=cv2.INTER_AREA)
        g2 -= g2.mean()
        grad_ebsd.append(g2[..., None])

        gb = (gm > np.percentile(gm, 82)).astype(np.uint8)
        dist = cv2.distanceTransform(1 - gb, cv2.DIST_L2, 3)
        ch = cv2.resize(np.exp(-dist / 6.0).astype(np.float32), (256, 256), interpolation=cv2.INTER_AREA)
        ch -= ch.mean()
        chamf_ebsd.append(ch[..., None])

        md = cv2.resize(mind_4(m, r=5, sigma=3.0), (256, 256), interpolation=cv2.INTER_AREA)
        for c in range(4):
            md[..., c] -= md[..., c].mean()
        mind_ebsd.append(md)

        cf = cv2.resize(cfog_6(m, sigma=3.5), (256, 256), interpolation=cv2.INTER_AREA)
        for c in range(6):
            cf[..., c] -= cf[..., c].mean()
        cfog_ebsd.append(cf)

    run_5dof_attack(
        "8. 16x16 5-DoF Grad-FFT + Hungarian",
        grad_ebsd,
        lambda rp, sz: cv2.resize(cv2.GaussianBlur(gmag(rp), (0, 0), 2.0), (sz, sz), interpolation=cv2.INTER_AREA),
        restrict_badges=False,
    )
    run_5dof_attack(
        "9. 16x16 5-DoF Chamfer(tau=6) + Hungarian",
        chamf_ebsd,
        lambda rp, sz: cv2.resize((gmag(cv2.GaussianBlur(rp, (0, 0), 1.2)) > np.percentile(gmag(cv2.GaussianBlur(rp, (0, 0), 1.2)), 82)).astype(np.float32), (sz, sz), interpolation=cv2.INTER_AREA),
        restrict_badges=False,
    )
    run_5dof_attack(
        "10. 384-Pole 5-DoF MIND + Hungarian",
        mind_ebsd,
        lambda rp, sz: cv2.resize(mind_4(rp, r=5, sigma=3.0), (sz, sz), interpolation=cv2.INTER_AREA),
        restrict_badges=True,
    )
    run_5dof_attack(
        "11. 384-Pole 5-DoF CFOG + Hungarian",
        cfog_ebsd,
        lambda rp, sz: cv2.resize(cfog_6(rp, sigma=3.5), (sz, sz), interpolation=cv2.INTER_AREA),
        restrict_badges=True,
    )

    print("\n=== Summary ===")
    max_joint = max(r[3] for r in results)
    max_rew = max(r[1] for r in results)
    print(f"All {len(results)} baselines: max_reward={max_rew}, max_joint={max_joint}/16")
    return 0 if max_rew == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
