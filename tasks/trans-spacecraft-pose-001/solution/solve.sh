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
prior = json.loads((workspace / "navigation_prior.json").read_text(encoding="utf-8"))
K = np.array(prior["cameraMatrix"], dtype=np.float64)
dist = np.array(prior["distCoeffs"], dtype=np.float64)


def resolve_path(declared: str) -> Path:
    rel = declared[len("/workspace/"):] if declared.startswith("/workspace/") else declared
    return workspace / rel


sift = cv2.SIFT_create(nfeatures=3500, contrastThreshold=0.018, edgeThreshold=12)
bf = cv2.BFMatcher(cv2.NORM_L2)


def extract_features(img_path: Path):
    im = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
    if im is None:
        raise RuntimeError(f"Failed to load image: {img_path}")
    border = np.concatenate([
        im[:60, :].ravel(),
        im[-60:, :].ravel(),
        im[:, :60].ravel(),
        im[:, -60:].ravel(),
    ])
    p90 = float(np.percentile(border, 90))
    med = cv2.medianBlur(im, 3)
    und = cv2.undistort(med, K, dist)
    otsu_val, _ = cv2.threshold(und, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    thr = max(int(p90 + 14), int(otsu_val * 0.55), 48)
    _, bw = cv2.threshold(und, thr, 255, cv2.THRESH_BINARY)
    bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, np.ones((29, 29), np.uint8))
    bw = cv2.morphologyEx(bw, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    bw[:24, :] = 0
    bw[-24:, :] = 0
    bw[:, :24] = 0
    bw[:, -24:] = 0
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(bw)
    if num_labels <= 1:
        mask = np.full_like(und, 255)
    else:
        areas = stats[1:, cv2.CC_STAT_AREA]
        best_lbl = 1 + int(np.argmax(areas))
        fg = np.where(labels == best_lbl, 255, 0).astype(np.uint8)
        mask = cv2.dilate(fg, np.ones((25, 25), np.uint8), iterations=1)
    kps, desc = sift.detectAndCompute(und, mask)
    return kps, desc


def solve_pair(f1, f2, d_ref: float):
    kps1, d1 = f1
    kps2, d2 = f2
    if d1 is None or d2 is None or len(kps1) < 8 or len(kps2) < 8:
        return 0, 0.0, d_ref
    matches = bf.knnMatch(d1, d2, k=2)
    good = []
    seen1, seen2 = set(), set()
    for mp in matches:
        if len(mp) == 2 and mp[0].distance < 0.76 * mp[1].distance:
            p1 = kps1[mp[0].queryIdx].pt
            p2 = kps2[mp[0].trainIdx].pt
            k1 = (round(p1[0], 1), round(p1[1], 1))
            k2 = (round(p2[0], 1), round(p2[1], 1))
            if k1 in seen1 or k2 in seen2:
                continue
            seen1.add(k1)
            seen2.add(k2)
            good.append((p1, p2))
    if len(good) < 8:
        return 0, 0.0, d_ref

    pts1 = np.array([g[0] for g in good], dtype=np.float64)
    pts2 = np.array([g[1] for g in good], dtype=np.float64)
    E, emask = cv2.findEssentialMat(
        pts1, pts2, K, method=cv2.RANSAC, prob=0.999, threshold=2.2
    )
    if E is None or emask is None:
        return 0, 0.0, d_ref

    if E.shape[0] > 3:
        best_inl, best_R, best_pmask = -1, None, None
        for b0 in range(0, E.shape[0], 3):
            Eb = E[b0 : b0 + 3, :]
            if Eb.shape == (3, 3):
                pm = emask.copy()
                cnt, Rb, _, pm = cv2.recoverPose(Eb, pts1, pts2, K, mask=pm)
                if cnt > best_inl:
                    best_inl, best_R, best_pmask = int(cnt), Rb, pm
        inliers, R, pmask = best_inl, best_R, best_pmask
    else:
        pmask = emask.copy()
        cnt, R, _, pmask = cv2.recoverPose(E, pts1, pts2, K, mask=pmask)
        inliers = int(cnt)

    if R is None or inliers < 6:
        return max(0, inliers), 0.0, d_ref

    mask_bool = pmask.ravel() > 0
    tr = float(np.trace(R))
    est_rot_deg = math.degrees(math.acos(max(-1.0, min(1.0, (tr - 1.0) * 0.5))))

    in1 = pts1[mask_bool]
    in2 = pts2[mask_bool]
    ratios = []
    n_in = len(in1)
    for i in range(n_in):
        for j in range(i + 1, n_in):
            c1 = float(np.linalg.norm(in1[i] - in1[j]))
            c2 = float(np.linalg.norm(in2[i] - in2[j]))
            if c1 >= 40.0 and c2 >= 40.0:
                ratios.append(c1 / c2)
    est_d2 = d_ref * float(np.median(ratios)) if ratios else d_ref
    return inliers, est_rot_deg, est_d2


ref_ids = sorted(prior["references"].keys())
tgt_ids = sorted(prior["target_images"].keys())

ref_feats = {
    rid: extract_features(resolve_path(prior["references"][rid]["image_path"]))
    for rid in ref_ids
}
tgt_feats = {
    tid: extract_features(resolve_path(prior["target_images"][tid]))
    for tid in tgt_ids
}

n = len(ref_ids)
pair_results = {}
inlier_mat = np.zeros((n, n), dtype=np.int64)
for i, rid in enumerate(ref_ids):
    d_ref = float(prior["references"][rid]["ref_range_m"])
    for j, tid in enumerate(tgt_ids):
        inl, rot_deg, est_d = solve_pair(ref_feats[rid], tgt_feats[tid], d_ref)
        inlier_mat[i, j] = inl
        pair_results[(i, j)] = (inl, rot_deg, est_d)

# Globally optimal bijection over all N! permutations (zero scipy dependency)
best_perm = max(
    itertools.permutations(range(n)),
    key=lambda perm: sum(int(inlier_mat[i, perm[i]]) for i in range(n)),
)

maneuvers = {}
for i, rid in enumerate(ref_ids):
    j = best_perm[i]
    tid = tgt_ids[j]
    d_ref = float(prior["references"][rid]["ref_range_m"])
    _, rot_deg, est_d = pair_results[(i, j)]
    motion = "approaching" if est_d < d_ref else "receding"
    maneuvers[rid] = {
        "matched_target": tid,
        "relative_rotation_deg": round(rot_deg, 2),
        "target_range_m": round(est_d, 3),
        "radial_motion": motion,
    }

answer = {"maneuvers": maneuvers}
(workspace / "answer.json").write_text(
    json.dumps(answer, indent=2) + "\n", encoding="utf-8"
)
PYEOF
