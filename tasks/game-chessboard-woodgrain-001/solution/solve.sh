#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"

"$py_bin" - "$workspace" <<'PYEOF'
import itertools
import json
import math
import sys
from pathlib import Path
import cv2
import numpy as np

cv2.setRNGSeed(42)

workspace = Path(sys.argv[1])
manifest = json.loads((workspace / "manifest.json").read_text(encoding="utf-8"))
patch_w, patch_h = int(manifest["image_size_px"][0]), int(manifest["image_size_px"][1])
cx0, cy0 = float(manifest["aperture_center_xy"][0]), float(manifest["aperture_center_xy"][1])
r_crop = int(manifest["aperture_radius_px"])


def resolve_path(declared: str) -> Path:
    rel = declared[len("/workspace/"):] if declared.startswith("/workspace/") else declared
    return workspace / rel


yy, xx = np.mgrid[0:patch_h, 0:patch_w]
disk_mask = (((xx - cx0) ** 2 + (yy - cy0) ** 2) <= (r_crop * r_crop)).astype(np.uint8) * 255
sift_mask = (((xx - cx0) ** 2 + (yy - cy0) ** 2) <= ((r_crop - 5) ** 2)).astype(np.uint8) * 255

sift = cv2.SIFT_create(nfeatures=1400, contrastThreshold=0.008, edgeThreshold=15, sigma=1.4)
bf = cv2.BFMatcher(cv2.NORM_L2)
clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(6, 6))


def extract_features(img_path: Path):
    im = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
    if im is None:
        raise RuntimeError(f"Failed to load image: {img_path}")
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)
    eq = clahe.apply(lab[:, :, 0])
    eq[disk_mask == 0] = 0
    return sift.detectAndCompute(eq, sift_mask)


def match_patches(f_spec, f_qry):
    kp1, d1 = f_spec
    kp2, d2 = f_qry
    if d1 is None or d2 is None or len(kp1) < 12 or len(kp2) < 12:
        return 0, 0.0
    raw = bf.knnMatch(d1, d2, k=2)
    good = []
    seen1, seen2 = set(), set()
    for mp in raw:
        if len(mp) == 2 and mp[0].distance < 0.77 * mp[1].distance:
            p1 = kp1[mp[0].queryIdx].pt
            p2 = kp2[mp[0].trainIdx].pt
            k1 = (round(p1[0], 1), round(p1[1], 1))
            k2 = (round(p2[0], 1), round(p2[1], 1))
            if k1 in seen1 or k2 in seen2:
                continue
            seen1.add(k1)
            seen2.add(k2)
            good.append((p1, p2))
    if len(good) < 7:
        return 0, 0.0

    pts1 = np.float32([g[0] for g in good])
    pts2 = np.float32([g[1] for g in good])
    M, inl_mask = cv2.estimateAffinePartial2D(
        pts1,
        pts2,
        method=cv2.RANSAC,
        ransacReprojThreshold=3.0,
        maxIters=3000,
        confidence=0.995,
    )
    if M is None or inl_mask is None:
        return 0, 0.0
    scale = math.hypot(float(M[0, 0]), float(M[1, 0]))
    if not (0.74 <= scale <= 1.35):
        return 0, 0.0
    cx_m = float(M[0, 0] * cx0 + M[0, 1] * cy0 + M[0, 2])
    cy_m = float(M[1, 0] * cx0 + M[1, 1] * cy0 + M[1, 2])
    if math.hypot(cx_m - cx0, cy_m - cy0) > 20.0:
        return 0, 0.0

    inliers = int(inl_mask.sum())
    rot_cw_deg = math.degrees(math.atan2(float(M[1, 0]), float(M[0, 0]))) % 360.0
    return inliers, rot_cw_deg


spec_ids = sorted(manifest["specimens"].keys())
qry_ids = sorted(manifest["queries"].keys())

spec_feats = {sid: extract_features(resolve_path(manifest["specimens"][sid])) for sid in spec_ids}
qry_feats = {qid: extract_features(resolve_path(manifest["queries"][qid])) for qid in qry_ids}

n = len(qry_ids)
inlier_mat = np.zeros((n, n), dtype=np.int64)
rot_mat = np.zeros((n, n), dtype=np.float64)

for i, qid in enumerate(qry_ids):
    for j, sid in enumerate(spec_ids):
        inl, rot_cw = match_patches(spec_feats[sid], qry_feats[qid])
        inlier_mat[i, j] = inl
        rot_mat[i, j] = rot_cw

# Globally optimal bijection over all N! permutations (zero scipy dependency)
best_perm = max(
    itertools.permutations(range(n)),
    key=lambda perm: sum(int(inlier_mat[i, perm[i]]) for i in range(n)),
)

queries_out = {}
for i, qid in enumerate(qry_ids):
    j = best_perm[i]
    queries_out[qid] = {
        "matched_specimen": spec_ids[j],
        "rotation_cw_deg": round(float(rot_mat[i, j]), 2),
    }

answer = {"queries": queries_out}
(workspace / "answer.json").write_text(
    json.dumps(answer, indent=2) + "\n", encoding="utf-8"
)
PYEOF
