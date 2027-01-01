#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"

"$py_bin" - "$workspace" <<'PY'
from __future__ import annotations
import json
import math
import sys
from pathlib import Path
import cv2
import numpy as np

WORKSPACE = Path(sys.argv[1])
MANIFEST_PATH = WORKSPACE / "formations.json"
OUT_PATH = WORKSPACE / "answer.json"

FW, FH = 48, 64
HANN = np.outer(np.hanning(FH), np.hanning(FW)).astype(np.float32)
_yy, _xx = np.mgrid[0:FH, 0:FW]
_dy = np.minimum(_yy, FH - _yy)
_dx = np.minimum(_xx, FW - _xx)
Y_GAUSS = np.exp(-0.5 * ((_dx / 2.0) ** 2 + (_dy / 2.4) ** 2)).astype(np.float32)
YF = np.fft.rfft2(Y_GAUSS)
LK_PARAMS = dict(
    winSize=(19, 19),
    maxLevel=3,
    criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 18, 0.03),
)


def hungarian_max(S: np.ndarray) -> tuple[int, ...]:
    cost = float(S.max()) - S.astype(np.float64) + 1.0
    n = cost.shape[0]
    u = np.zeros(n + 1, dtype=np.float64)
    v = np.zeros(n + 1, dtype=np.float64)
    p = np.zeros(n + 1, dtype=np.int64)
    way = np.zeros(n + 1, dtype=np.int64)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = np.full(n + 1, 1e18, dtype=np.float64)
        used = np.zeros(n + 1, dtype=bool)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = 1e18
            j1 = 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1, j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    ans = [0] * n
    for j in range(1, n + 1):
        ans[p[j] - 1] = j - 1
    return tuple(ans)


def read_video_frames(path: Path) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {path}")
    frames: list[np.ndarray] = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    cap.release()
    if len(frames) < 2:
        raise RuntimeError(f"Video too short: {path}")
    return frames


def extract_dcf_feat(
    lab: np.ndarray,
    fgs: np.ndarray,
    cx: float,
    cy: float,
    rw: float,
    rh: float,
) -> np.ndarray:
    sx = rw / float(FW)
    sy = rh / float(FH)
    M = np.array(
        [[1.0 / sx, 0.0, -(cx - 0.5 * rw) / sx], [0.0, 1.0 / sy, -(cy - 0.5 * rh) / sy]],
        dtype=np.float32,
    )
    lp = cv2.warpAffine(lab, M, (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    fp = cv2.warpAffine(fgs, M, (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    L = lp[:, :, 0] / 255.0
    a = (lp[:, :, 1] - 128.0) / 128.0
    b = (lp[:, :, 2] - 128.0) / 128.0
    gx = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)
    feat = np.stack([L, a, b, gx, gy, 1.3 * fp], axis=0)
    feat -= feat.mean(axis=(1, 2), keepdims=True)
    feat *= HANN[None, :, :]
    return feat


def prep_dcf_ctx(frames: list[np.ndarray]) -> tuple[list[np.ndarray], list[np.ndarray]]:
    n = len(frames)
    labs = [cv2.cvtColor(f, cv2.COLOR_BGR2LAB) for f in frames]
    bg = np.median(np.stack(frames[:: max(1, n // 25)], axis=0), axis=0).astype(np.float32)
    fg_maps = [
        np.clip((np.max(np.abs(f.astype(np.float32) - bg), axis=2) - 12.0) / 38.0, 0.0, 1.0).astype(np.float32)
        for f in frames
    ]
    return labs, fg_maps


def dcf_score_matrix(
    labs: list[np.ndarray],
    fg_maps: list[np.ndarray],
    t0: int,
    t1: int,
    boxes0: list[list[float]],
    boxes1: list[list[float]],
) -> np.ndarray:
    L = t1 - t0 + 1
    H, W = fg_maps[0].shape
    k = len(boxes0)
    yy_f, xx_f = np.mgrid[0:FH, 0:FW]
    med_w0 = float(np.median([b[2] for b in boxes0]))
    med_h0 = float(np.median([b[3] for b in boxes0]))
    med_w1 = float(np.median([b[2] for b in boxes1]))
    med_h1 = float(np.median([b[3] for b in boxes1]))

    def one_pass(init_boxes: list[list[float]], reverse: bool) -> np.ndarray:
        seq_idx = list(range(t1, t0 - 1, -1)) if reverse else list(range(t0, t1 + 1))
        sw_tgt = (med_w0 / med_w1) if reverse else (med_w1 / med_w0)
        sh_tgt = (med_h0 / med_h1) if reverse else (med_h1 / med_h0)
        tracks = []
        for x, y, w, h in init_boxes:
            cx, cy = x + 0.5 * w, y + 0.5 * h
            rw, rh = max(60.0, 2.3 * w), max(90.0, 1.7 * h)
            fm = extract_dcf_feat(labs[seq_idx[0]], fg_maps[seq_idx[0]], cx, cy, rw, rh)
            XF = np.fft.rfft2(fm, axes=(1, 2))
            A0 = np.conj(XF) * YF[None, :, :]
            B0 = np.sum(np.real(XF * np.conj(XF)), axis=0)
            tracks.append(
                {
                    "cx": cx,
                    "cy": cy,
                    "w0": w,
                    "h0": h,
                    "w": w,
                    "h": h,
                    "rw0": rw,
                    "rh0": rh,
                    "rw": rw,
                    "rh": rh,
                    "vx": 0.0,
                    "vy": 0.0,
                    "A": A0.copy(),
                    "B": B0.copy(),
                    "occ": 0,
                }
            )
        traj = np.zeros((L, k, 2), dtype=np.float32)
        for i, tr in enumerate(tracks):
            traj[seq_idx[0] - t0, i] = (tr["cx"], tr["cy"])

        for step in range(1, L):
            alpha = step / float(max(1, L - 1))
            cur_sw = 1.0 + alpha * (sw_tgt - 1.0)
            cur_sh = 1.0 + alpha * (sh_tgt - 1.0)
            for tr in tracks:
                tr["w"] = tr["w0"] * cur_sw
                tr["h"] = tr["h0"] * cur_sh
                tr["rw"] = tr["rw0"] * cur_sw
                tr["rh"] = tr["rh0"] * cur_sh
            t = seq_idx[step]
            lab, fgs = labs[t], fg_maps[t]
            pred_x = [tr["cx"] + tr["vx"] for tr in tracks]
            pred_y = [tr["cy"] + tr["vy"] for tr in tracks]
            resps, psrs0 = [], []
            for i, tr in enumerate(tracks):
                fm = extract_dcf_feat(lab, fgs, pred_x[i], pred_y[i], tr["rw"], tr["rh"])
                ZF = np.fft.rfft2(fm, axes=(1, 2))
                rs = np.fft.fftshift(np.fft.irfft2(np.sum(tr["A"] * ZF, axis=0) / (tr["B"] + 0.015), s=(FH, FW)))
                py, px = divmod(int(np.argmax(rs)), FW)
                pk = float(rs[py, px])
                m = np.ones((FH, FW), dtype=bool)
                m[max(0, py - 3) : min(FH, py + 4), max(0, px - 3) : min(FW, px + 4)] = False
                resps.append(rs)
                psrs0.append((pk - float(rs[m].mean())) / (float(rs[m].std()) + 1e-6))

            order = sorted(range(k), key=lambda i: -(pred_y[i] + 0.5 * tracks[i]["h"] + 12.0 * min(psrs0[i], 15.0)))
            nx, ny, placed = [0.0] * k, [0.0] * k, []
            for i in order:
                tr = tracks[i]
                rs = resps[i].copy()
                cand_x = pred_x[i] + (xx_f - FW // 2) * (tr["rw"] / FW)
                cand_y = pred_y[i] + (yy_f - FH // 2) * (tr["rh"] / FH)
                for j in placed:
                    rs[
                        (np.abs(cand_x - nx[j]) < 0.40 * (tr["w"] + tracks[j]["w"]))
                        & (np.abs(cand_y - ny[j]) < 0.40 * (tr["h"] + tracks[j]["h"]))
                    ] = -1e9
                py, px = divmod(int(np.argmax(rs)), FW)
                pk = float(resps[i][py, px])
                m = np.ones((FH, FW), dtype=bool)
                m[max(0, py - 3) : min(FH, py + 4), max(0, px - 3) : min(FW, px + 4)] = False
                psr = (pk - float(resps[i][m].mean())) / (float(resps[i][m].std()) + 1e-6)
                cx_c = pred_x[i] + (px - FW // 2) * (tr["rw"] / FW)
                cy_c = pred_y[i] + (py - FH // 2) * (tr["rh"] / FH)
                if psr < 5.2:
                    nx[i], ny[i] = pred_x[i], pred_y[i]
                    tr["occ"] += 1
                else:
                    dd = math.hypot(cx_c - pred_x[i], cy_c - pred_y[i])
                    if dd > 28.0:
                        cx_c = pred_x[i] + (cx_c - pred_x[i]) * (28.0 / dd)
                        cy_c = pred_y[i] + (cy_c - pred_y[i]) * (28.0 / dd)
                    nx[i], ny[i] = cx_c, cy_c
                    tr["occ"] = 0
                nx[i] = float(np.clip(nx[i], 10.0, W - 10.0))
                ny[i] = float(np.clip(ny[i], 10.0, H - 10.0))
                placed.append(i)

            for i, tr in enumerate(tracks):
                sx, sy = nx[i] - tr["cx"], ny[i] - tr["cy"]
                tr["cx"], tr["cy"] = nx[i], ny[i]
                traj[t - t0, i] = (nx[i], ny[i])
                iso = all(
                    (i == j)
                    or (
                        abs(nx[i] - nx[j]) > 0.65 * (tr["w"] + tracks[j]["w"])
                        or abs(ny[i] - ny[j]) > 0.65 * (tr["h"] + tracks[j]["h"])
                    )
                    for j in range(k)
                )
                if iso and tr["occ"] == 0:
                    tr["vx"] = 0.55 * tr["vx"] + 0.45 * sx
                    tr["vy"] = 0.55 * tr["vy"] + 0.45 * sy
                    fn = extract_dcf_feat(lab, fgs, nx[i], ny[i], tr["rw"], tr["rh"])
                    XF = np.fft.rfft2(fn, axes=(1, 2))
                    tr["A"] = 0.88 * tr["A"] + 0.12 * (np.conj(XF) * YF[None, :, :])
                    tr["B"] = 0.88 * tr["B"] + 0.12 * np.sum(np.real(XF * np.conj(XF)), axis=0)
                elif tr["occ"] > 15:
                    tr["vx"] *= 0.92
                    tr["vy"] *= 0.92
        return traj

    F = one_pass(boxes0, False)
    B = one_pass(boxes1, True)
    vF = F[1:] - F[:-1]
    vB = B[1:] - B[:-1]
    ts = np.linspace(0.0, 1.0, L)
    w_t = 0.4 + 1.0 * np.sin(np.pi * ts)
    S = np.zeros((k, k), dtype=np.float64)
    for i in range(k):
        for j in range(k):
            d = np.linalg.norm(F[:, i] - B[:, j], axis=1)
            dv = np.linalg.norm(vF[:, i] - vB[:, j], axis=1)
            S[i, j] = float(np.mean(w_t * np.exp(-0.5 * (d / 24.0) ** 2))) + 0.35 * float(
                np.mean(np.exp(-0.5 * (dv / 10.0) ** 2))
            )
    return S


def seed_unoccluded_cloud(
    idx: int,
    boxes: list[list[float]],
    offsets: list[tuple[float, float]],
    W: int,
    H: int,
) -> np.ndarray:
    x, y, w, h = boxes[idx]
    cx, cy = x + 0.5 * w + offsets[idx][0], y + 0.5 * h + offsets[idx][1]
    bx0, by0 = cx - 0.5 * w, cy - 0.5 * h
    foot_i = by0 + h
    xs = np.linspace(max(2.0, bx0 + 0.14 * w), min(W - 3.0, bx0 + 0.86 * w), 8)
    ys = np.linspace(max(2.0, by0 + 0.08 * h), min(H - 3.0, by0 + 0.88 * h), 12)
    gx, gy = np.meshgrid(xs, ys)
    pts = np.stack([gx.ravel(), gy.ravel()], axis=1).astype(np.float32)
    keep = np.ones(len(pts), dtype=bool)
    for j, (xj, yj, wj, hj) in enumerate(boxes):
        if j == idx:
            continue
        cxj, cyj = xj + 0.5 * wj + offsets[j][0], yj + 0.5 * hj + offsets[j][1]
        if cyj + 0.5 * hj > foot_i + 4.0:
            in_j = (
                (np.abs(pts[:, 0] - cxj) < 0.38 * wj)
                & (pts[:, 1] > cyj - 0.44 * hj)
                & (pts[:, 1] < cyj + 0.46 * hj)
            )
            keep &= ~in_j
    if int(keep.sum()) >= 8:
        return pts[keep]
    ys_top = np.linspace(max(2.0, by0 + 0.05 * h), min(H - 3.0, by0 + 0.32 * h), 5)
    gxt, gyt = np.meshgrid(xs, ys_top)
    return np.stack([gxt.ravel(), gyt.ravel()], axis=1).astype(np.float32)


def klt_score_matrix(
    grays: list[np.ndarray],
    t0: int,
    t1: int,
    boxes0: list[list[float]],
    boxes1: list[list[float]],
) -> np.ndarray:
    L = t1 - t0 + 1
    k = len(boxes0)
    H, W = grays[0].shape

    def propagate(init_boxes: list[list[float]], reverse: bool) -> np.ndarray:
        idxs = list(range(t1, t0 - 1, -1)) if reverse else list(range(t0, t1 + 1))
        traj = np.zeros((L, k, 2), dtype=np.float32)
        offsets = [(0.0, 0.0)] * k
        v_est = np.zeros((k, 2), dtype=np.float32)
        for i, (x, y, w, h) in enumerate(init_boxes):
            traj[idxs[0] - t0, i] = (x + 0.5 * w, y + 0.5 * h)
        clouds = [seed_unoccluded_cloud(i, init_boxes, offsets, W, H) for i in range(k)]

        for step in range(1, L):
            ta, tb = idxs[step - 1], idxs[step]
            ga, gb = grays[ta], grays[tb]
            order = sorted(range(k), key=lambda i: -(init_boxes[i][1] + init_boxes[i][3] + offsets[i][1]))
            placed_occ = []
            new_offsets = list(offsets)
            for i in order:
                pts = clouds[i]
                w, h = init_boxes[i][2], init_boxes[i][3]
                p_in = pts.reshape(-1, 1, 2)
                p_nxt, st1, _ = cv2.calcOpticalFlowPyrLK(ga, gb, p_in, None, **LK_PARAMS)
                p_bck, st2, _ = cv2.calcOpticalFlowPyrLK(gb, ga, p_nxt, None, **LK_PARAMS)
                good = (
                    (st1.ravel() == 1)
                    & (st2.ravel() == 1)
                    & (np.linalg.norm((p_in - p_bck).reshape(-1, 2), axis=1) < 1.8)
                )
                p1 = p_nxt.reshape(-1, 2)
                for ox, oy, ow, oh, ovx, ovy in placed_occ:
                    in_occ = (np.abs(p1[:, 0] - ox) < 0.38 * ow) & (np.abs(p1[:, 1] - oy) < 0.42 * oh)
                    disp_i = p1 - pts
                    d_occ = np.linalg.norm(disp_i - np.array([ovx, ovy]), axis=1)
                    d_slf = np.linalg.norm(disp_i - v_est[i], axis=1)
                    good = good & (~(in_occ & (d_occ + 0.5 < d_slf)))
                if int(good.sum()) >= 5:
                    disps = p1[good] - pts[good]
                    med_d = np.median(disps, axis=0)
                    coh = np.linalg.norm(disps - med_d, axis=1) < max(6.0, 0.20 * max(w, h))
                    step_d = (np.median(disps[coh], axis=0) if int(coh.sum()) >= 3 else med_d).astype(np.float32)
                    v_est[i] = 0.40 * v_est[i] + 0.60 * step_d
                else:
                    step_d = v_est[i]
                    v_est[i] *= 0.90
                cx = float(np.clip(init_boxes[i][0] + 0.5 * w + offsets[i][0] + float(step_d[0]), 8.0, W - 8.0))
                cy = float(np.clip(init_boxes[i][1] + 0.5 * h + offsets[i][1] + float(step_d[1]), 8.0, H - 8.0))
                new_offsets[i] = (cx - (init_boxes[i][0] + 0.5 * w), cy - (init_boxes[i][1] + 0.5 * h))
                traj[tb - t0, i] = (cx, cy)
                placed_occ.append((cx, cy, w, h, float(step_d[0]), float(step_d[1])))
            offsets = new_offsets
            clouds = [seed_unoccluded_cloud(i, init_boxes, offsets, W, H) for i in range(k)]
        return traj

    F = propagate(boxes0, False)
    B = propagate(boxes1, True)
    vF = F[1:] - F[:-1]
    vB = B[1:] - B[:-1]
    ts = np.linspace(0.0, 1.0, L)
    w_t = 0.4 + 1.0 * np.sin(np.pi * ts)
    S = np.zeros((k, k), dtype=np.float64)
    for i in range(k):
        for j in range(k):
            d = np.linalg.norm(F[:, i] - B[:, j], axis=1)
            dv = np.linalg.norm(vF[:, i] - vB[:, j], axis=1)
            S[i, j] = float(np.mean(w_t * np.exp(-0.5 * (d / 22.0) ** 2))) + 0.35 * float(
                np.mean(np.exp(-0.5 * (dv / 9.0) ** 2))
            )
    return S


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    out = {"clips": {}}

    for clip in manifest["clips"]:
        cid = clip["clip_id"]
        frames = read_video_frames(WORKSPACE / clip["clip_path"])
        grays = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
        labs, fgs = prep_dcf_ctx(frames)

        a_keys = sorted(clip["start_athletes"].keys(), key=lambda s: int(s[1:]))
        b_keys = sorted(clip["end_boxes"].keys(), key=lambda s: int(s[1:]))
        k = len(a_keys)

        # Build sequence of keyframe stages: (frame_index, boxes_list)
        stages: list[tuple[int, list[list[float]]]] = [
            (0, [clip["start_athletes"][ak] for ak in a_keys])
        ]
        for ck in clip["intermediate_checkpoints"]:
            stages.append((int(ck["frame_index"]), ck["unlabeled_boxes"]))
        stages.append((len(frames) - 1, [clip["end_boxes"][bk] for bk in b_keys]))

        # cur_box_for_a[i] = index of box at current stage belonging to start athlete a_keys[i]
        cur_box_for_a = list(range(k))
        ckpt_orders: dict[str, list[str]] = {}

        for s_idx in range(len(stages) - 1):
            t0, boxes0 = stages[s_idx]
            t1, boxes1 = stages[s_idx + 1]
            S = klt_score_matrix(grays, t0, t1, boxes0, boxes1) + 0.85 * dcf_score_matrix(
                labs, fgs, t0, t1, boxes0, boxes1
            )
            perm = hungarian_max(S)  # box u at t0 -> box perm[u] at t1
            cur_box_for_a = [perm[cur_box_for_a[i]] for i in range(k)]

            if s_idx < len(stages) - 2:
                lr_a = sorted(
                    range(k),
                    key=lambda i: (boxes1[cur_box_for_a[i]][0] + 0.5 * boxes1[cur_box_for_a[i]][2], i),
                )
                ckpt_orders[str(t1)] = [a_keys[i] for i in lr_a]

        end_boxes_list = stages[-1][1]
        id_map = {a_keys[i]: b_keys[cur_box_for_a[i]] for i in range(k)}
        end_order = [
            a_keys[i]
            for i in sorted(
                range(k),
                key=lambda i: (end_boxes_list[cur_box_for_a[i]][0] + 0.5 * end_boxes_list[cur_box_for_a[i]][2], i),
            )
        ]
        out["clips"][cid] = {
            "identity_mapping": id_map,
            "checkpoint_left_to_right_orders": ckpt_orders,
            "end_left_to_right_order": end_order,
        }

    OUT_PATH.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
PY
