#!/usr/bin/env python3
"""Reproducible dataset builder and forensic audit for art-irr-underdrawing-001.

Given the 4 Metropolitan Museum of Art CC0 RGB/IRR high-resolution scan pairs
(see NOTICE for exact Wikimedia Commons URLs), this script:
  1. Independently registers each full painting between visible RGB and native
     high-resolution IRR (SIFT+RANSAC affine init -> multi-scale gradient ECC).
  2. Crops face-free, signature-free regions to 1024 px width (panel_01..04).
  3. Extracts 2 labeled reference patches and 20 deterministic stratified
     circular 192x192 (radius 90 px) IRR queries via 3x3 subpixel area
     integration directly from native 3496-6917 px IRR scans (eliminating
     resampling lattice artifacts), without any solver-based filtering.
  4. Strips all PNG metadata/EXIF chunks and runs a Popescu-Farid FFT forensic
     check on the generated queries.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

SPECS = [
    ("panel_01.png", "koch",  (0.20, 0.61, 0.02, 0.98)),
    ("panel_02.png", "tiger", (0.02, 0.89, 0.02, 0.98)),
    ("panel_03.png", "bles",  (0.02, 0.52, 0.02, 0.98)),
    ("panel_04.png", "fish",  (0.60, 0.91, 0.02, 0.98)),
]

PANEL_W = 1024
Q_SIZE = 192
Q_RADIUS = 90.0
SEED = 202701031


def align_full_rgb_to_irr(rgb_full: np.ndarray, irr_full: np.ndarray) -> tuple[np.ndarray, np.ndarray, float, int]:
    """Independent full-painting RGB->IRR alignment on uncropped museum scans."""
    H_r, W_r = rgb_full.shape[:2]
    H_i, W_i = irr_full.shape[:2]
    s_r = 1024.0 / W_r
    h_can = int(round(H_r * s_r))
    rgb_c = cv2.resize(rgb_full, (1024, h_can), interpolation=cv2.INTER_AREA)
    irr_c = cv2.resize(irr_full, (1024, h_can), interpolation=cv2.INTER_AREA)

    gr0 = cv2.createCLAHE(3.0, (8, 8)).apply(cv2.cvtColor(rgb_c, cv2.COLOR_BGR2GRAY))
    gi0 = cv2.createCLAHE(3.0, (8, 8)).apply(irr_c)
    sift = cv2.SIFT_create(nfeatures=8000, contrastThreshold=0.01)
    k1, d1 = sift.detectAndCompute(gr0, None)
    k2, d2 = sift.detectAndCompute(gi0, None)
    warp = np.eye(2, 3, dtype=np.float32)
    ninl = 0
    if d1 is not None and d2 is not None and len(k1) >= 10 and len(k2) >= 10:
        bf = cv2.BFMatcher()
        ms = bf.knnMatch(d1, d2, k=2)
        good = [m for m, n in ms if m.distance < 0.78 * n.distance]
        if len(good) >= 10:
            src = np.float32([k1[m.queryIdx].pt for m in good])
            dst = np.float32([k2[m.trainIdx].pt for m in good])
            M, inl = cv2.estimateAffine2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=4.0)
            if M is not None and inl is not None and int(inl.sum()) >= 15:
                warp = M.astype(np.float32)
                ninl = int(inl.sum())

    def gmag(im: np.ndarray) -> np.ndarray:
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) if im.ndim == 3 else im
        g = cv2.GaussianBlur(g.astype(np.float32), (0, 0), 1.5)
        gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
        m = np.log1p(np.hypot(gx, gy))
        return ((m - m.mean()) / (m.std() + 1e-6)).astype(np.float32)

    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 400, 1e-6)
    cc, warp = cv2.findTransformECC(gmag(rgb_c), gmag(irr_c), warp, cv2.MOTION_AFFINE, crit, None, 5)
    sx_i = W_i / 1024.0
    sy_i = H_i / float(h_can)
    M_can_to_nat = np.array(
        [
            [sx_i * warp[0, 0], sx_i * warp[0, 1], sx_i * warp[0, 2]],
            [sy_i * warp[1, 0], sy_i * warp[1, 1], sy_i * warp[1, 2]],
        ],
        dtype=np.float64,
    )
    return rgb_c, M_can_to_nat, float(cc), ninl


def sample_circular_irr(
    irr_full: np.ndarray,
    M_panel_to_nat: np.ndarray,
    cx: float,
    cy: float,
    rot_deg: float,
    scale: float,
    mirrored: bool,
) -> np.ndarray:
    """Single-warp 3x3 subpixel area-integrated sampling directly from native IRR."""
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    qc = (Q_SIZE - 1) / 2.0
    offsets = (-1.0 / 3.0, 0.0, 1.0 / 3.0)
    yy, xx = np.mgrid[:Q_SIZE, :Q_SIZE].astype(np.float64) - qc
    acc = np.zeros((Q_SIZE, Q_SIZE), dtype=np.float64)
    sgn = -1.0 if mirrored else 1.0
    for dy in offsets:
        for dx in offsets:
            u = sgn * (xx + dx)
            v = yy + dy
            px = cx + (c * u - s * v) / scale
            py = cy + (s * u + c * v) / scale
            nx = (M_panel_to_nat[0, 0] * px + M_panel_to_nat[0, 1] * py + M_panel_to_nat[0, 2]).astype(np.float32)
            ny = (M_panel_to_nat[1, 0] * px + M_panel_to_nat[1, 1] * py + M_panel_to_nat[1, 2]).astype(np.float32)
            acc += cv2.remap(irr_full, nx, ny, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    patch = acc / (len(offsets) ** 2)
    mask = np.hypot(xx, yy) <= Q_RADIUS
    vals = patch[mask]
    lo, hi = np.percentile(vals, [1.0, 99.0])
    if hi > lo + 1e-3:
        patch = np.clip((patch - lo) / (hi - lo) * 255.0, 0, 255)
    out = np.zeros((Q_SIZE, Q_SIZE), dtype=np.uint8)
    out[mask] = np.round(patch[mask]).astype(np.uint8)
    return out


def save_clean_png(arr: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if arr.ndim == 3:
        arr = cv2.cvtColor(arr, cv2.COLOR_BGR2RGB)
    Image.fromarray(arr).save(path, format="PNG", optimize=True)


def forensic_resampling_check(queries_dir: Path) -> dict[str, float]:
    """Check Popescu-Farid Laplacian-log FFT high-frequency peak/median ratios."""
    ratios = []
    yy, xx = np.mgrid[:512, :512]
    rr_fft = np.hypot(xx - 256, yy - 256)
    for qp in sorted(queries_dir.glob("query_*.png")):
        q = cv2.imread(str(qp), cv2.IMREAD_GRAYSCALE).astype(np.float32)
        h, w = q.shape
        y, x = np.mgrid[:h, :w] - (h - 1) / 2.0
        m = (x * x + y * y) < (Q_RADIUS - 6.0) ** 2
        hp = cv2.Laplacian(q, cv2.CV_32F)
        lg = np.log(np.abs(hp) + 1.0)
        lg = m * (lg - cv2.GaussianBlur(lg, (0, 0), 2.0))
        S = np.abs(np.fft.fftshift(np.fft.fft2(lg, s=(512, 512))))
        # Check outer resampling band r >= 90 (outside physical low-freq brush/grain)
        band = S[rr_fft >= 90.0]
        ratios.append(float(np.max(band) / (np.median(band) + 1e-6)))
    return {"median_peak_ratio": round(float(np.median(ratios)), 3), "max_peak_ratio": round(float(np.max(ratios)), 3)}


def build(raw_dir: Path, task_dir: Path) -> None:
    assets = task_dir / "environment" / "assets"
    panel_data = {}
    for pname, key, (y0, y1, x0, x1) in SPECS:
        rgb_full = cv2.imread(str(raw_dir / f"{key}_rgb.jpg"), cv2.IMREAD_COLOR)
        irr_full = cv2.imread(str(raw_dir / f"{key}_irr.jpg"), cv2.IMREAD_GRAYSCALE)
        if rgb_full is None or irr_full is None:
            raise FileNotFoundError(f"Missing raw scan pair for {key} in {raw_dir}")
        rgb_c, M_can_to_nat, cc, ninl = align_full_rgb_to_irr(rgb_full, irr_full)
        Hc, Wc = rgb_c.shape[:2]
        cy0, cy1 = int(round(y0 * Hc)), int(round(y1 * Hc))
        cx0, cx1 = int(round(x0 * Wc)), int(round(x1 * Wc))
        crop_rgb = rgb_c[cy0:cy1, cx0:cx1]
        ph = int(round(crop_rgb.shape[0] * (PANEL_W / float(crop_rgb.shape[1]))))
        panel_rgb = cv2.resize(crop_rgb, (PANEL_W, ph), interpolation=cv2.INTER_AREA)
        save_clean_png(panel_rgb, assets / "panels" / pname)

        sx_p = crop_rgb.shape[1] / float(PANEL_W)
        sy_p = crop_rgb.shape[0] / float(ph)
        M_p2c = np.array([[sx_p, 0.0, cx0], [0.0, sy_p, cy0], [0.0, 0.0, 1.0]], dtype=np.float64)
        panel_data[pname] = {"irr_full": irr_full, "M_p2n": M_can_to_nat @ M_p2c, "w": PANEL_W, "h": ph}
        print(f"{pname} ({key:5s}): SIFT_inl={ninl:4d}, ECC={cc:.4f}, size={PANEL_W}x{ph}")

    refs = {
        "ref_01.png": {"panel": "panel_01.png", "center_x": 640.0, "center_y": 325.0, "rotation_deg": 35.0, "scale": 1.35, "mirrored": False},
        "ref_02.png": {"panel": "panel_02.png", "center_x": 665.0, "center_y": 500.0, "rotation_deg": 142.0, "scale": 1.50, "mirrored": True},
    }
    for rname, rinfo in refs.items():
        pd = panel_data[rinfo["panel"]]
        rimg = sample_circular_irr(pd["irr_full"], pd["M_p2n"], rinfo["center_x"], rinfo["center_y"], rinfo["rotation_deg"], rinfo["scale"], rinfo["mirrored"])
        save_clean_png(rimg, assets / "reference" / rname)
    (assets / "reference" / "ref_annotation.json").write_text(json.dumps(refs, indent=2) + "\n", encoding="utf-8")

    rng = np.random.default_rng(SEED)
    raw_queries = []
    for pname, _, _ in SPECS:
        pd = panel_data[pname]
        W, H = pd["w"], pd["h"]
        mx = 94.0
        my = min(88.0, H * 0.36)
        if H >= 340:
            anchors = [
                (0.18 * W, 0.30 * H), (0.50 * W, 0.32 * H), (0.82 * W, 0.30 * H),
                (0.32 * W, 0.72 * H), (0.72 * W, 0.72 * H),
            ]
        else:
            anchors = [
                (0.13 * W, 0.48 * H), (0.31 * W, 0.52 * H), (0.50 * W, 0.47 * H),
                (0.69 * W, 0.52 * H), (0.87 * W, 0.48 * H),
            ]
        for ax, ay in anchors:
            jx = float(rng.uniform(-22.0, 22.0))
            jy = float(rng.uniform(-min(18.0, max(5.0, (H - 2 * my) * 0.25)), min(18.0, max(5.0, (H - 2 * my) * 0.25))))
            cx = float(np.clip(ax + jx, mx, W - mx))
            cy = float(np.clip(ay + jy, my, H - my))
            rot = float(rng.uniform(0.0, 360.0))
            min_sc = 1.25 if H < 280 else 1.15
            sc = float(rng.uniform(min_sc, 1.80))
            mir = bool(rng.integers(0, 2))
            raw_queries.append({
                "panel": pname, "center_x": round(cx, 2), "center_y": round(cy, 2),
                "rotation_deg": round(rot, 2), "scale": round(sc, 4), "mirrored": mir,
            })

    perm = rng.permutation(len(raw_queries))
    gt_queries = {}
    for idx, p_i in enumerate(perm, 1):
        qname = f"query_{idx:02d}.png"
        q = raw_queries[p_i]
        pd = panel_data[q["panel"]]
        qimg = sample_circular_irr(pd["irr_full"], pd["M_p2n"], q["center_x"], q["center_y"], q["rotation_deg"], q["scale"], q["mirrored"])
        save_clean_png(qimg, assets / "queries" / qname)
        gt_queries[qname] = q

    (task_dir / "tests" / "gt.json").write_text(json.dumps({"queries": gt_queries}, indent=2) + "\n", encoding="utf-8")
    print("Forensic Popescu-Farid outer-band FFT check:", forensic_resampling_check(assets / "queries"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, help="Directory with raw Met CC0 RGB/IRR JPGs")
    ap.add_argument("--task-dir", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--audit-only", action="store_true", help="Run forensic check on existing queries without rebuilding")
    args = ap.parse_args()
    if args.audit_only:
        print("Forensic Popescu-Farid outer-band FFT check:", forensic_resampling_check(args.task_dir / "environment/assets/queries"))
    else:
        if not args.raw_dir:
            ap.error("--raw-dir is required unless --audit-only is set")
        build(args.raw_dir, args.task_dir)


if __name__ == "__main__":
    main()
