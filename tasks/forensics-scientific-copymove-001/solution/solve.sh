#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import cv2
import numpy as np

ws = Path(os.environ.get("VLE_WORKSPACE_DIR") or os.environ.get("WORKSPACE_DIR") or "/workspace")
manifest = json.loads((ws / "manifest.json").read_text(encoding="utf-8"))

cv2.setRNGSeed(0)
sift = cv2.SIFT_create(nfeatures=14000, contrastThreshold=0.008, edgeThreshold=14)
bf = cv2.BFMatcher(cv2.NORM_L2)


def deterministic_two_clusters(all_pts: np.ndarray) -> list[list[float]]:
    """Deterministic farthest-pair seeded 2-means clustering on matched copy-move keypoints."""
    n = len(all_pts)
    # Pick deterministic farthest pair as initial cluster centers
    d2 = np.sum((all_pts[:, None, :] - all_pts[None, :, :]) ** 2, axis=2)
    i0, i1 = np.unravel_index(int(np.argmax(d2)), d2.shape)
    c0 = all_pts[i0].astype(np.float64).copy()
    c1 = all_pts[i1].astype(np.float64).copy()
    for _ in range(30):
        dist0 = np.sum((all_pts - c0) ** 2, axis=1)
        dist1 = np.sum((all_pts - c1) ** 2, axis=1)
        m0 = dist0 <= dist1
        m1 = ~m0
        if not np.any(m0) or not np.any(m1):
            break
        nc0 = all_pts[m0].mean(axis=0)
        nc1 = all_pts[m1].mean(axis=0)
        if np.hypot(*(nc0 - c0)) < 1e-3 and np.hypot(*(nc1 - c1)) < 1e-3:
            c0, c1 = nc0, nc1
            break
        c0, c1 = nc0, nc1
    out = [[round(float(c0[0]), 2), round(float(c0[1]), 2)], [round(float(c1[0]), 2), round(float(c1[1]), 2)]]
    out.sort(key=lambda p: (p[0], p[1]))
    return out


def analyze_figure(img_path: Path) -> tuple[bool, list[list[float]], int, float]:
    im = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
    assert im is not None
    H, W = im.shape
    kps, desc = sift.detectAndCompute(im, None)
    if desc is None or len(kps) < 20:
        return False, [], 0, 0.0
    pts = np.array([kp.pt for kp in kps], dtype=np.float32)
    matches = bf.knnMatch(desc, desc, k=6)
    src_pts, dst_pts = [], []
    for ms in matches:
        q = ms[0].queryIdx
        far = [m for m in ms[1:] if math.hypot(pts[q, 0] - pts[m.trainIdx, 0], pts[q, 1] - pts[m.trainIdx, 1]) >= 22.0]
        if len(far) >= 2 and far[0].distance < 0.62 * far[1].distance:
            src_pts.append(pts[q])
            dst_pts.append(pts[far[0].trainIdx])
        elif len(far) == 1 and far[0].distance < 60.0:
            src_pts.append(pts[q])
            dst_pts.append(pts[far[0].trainIdx])
    if len(src_pts) < 12:
        return False, [], 0, 0.0

    src_arr = np.array(src_pts, dtype=np.float32)
    dst_arr = np.array(dst_pts, dtype=np.float32)
    cv2.setRNGSeed(0)
    M, inl = cv2.estimateAffine2D(src_arr, dst_arr, method=cv2.RANSAC, ransacReprojThreshold=3.0, maxIters=5000, confidence=0.999)
    if inl is None:
        return False, [], 0, 0.0
    inl_b = inl.ravel().astype(bool)
    n_in = int(inl_b.sum())
    det = abs(float(np.linalg.det(M[:, :2])))
    if n_in < 16 or not (0.4 <= det <= 2.5):
        return False, [], n_in, 0.0

    p1 = src_arr[inl_b]
    p2 = dst_arr[inl_b]
    if float(np.std(p1[:, 0]) + np.std(p1[:, 1])) < 6.0:
        return False, [], n_in, 0.0

    warped = cv2.warpAffine(im.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
    corrs = []
    for x2, y2 in p2:
        ix, iy = int(round(float(x2))), int(round(float(y2)))
        if 8 <= ix < W - 8 and 8 <= iy < H - 8:
            a = im[iy - 8: iy + 9, ix - 8: ix + 9].astype(np.float32)
            b = warped[iy - 8: iy + 9, ix - 8: ix + 9]
            sa, sb = float(a.std()), float(b.std())
            if sa > 3.0 and sb > 3.0:
                corrs.append(float(np.mean((a - a.mean()) * (b - b.mean())) / (sa * sb)))
    med_zncc = float(np.median(corrs)) if len(corrs) >= 8 else 0.0
    if n_in >= 18 and med_zncc >= 0.90:
        all_p = np.vstack([p1, p2]).astype(np.float64)
        regs = deterministic_two_clusters(all_p)
        return True, regs, n_in, med_zncc
    return False, [], n_in, med_zncc


out_figs = {}
for item in manifest["figures"]:
    fid = item["figure_id"]
    forged, regs, n_in, zncc = analyze_figure(ws / item["file"])
    out_figs[fid] = {"forged": forged, "regions": regs}
    print(f"{fid}: forged={str(forged):5s} n_in={n_in:3d} zncc={zncc:.3f} regs={regs}")

(ws / "answer.json").write_text(json.dumps({"figures": out_figs}, indent=2) + "\n", encoding="utf-8")
PY
