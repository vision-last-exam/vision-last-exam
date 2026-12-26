#!/usr/bin/env bash
set -euo pipefail

python3 - --assets /workspace/assets --out /workspace/answer.json <<'PY'
#!/usr/bin/env python3
"""Blind stereo 3D multi-UAV tracker for trans-drone-3dtrack-001 (reads ONLY /workspace/assets)."""
from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path

import cv2
import numpy as np

UAV_IDS = ["UAV_1", "UAV_2", "UAV_3", "UAV_4"]


def triangulate_2view(P1: np.ndarray, P2: np.ndarray, uv1: tuple[float, float], uv2: tuple[float, float]) -> tuple[np.ndarray, float]:
    u1, v1 = uv1
    u2, v2 = uv2
    A = np.array(
        [
            u1 * P1[2] - P1[0],
            v1 * P1[2] - P1[1],
            u2 * P2[2] - P2[0],
            v2 * P2[2] - P2[1],
        ],
        dtype=np.float64,
    )
    _, _, Vt = np.linalg.svd(A)
    X = Vt[-1][:3] / Vt[-1][3]
    p1 = P1 @ np.append(X, 1.0)
    p2 = P2 @ np.append(X, 1.0)
    e1 = math.hypot(p1[0] / p1[2] - u1, p1[1] / p1[2] - v1)
    e2 = math.hypot(p2[0] / p2[2] - u2, p2[1] / p2[2] - v2)
    return X, e1 + e2


def load_gray_video(path: Path) -> np.ndarray:
    cap = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, frm = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(frm, cv2.COLOR_BGR2GRAY))
    cap.release()
    return np.array(frames, dtype=np.uint8)


def solve(assets_dir: Path, out_path: Path) -> None:
    spec = json.loads((assets_dir / "stereo_calibration.json").read_text(encoding="utf-8"))
    P_r = np.array(spec["cameras"]["cam_right"]["P_3x4"], dtype=np.float64)
    P_l = np.array(spec["cameras"]["cam_left"]["P_3x4"], dtype=np.float64)
    K_l_inv = np.linalg.inv(np.array(spec["cameras"]["cam_left"]["K"], dtype=np.float64))
    R_l = np.array(spec["cameras"]["cam_left"]["R_world_to_cam"], dtype=np.float64)
    T_l = np.array(spec["cameras"]["cam_left"]["T_world_to_cam_mm"], dtype=np.float64)
    C_l = -R_l.T @ T_l

    frames_r = load_gray_video(assets_dir / spec["cameras"]["cam_right"]["video_file"])
    frames_l = load_gray_video(assets_dir / spec["cameras"]["cam_left"]["video_file"])
    n_frames, h_img, w_img = frames_r.shape

    bg_r = np.median(frames_r[::5], axis=0).astype(np.float32)
    bg_l = np.median(frames_l[::5], axis=0).astype(np.float32)

    anchors = spec["frame_0_anchors"]
    r_t0 = [tuple(anchors["cam_right_labeled_uv"][uid]) for uid in UAV_IDS]
    det_keys = sorted(anchors["cam_left_unlabeled_uv"].keys())
    l_pool = [tuple(anchors["cam_left_unlabeled_uv"][dk]) for dk in det_keys]

    # 1. Solve frame-0 cross-view stereo bijection via minimum 2-view epipolar reprojection residual
    best_perm = min(
        itertools.permutations(range(4)),
        key=lambda perm: sum(triangulate_2view(P_r, P_l, r_t0[i], l_pool[perm[i]])[1] for i in range(4)),
    )
    t0_assignment = {UAV_IDS[i]: det_keys[best_perm[i]] for i in range(4)}
    l_t0 = [l_pool[best_perm[i]] for i in range(4)]

    # 2. Initialize 3D trajectories and frame-0 appearance templates for hover/pad persistence
    traj_3d = np.zeros((4, 3, n_frames), dtype=np.float64)
    vel_3d = np.zeros((4, 3), dtype=np.float64)
    coast_streak = [0, 0, 0, 0]
    pos_r = list(r_t0)
    pos_l = list(l_t0)
    tpl_r = []
    tpl_l = []
    for i in range(4):
        Xi, _ = triangulate_2view(P_r, P_l, pos_r[i], pos_l[i])
        traj_3d[i, :, 0] = Xi
        cx_r, cy_r = int(round(r_t0[i][0])), int(round(r_t0[i][1]))
        cx_l, cy_l = int(round(l_t0[i][0])), int(round(l_t0[i][1]))
        tpl_r.append(frames_r[0, cy_r - 12 : cy_r + 13, cx_r - 18 : cx_r + 19].copy())
        tpl_l.append(frames_l[0, cy_l - 12 : cy_l + 13, cx_l - 18 : cx_l + 19].copy())

    kernel = np.ones((9, 13), np.uint8)

    for t in range(1, n_frames):
        # Extract moving foreground centroids in both cameras
        blobs = {}
        for tag, frm, bg in [("r", frames_r[t], bg_r), ("l", frames_l[t], bg_l)]:
            diff = np.abs(frm.astype(np.float32) - bg)
            mask = cv2.morphologyEx((diff > 20.0).astype(np.uint8), cv2.MORPH_CLOSE, kernel)
            n_cc, lab, st, _ = cv2.connectedComponentsWithStats(mask)
            b_list = []
            for bi in range(1, n_cc):
                area = st[bi, cv2.CC_STAT_AREA]
                if 25 <= area <= 9000:
                    x0, y0, bw, bh, _ = st[bi]
                    sub_d = diff[y0 : y0 + bh, x0 : x0 + bw] * (lab[y0 : y0 + bh, x0 : x0 + bw] == bi)
                    s = float(sub_d.sum())
                    if s > 0:
                        yy, xx = np.mgrid[y0 : y0 + bh, x0 : x0 + bw]
                        b_list.append((float((xx * sub_d).sum() / s), float((yy * sub_d).sum() / s)))
            blobs[tag] = b_list

        X_pred = traj_3d[:, :, t - 1] + 0.75 * vel_3d

        # Pool A: epipolar-consistent 3D moving stereo detections
        cand_3d = []
        for uvr in blobs["r"]:
            for uvl in blobs["l"]:
                Xb, rep = triangulate_2view(P_r, P_l, uvr, uvl)
                if rep < 20.0 and -2500.0 <= Xb[0] <= 2500.0 and -3500.0 <= Xb[1] <= 3500.0 and 0.0 <= Xb[2] <= 3000.0:
                    cand_3d.append((Xb, rep, uvr, uvl, "moving"))

        # Pool B: stationary/hovering frame-0 template lock when UAV has not vacated its initial region
        for i in range(4):
            if np.linalg.norm(traj_3d[i, :, t - 1] - traj_3d[i, :, 0]) < 180.0:
                still_there = True
                uvs_hold = {}
                for tag, frm, uv0, tpl in [
                    ("r", frames_r[t], r_t0[i], tpl_r[i]),
                    ("l", frames_l[t], l_t0[i], tpl_l[i]),
                ]:
                    cx0, cy0 = int(round(uv0[0])), int(round(uv0[1]))
                    patch_now = frm[cy0 - 12 : cy0 + 13, cx0 - 18 : cx0 + 19].astype(np.float32)
                    if np.mean(np.abs(patch_now - tpl.astype(np.float32))) > 11.0:
                        still_there = False
                    sx0 = max(0, min(w_img - 53, cx0 - 26))
                    sy0 = max(0, min(h_img - 37, cy0 - 18))
                    res = cv2.matchTemplate(frm[sy0 : sy0 + 37, sx0 : sx0 + 53], tpl, cv2.TM_CCOEFF_NORMED)
                    _, mval, _, mloc = cv2.minMaxLoc(res)
                    if mval < 0.76:
                        still_there = False
                    uvs_hold[tag] = (sx0 + mloc[0] + 18.0, sy0 + mloc[1] + 12.0)
                if still_there:
                    Xh, reph = triangulate_2view(P_r, P_l, uvs_hold["r"], uvs_hold["l"])
                    cand_3d.append((Xh, reph, uvs_hold["r"], uvs_hold["l"], f"hold_{i}"))

        # Pool C: single-camera (`cam_left`) monocular ray-depth continuation when UAV exits `cam_right` FOV, plus pure coast fallback
        for i in range(4):
            pl_pred = P_l @ np.append(X_pred[i], 1.0)
            ul_p, vl_p = pl_pred[0] / pl_pred[2], pl_pred[1] / pl_pred[2]
            near_l = [b for b in blobs["l"] if math.hypot(b[0] - ul_p, b[1] - vl_p) < 65.0]
            if near_l:
                bl = min(near_l, key=lambda b: math.hypot(b[0] - ul_p, b[1] - vl_p))
                ray_c = K_l_inv @ np.array([bl[0], bl[1], 1.0])
                ray_w = R_l.T @ (ray_c / np.linalg.norm(ray_c))
                prev_depth = float(np.linalg.norm(X_pred[i] - C_l))
                X_mono = C_l + prev_depth * ray_w
                cand_3d.append((X_mono, 4.0, pos_r[i], bl, f"mono_{i}"))
            cand_3d.append((X_pred[i], 0.0, pos_r[i], pos_l[i], f"coast_{i}"))

        top_cands = []
        for i in range(4):
            gate_mm = min(1200.0, 440.0 + 40.0 * coast_streak[i])
            scored = []
            for c_idx, (Xc, rep, uvr, uvl, tag) in enumerate(cand_3d):
                if tag.startswith("hold_") and tag != f"hold_{i}":
                    continue
                if tag.startswith("mono_") and tag != f"mono_{i}":
                    continue
                if tag.startswith("coast_") and tag != f"coast_{i}":
                    continue
                d3 = float(np.linalg.norm(Xc - X_pred[i]))
                if tag == f"coast_{i}":
                    cost = min(980.0, 360.0 + 25.0 * coast_streak[i])
                elif tag == f"mono_{i}":
                    cost = d3 + 210.0
                elif tag == f"hold_{i}":
                    cost = d3 + 6.0 * rep + 65.0
                elif d3 > gate_mm:
                    continue
                else:
                    cost = d3 + 6.0 * rep
                scored.append((cost, c_idx))
            scored.sort()
            top_cands.append(scored[:5])

        best_tot = 1e18
        best_choice = None
        for ch in itertools.product(*top_cands):
            idxs = [c_idx for _, c_idx in ch]
            if len(set(idxs)) < 4:
                continue
            Xs_ch = [cand_3d[idx][0] for idx in idxs]
            if any(np.linalg.norm(Xs_ch[a] - Xs_ch[b]) < 250.0 for a, b in itertools.combinations(range(4), 2)):
                continue
            tot = sum(cost for cost, _ in ch)
            if tot < best_tot:
                best_tot = tot
                best_choice = idxs

        new_X = np.zeros((4, 3), dtype=np.float64)
        for i in range(4):
            Xc, rep, uvr, uvl, tag_chosen = cand_3d[best_choice[i]]
            new_X[i] = Xc
            pos_r[i], pos_l[i] = uvr, uvl
            if tag_chosen.startswith("coast_"):
                coast_streak[i] += 1
            else:
                coast_streak[i] = 0
        vel_3d = 0.5 * vel_3d + 0.5 * (new_X - traj_3d[:, :, t - 1])
        traj_3d[:, :, t] = new_X

    checkpoints_out = {}
    for qf in spec["query_frames"]:
        pos_dict = {}
        zs = []
        for i, uid in enumerate(UAV_IDS):
            xyz = traj_3d[i, :, qf]
            pos_dict[uid] = [round(float(xyz[0]), 2), round(float(xyz[1]), 2), round(float(xyz[2]), 2)]
            zs.append((float(xyz[2]), uid))
        zs.sort(reverse=True)
        checkpoints_out[str(qf)] = {
            "positions_3d_mm": pos_dict,
            "altitude_order_high_to_low": [uid for _, uid in zs],
        }

    f0, f1 = spec["net_displacement_frames"]
    disp_out = {
        UAV_IDS[i]: round(float(np.linalg.norm(traj_3d[i, :, f1] - traj_3d[i, :, f0])), 2)
        for i in range(4)
    }

    answer = {
        "t0_cam_left_assignment": t0_assignment,
        "checkpoints": checkpoints_out,
        "net_displacement_mm": disp_out,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(answer, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", type=Path, default=Path("/workspace/assets"))
    ap.add_argument("--out", type=Path, default=Path("/workspace/answer.json"))
    args = ap.parse_args()
    solve(args.assets, args.out)

PY
