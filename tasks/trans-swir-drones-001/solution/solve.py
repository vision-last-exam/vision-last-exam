"""Blind non-ML SWIR physics & global min-cost path-cover oracle for `trans-swir-drones-001`.

Operates solely on `/workspace/clip_01.mp4` .. `/workspace/clip_12.mp4` without
any per-clip parameters, pretrained weights, or external data:
  1. Bit-exact grayscale decoding via `ffmpeg -pix_fmt gray`.
  2. Automatic static textured-clutter segmentation (trees/buildings vs smooth sky)
     and sky-drift estimation to select dual temporal/spatial detection regimes:
     - Temporal channel: per-pixel median + 1/16-scale 2D-median illumination
       normalization (homomorphic ratio in dense canopies, additive cloud plane
       in sky), normalized by per-pixel temporal MAD; blazing specular targets
       (> 115) isolated from moderate-contrast drone bodies so bright airplane
       rims never fuse with nearby dark drones.
     - Spatial channel: 1/4-scale 2D-median local background subtraction (zero
       halo rings) with outer-ring compactness gating to capture hovering drones
       and cloud-drifting targets.
  3. Stage 1 pure dt=1 tracklets with crossing-break detection and kinematic
     head/tail outlier trimming.
  4. Stage 2 global min-cost disjoint path cover (`linear_sum_assignment` on an
     N x 2N matrix) using bidirectional constant-velocity extrapolation and
     object-area consistency, followed by rigid co-moving multirotor part fusion.
  5. Stage 3 full-span persistence filtering, straight trans-frame fixed-wing
     aircraft rejection (`disp > 540 px` & `straightness > 0.96`), and static
     artifact rejection.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment


def get_ffmpeg() -> str:
    ff = os.environ.get("VLE_FFMPEG") or shutil.which("ffmpeg")
    if ff:
        return ff
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def decode_gray_bitexact(mp4_path: Path, ffmpeg: str) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(mp4_path))
    w = int(round(cap.get(cv2.CAP_PROP_FRAME_WIDTH)))
    h = int(round(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    cap.release()
    raw = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True,
        check=True,
    ).stdout
    fsz = h * w
    n_fr = len(raw) // fsz
    return [np.frombuffer(raw[k * fsz : (k + 1) * fsz], dtype=np.uint8).reshape(h, w) for k in range(n_fr)]


def eval_anchor(pts: list[tuple[int, float, float]], k: int, w: int, h: int) -> list[float]:
    ts = [p[0] for p in pts]
    xs = [p[1] for p in pts]
    ys = [p[2] for p in pts]
    if k <= ts[0]:
        sub = pts[: min(5, len(pts))]
        if len(sub) >= 2:
            st = np.array([p[0] for p in sub], float)
            dt = st - st.mean()
            den = float(np.dot(dt, dt)) + 1e-6
            vx = float(np.dot(dt, np.array([p[1] for p in sub]) - np.mean([p[1] for p in sub])) / den)
            vy = float(np.dot(dt, np.array([p[2] for p in sub]) - np.mean([p[2] for p in sub])) / den)
            x, y = xs[0] + vx * (k - ts[0]), ys[0] + vy * (k - ts[0])
        else:
            x, y = xs[0], ys[0]
    elif k >= ts[-1]:
        sub = pts[-min(5, len(pts)) :]
        if len(sub) >= 2:
            st = np.array([p[0] for p in sub], float)
            dt = st - st.mean()
            den = float(np.dot(dt, dt)) + 1e-6
            vx = float(np.dot(dt, np.array([p[1] for p in sub]) - np.mean([p[1] for p in sub])) / den)
            vy = float(np.dot(dt, np.array([p[2] for p in sub]) - np.mean([p[2] for p in sub])) / den)
            x, y = xs[-1] + vx * (k - ts[-1]), ys[-1] + vy * (k - ts[-1])
        else:
            x, y = xs[-1], ys[-1]
    else:
        x = float(np.interp(k, ts, xs))
        y = float(np.interp(k, ts, ys))
    return [
        round(float(np.clip(x, 0.0, w - 0.01)), 2),
        round(float(np.clip(y, 0.0, h - 0.01)), 2),
    ]


def track_swir_clip(mp4_path: Path, ffmpeg: str) -> list[dict]:
    imgs = decode_gray_bitexact(mp4_path, ffmpeg)
    stack = np.stack(imgs, axis=0).astype(np.float32)
    T, H, W = stack.shape
    med = np.median(stack, axis=0)

    # Static textured-clutter mask (trees, cranes, buildings — preserves isolated hovering drones)
    med_s = cv2.GaussianBlur(med, (0, 0), 1.6)
    gmag = np.hypot(
        cv2.Sobel(med_s, cv2.CV_32F, 1, 0, ksize=3),
        cv2.Sobel(med_s, cv2.CV_32F, 0, 1, ksize=3),
    )
    raw_clut = (cv2.boxFilter((gmag > 22.0).astype(np.float32), -1, (61, 61)) > 0.08).astype(np.uint8)
    n_c, clab, cstats, _ = cv2.connectedComponentsWithStats(raw_clut)
    clutter = np.zeros((H, W), np.uint8)
    for i in range(1, n_c):
        a = cstats[i, cv2.CC_STAT_AREA]
        x0, y0 = cstats[i, cv2.CC_STAT_LEFT], cstats[i, cv2.CC_STAT_TOP]
        w, h = cstats[i, cv2.CC_STAT_WIDTH], cstats[i, cv2.CC_STAT_HEIGHT]
        if a > 35000 or ((x0 <= 2 or y0 <= 2 or x0 + w >= W - 2 or y0 + h >= H - 2) and a > 10000):
            clutter[clab == i] = 1
    clutter = cv2.dilate(clutter, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    smooth_mask = clutter == 0
    smooth_frac = float(smooth_mask.mean())

    # Illumination-normalized temporal residual stack
    med_off = med + 20.0
    s16_stack = np.empty((T, H // 16, W // 16), np.float32)
    tp_s_all = np.empty_like(stack)
    for t in range(T):
        if smooth_frac < 0.25:
            r16 = cv2.resize((stack[t] + 20.0) / med_off, (W // 16, H // 16), interpolation=cv2.INTER_AREA)
            L_s = cv2.resize(cv2.medianBlur(r16.astype(np.float32), 5), (W, H), interpolation=cv2.INTER_LINEAR)
            res = stack[t] - (L_s * med_off - 20.0)
            s16 = cv2.resize(res, (W // 16, H // 16), interpolation=cv2.INTER_AREA)
            s16_stack[t] = s16
            bg_tp = cv2.resize(cv2.medianBlur(s16, 5), (W, H), interpolation=cv2.INTER_LINEAR)
            tp_s_all[t] = cv2.GaussianBlur(res - bg_tp, (0, 0), 1.2)
        else:
            tp = stack[t] - med
            s16 = cv2.resize(tp, (W // 16, H // 16), interpolation=cv2.INTER_AREA)
            s16_stack[t] = s16
            bg_tp = cv2.resize(cv2.medianBlur(s16, 5), (W, H), interpolation=cv2.INTER_LINEAR)
            tp_s_all[t] = cv2.GaussianBlur(tp - bg_tp, (0, 0), 1.2)
    mad_t = np.median(np.abs(tp_s_all), axis=0) * 1.4826

    sm16 = cv2.resize(smooth_mask.astype(np.uint8), (W // 16, H // 16), interpolation=cv2.INTER_NEAREST) > 0
    bg_drift = float(np.median(np.std(s16_stack, axis=0)[sm16])) if sm16.any() else 0.0
    use_tp_in_sky = bg_drift < 2.0
    min_neg = np.clip(0.28 * med, 3.4, 13.0)
    hi_dil_k = np.ones((11, 11), np.uint8)
    swaying_clut = (clutter > 0) & (smooth_frac < 0.25)

    all_dets = []
    for t in range(T):
        im_s = cv2.GaussianBlur(stack[t], (0, 0), 0.9)
        tp_s = tp_s_all[t]
        z_tp = tp_s / np.maximum(mad_t, 0.65)

        q = cv2.resize(imgs[t], (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        bg_sp = cv2.resize(cv2.medianBlur(q, 11).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        sp_s = (im_s - bg_sp) * smooth_mask
        mad_sp = float(np.median(np.abs(sp_s[smooth_mask]))) * 1.4826 if smooth_mask.any() else 5.0
        z_sp = sp_s / max(mad_sp, 1.3)
        tp_valid = np.ones((H, W), bool) if use_tp_in_sky else (clutter > 0)

        raw = []
        # Temporal Channel A2 (blazing bright > 115) isolated before A1 so plane rims never fuse with drones
        bw_tp_hi = tp_valid & (mad_t < 10.0) & (z_tp > 5.8) & (tp_s > 115.0) & (~swaying_clut | (z_tp > 8.5))
        hi_rim = (
            cv2.dilate(bw_tp_hi.astype(np.uint8), hi_dil_k).astype(bool)
            if bw_tp_hi.any()
            else np.zeros((H, W), bool)
        )
        bw_calm = (
            (~swaying_clut)
            & tp_valid
            & (mad_t < 10.0)
            & (((-z_tp > 5.8) & (-tp_s > min_neg)) | ((~hi_rim) & (z_tp > 5.8) & (tp_s > 15.0) & (tp_s <= 115.0)))
        )
        bw_sway = (
            swaying_clut
            & (mad_t < 10.0)
            & (((-z_tp > 8.0) & (-tp_s > 38.0)) | ((~hi_rim) & (z_tp > 8.0) & (tp_s > 38.0) & (tp_s <= 115.0)))
        )
        bw_tp_body = bw_calm | bw_sway

        for tag, bw, resp, cl_k in [
            (0, bw_tp_body, np.abs(z_tp), (5, 29)),
            (1, bw_tp_hi, z_tp, (5, 21)),
        ]:
            if not bw.any():
                continue
            b8 = cv2.morphologyEx(bw.astype(np.uint8), cv2.MORPH_CLOSE, np.ones(cl_k, np.uint8))
            n_cc, lab, stats, _ = cv2.connectedComponentsWithStats(b8)
            for i in range(1, n_cc):
                area = stats[i, cv2.CC_STAT_AREA]
                w, h = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
                if area < 12 or area > 25000 or w > 260 or h > 180:
                    continue
                x0, y0 = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP]
                cx, cy = x0 + w / 2.0, y0 + h / 2.0
                m = lab[y0 : y0 + h, x0 : x0 + w] == i
                pk_z = float(resp[y0 : y0 + h, x0 : x0 + w][m].max())
                if swaying_clut[int(cy), int(cx)] and (area < 35 or pk_z < 14.0):
                    continue
                if pk_z < 8.0:
                    continue
                raw.append((cx, cy, w, h, area, pk_z, tag, "tp"))

        # Spatial Channel B (2D median background, outer-ring isolated) in smooth sky
        for pol in (-1, +1):
            a_thr = min_neg if pol == -1 else 15.0
            bw_sp = smooth_mask & (pol * z_sp > 7.5) & (pol * sp_s > np.maximum(a_thr, 22.0))
            if not bw_sp.any():
                continue
            b8 = cv2.morphologyEx(bw_sp.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 15), np.uint8))
            resp_sp = pol * z_sp
            sig_img = pol * sp_s
            n_cc, lab, stats, _ = cv2.connectedComponentsWithStats(b8)
            for i in range(1, n_cc):
                area = stats[i, cv2.CC_STAT_AREA]
                w, h = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
                if area < 8 or area > 22000 or w > 260 or h > 180:
                    continue
                x0, y0 = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP]
                m = lab[y0 : y0 + h, x0 : x0 + w] == i
                pk_z = float(resp_sp[y0 : y0 + h, x0 : x0 + w][m].max())
                if pk_z < 9.5:
                    continue
                pk_a = float(sig_img[y0 : y0 + h, x0 : x0 + w][m].max())
                rx0, ry0 = max(0, x0 - 9), max(0, y0 - 9)
                rx1, ry1 = min(W, x0 + w + 9), min(H, y0 + h + 9)
                ring_q75 = float(np.percentile(sig_img[ry0:ry1, rx0:rx1], 75))
                if pk_a < 22.0 or (pk_a - ring_q75) < 16.0 or (w * h > 7000 and area / (w * h) < 0.15):
                    continue
                tag = pol if not use_tp_in_sky else (1 if (pol == 1 and pk_a > 115.0) else 0)
                raw.append((x0 + w / 2.0, y0 + h / 2.0, w, h, area, pk_z, tag, "sp"))

        raw.sort(key=lambda d: (0 if d[7] == "tp" else 1, -d[5]))
        kept = []
        for d in raw:
            dup = False
            for k in kept:
                if d[6] != k[6]:
                    continue
                if np.hypot(d[0] - k[0], d[1] - k[1]) < 18.0:
                    dup = True
                    break
                if d[7] == "sp" and k[7] == "tp":
                    if abs(d[0] - k[0]) <= k[2] * 0.5 + 12.0 and abs(d[1] - k[1]) <= k[3] * 0.5 + 12.0:
                        dup = True
                        break
            if not dup:
                kept.append(d)
        all_dets.append(kept)

    # STAGE 1: Pure dt=1 tracklets with converging-crossing breaks
    avg_dets_clip = float(np.mean([len(d) for d in all_dets]))
    clutter_scene = smooth_frac < 0.15
    tracklets, active = [], []
    for t, dets in enumerate(all_dets):
        preds = [(tr["pts"][-1][1] + tr["vx"], tr["pts"][-1][2] + tr["vy"]) for tr in active]
        tr_cross = [False] * len(active)
        for i in range(len(active)):
            if len(active[i]["pts"]) < 2:
                continue
            for k in range(i + 1, len(active)):
                if len(active[k]["pts"]) < 2 or active[i]["pol"] != active[k]["pol"]:
                    continue
                dv = np.hypot(active[i]["vx"] - active[k]["vx"], active[i]["vy"] - active[k]["vy"])
                if dv > 3.5 and np.hypot(preds[i][0] - preds[k][0], preds[i][1] - preds[k][1]) < 40.0:
                    tr_cross[i] = tr_cross[k] = True

        matched_t, matched_d = set(), set()
        if active and dets:
            cost = np.full((len(active), len(dets)), 1e6)
            for i, tr in enumerate(active):
                if tr_cross[i]:
                    continue
                px, py = preds[i]
                spd = np.hypot(tr["vx"], tr["vy"])
                if (avg_dets_clip <= 5.5 or clutter_scene) and use_tp_in_sky:
                    gate = 125.0
                else:
                    gate = min(max(30.0, 1.6 * spd + 20.0), 95.0) if len(tr["pts"]) > 1 else 60.0
                for j, d in enumerate(dets):
                    if d[6] != tr["pol"]:
                        continue
                    dist = np.hypot(d[0] - px, d[1] - py)
                    if dist <= gate:
                        size_pen = 5.0 * abs(np.log((d[2] * d[3] + 80.0) / (tr["area"] + 80.0)))
                        cost[i, j] = dist + size_pen
            ri, ci = linear_sum_assignment(cost)
            for r, c in zip(ri, ci):
                if cost[r, c] < 1e5:
                    tr = active[r]
                    d = dets[c]
                    lx, ly = tr["pts"][-1][1], tr["pts"][-1][2]
                    if len(tr["pts"]) == 1:
                        tr["vx"], tr["vy"] = d[0] - lx, d[1] - ly
                    else:
                        tr["vx"] = 0.6 * (d[0] - lx) + 0.4 * tr["vx"]
                        tr["vy"] = 0.6 * (d[1] - ly) + 0.4 * tr["vy"]
                    tr["area"] = 0.25 * (d[2] * d[3]) + 0.75 * tr["area"]
                    tr["pts"].append((t, d[0], d[1], d[2], d[3], d[5]))
                    matched_t.add(r)
                    matched_d.add(c)
        new_active = []
        for i, tr in enumerate(active):
            if i in matched_t:
                new_active.append(tr)
            else:
                tracklets.append(tr)
        for j, d in enumerate(dets):
            if j not in matched_d:
                new_active.append(
                    {"pts": [(t, d[0], d[1], d[2], d[3], d[5])], "pol": d[6], "vx": 0.0, "vy": 0.0, "area": float(d[2] * d[3])}
                )
        active = new_active
    tracklets.extend(active)
    tracklets = [tr for tr in tracklets if len(tr["pts"]) >= 2]

    # Kinematic head/tail outlier trim (drops isolated 1-frame spurious jump >42 px & >3x median step)
    for tr in tracklets:
        pts = tr["pts"]
        if len(pts) >= 4:
            s0 = float(np.hypot(pts[1][1] - pts[0][1], pts[1][2] - pts[0][2]))
            med_next = float(
                np.median([np.hypot(pts[k + 1][1] - pts[k][1], pts[k + 1][2] - pts[k][2]) for k in range(1, min(4, len(pts) - 1))])
            )
            if s0 > 42.0 and s0 > 3.0 * max(med_next, 5.0):
                pts = pts[1:]
        if len(pts) >= 4:
            se = float(np.hypot(pts[-1][1] - pts[-2][1], pts[-1][2] - pts[-2][2]))
            med_prev = float(
                np.median([np.hypot(pts[k][1] - pts[k - 1][1], pts[k][2] - pts[k - 1][2]) for k in range(len(pts) - 2, max(0, len(pts) - 5), -1)])
            )
            if se > 42.0 and se > 3.0 * max(med_prev, 5.0):
                pts = pts[:-1]
        tr["pts"] = pts

    def end_vel(pts: list, at_end: bool = True) -> tuple[float, float]:
        if len(pts) < 2:
            return 0.0, 0.0
        sub = pts[-min(7, len(pts)) :] if at_end else pts[: min(7, len(pts))]
        ts = np.array([p[0] for p in sub], float)
        xs = np.array([p[1] for p in sub], float)
        ys = np.array([p[2] for p in sub], float)
        dt = ts - ts.mean()
        denom = float(np.dot(dt, dt)) + 1e-6
        return float(np.dot(dt, xs - xs.mean()) / denom), float(np.dot(dt, ys - ys.mean()) / denom)

    # STAGE 2: Global Min-Cost Disjoint Path Cover
    passes = [
        (6, 22.0, 6.0, True, 0),
        (16, 36.0, 8.0, True, 0),
    ]
    if (avg_dets_clip <= 5.5 or clutter_scene) and use_tp_in_sky:
        passes.append((18, 95.0, 26.0, False, -1))

    for max_gap, max_err_base, max_err_slope, use_vel, min_gap in passes:
        N = len(tracklets)
        if N < 2:
            break
        NO_LINK = 1000.0
        M = np.full((N, 2 * N), 1e9, dtype=np.float64)
        for i in range(N):
            M[i, N + i] = NO_LINK
        vels_end = [end_vel(tr["pts"], True) for tr in tracklets]
        vels_beg = [end_vel(tr["pts"], False) for tr in tracklets]
        areas = [float(np.median([p[3] * p[4] for p in tr["pts"]])) for tr in tracklets]
        for i in range(N):
            pA = tracklets[i]["pts"]
            tA0, tA1 = pA[0][0], pA[-1][0]
            if not use_vel and len(pA) < 5:
                continue
            vxA, vyA = vels_end[i]
            for j in range(N):
                if i == j or tracklets[i]["pol"] != tracklets[j]["pol"]:
                    continue
                pB = tracklets[j]["pts"]
                tB0, tB1 = pB[0][0], pB[-1][0]
                if not use_vel and len(pB) < 5:
                    continue
                gap = tB0 - tA1
                if gap < min_gap or gap > max_gap or tB1 <= tA1 or tB0 <= tA0:
                    continue
                if gap <= 0 and not ((tA0 <= 1 or len(pA) >= 5) and (tB1 >= T - 2 or len(pB) >= 5)):
                    continue
                vxB, vyB = vels_beg[j]
                g_eff = max(gap, 0)
                raw_d = np.hypot(pB[0][1] - pA[-1][1], pB[0][2] - pA[-1][2])
                if use_vel:
                    ef = np.hypot((pA[-1][1] + vxA * gap) - pB[0][1], (pA[-1][2] + vyA * gap) - pB[0][2])
                    eb = np.hypot((pB[0][1] - vxB * gap) - pA[-1][1], (pB[0][2] - vyB * gap) - pA[-1][2])
                    kin_err = 0.5 * (ef + eb)
                    vel_diff = np.hypot(vxA - vxB, vyA - vyB)
                    size_err = 14.0 * abs(np.log((areas[j] + 80.0) / (areas[i] + 80.0)))
                    if kin_err < max_err_base + max_err_slope * g_eff and raw_d < 70.0 + 48.0 * g_eff:
                        cost_ij = kin_err + 2.2 * vel_diff + size_err + 1.5 * g_eff
                        if cost_ij < NO_LINK:
                            M[i, j] = cost_ij
                else:
                    if gap < 0:
                        amap = {p[0]: (p[1], p[2]) for p in pA[-3:]}
                        bmap = {p[0]: (p[1], p[2]) for p in pB[:3]}
                        com = set(amap) & set(bmap)
                        if not com:
                            continue
                        raw_d = float(np.mean([np.hypot(amap[t][0] - bmap[t][0], amap[t][1] - bmap[t][1]) for t in com]))
                    size_err = 14.0 * abs(np.log((areas[j] + 80.0) / (areas[i] + 80.0)))
                    if raw_d < max_err_base + max_err_slope * g_eff:
                        cost_ij = raw_d + size_err + 4.0 * abs(gap)
                        if cost_ij < NO_LINK:
                            M[i, j] = cost_ij
        ri, ci = linear_sum_assignment(M)
        nxt, has_prev = {}, set()
        for r, c in zip(ri, ci):
            if c < N and M[r, c] < NO_LINK:
                nxt[r] = c
                has_prev.add(c)
        merged = []
        for i in range(N):
            if i in has_prev:
                continue
            by_t = {}
            pol = tracklets[i]["pol"]
            cur = i
            seen_c = set()
            while True:
                if cur in seen_c:
                    break
                seen_c.add(cur)
                for p in tracklets[cur]["pts"]:
                    if p[0] not in by_t or p[5] > by_t[p[0]][5]:
                        by_t[p[0]] = p
                if cur not in nxt:
                    break
                cur = nxt[cur]
            merged.append({"pts": [by_t[t] for t in sorted(by_t)], "pol": pol})
        tracklets = merged

    # STAGE 2.5: Rigid co-moving multirotor part merge before full-span filter
    tracklets = [tr for tr in tracklets if len(tr["pts"]) >= 6]
    tracklets.sort(key=lambda tr: (-len(tr["pts"]), -sum(p[5] for p in tr["pts"])))
    parent = list(range(len(tracklets)))

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    maps = [{p[0]: (p[1], p[2]) for p in tr["pts"]} for tr in tracklets]
    for i in range(len(tracklets)):
        for j in range(i + 1, len(tracklets)):
            if tracklets[i]["pol"] != tracklets[j]["pol"]:
                continue
            com = sorted(set(maps[i]) & set(maps[j]))
            if len(com) < 5:
                continue
            dxs = np.array([maps[i][t][0] - maps[j][t][0] for t in com])
            dys = np.array([maps[i][t][1] - maps[j][t][1] for t in com])
            p90x = float(np.percentile(np.abs(dxs), 90))
            p90y = float(np.percentile(np.abs(dys), 90))
            std_sep = float(np.hypot(np.std(dxs), np.std(dys)))
            ts_c = np.array(com, float)
            dt_c = ts_c - ts_c.mean()
            den_c = float(np.dot(dt_c, dt_c)) + 1e-6
            rvx = float(np.dot(dt_c, dxs - dxs.mean()) / den_c)
            rvy = float(np.dot(dt_c, dys - dys.mean()) / den_c)
            rel_v = float(np.hypot(rvx, rvy))
            if p90x < 65.0 and p90y < 26.0 and std_sep < 16.0 and rel_v < 2.2:
                ri_p, rj_p = find(i), find(j)
                if ri_p != rj_p:
                    parent[rj_p] = ri_p

    grp_map: dict[int, list] = {}
    for i, tr in enumerate(tracklets):
        grp_map.setdefault(find(i), []).append(tr)
    fused_trs = []
    for grp in grp_map.values():
        by_t = {}
        for tr in grp:
            for p in tr["pts"]:
                by_t.setdefault(p[0], []).append(p)
        pts = [
            (
                t,
                float(np.mean([v[1] for v in vs])),
                float(np.mean([v[2] for v in vs])),
                float(np.mean([v[3] for v in vs])),
                float(np.mean([v[4] for v in vs])),
                float(max(v[5] for v in vs)),
            )
            for t, vs in sorted(by_t.items())
        ]
        fused_trs.append({"pts": pts, "pol": grp[0]["pol"]})

    # STAGE 2.6: Post-fusion short gap closure for incomplete tracks
    if len(fused_trs) >= 2:
        N = len(fused_trs)
        NO_LINK = 1000.0
        M = np.full((N, 2 * N), 1e9, dtype=np.float64)
        for i in range(N):
            M[i, N + i] = NO_LINK
        for i in range(N):
            pA = fused_trs[i]["pts"]
            tA0, tA1 = pA[0][0], pA[-1][0]
            if tA0 <= 7 and tA1 >= T - 9:
                continue
            for j in range(N):
                if i == j or fused_trs[i]["pol"] != fused_trs[j]["pol"]:
                    continue
                pB = fused_trs[j]["pts"]
                tB0, tB1 = pB[0][0], pB[-1][0]
                if tB0 <= 7 and tB1 >= T - 9:
                    continue
                gap = tB0 - tA1
                if gap < 0 or gap > 10 or tB1 <= tA1 or tB0 <= tA0:
                    continue
                raw_d = np.hypot(pB[0][1] - pA[-1][1], pB[0][2] - pA[-1][2])
                if raw_d < 32.0 + 10.0 * gap:
                    M[i, j] = raw_d + 3.0 * gap
        ri, ci = linear_sum_assignment(M)
        nxt, has_prev = {}, set()
        for r, c in zip(ri, ci):
            if c < N and M[r, c] < NO_LINK:
                nxt[r] = c
                has_prev.add(c)
        merged2 = []
        for i in range(N):
            if i in has_prev:
                continue
            by_t = {}
            cur = i
            seen_c = set()
            while True:
                if cur in seen_c:
                    break
                seen_c.add(cur)
                for p in fused_trs[cur]["pts"]:
                    by_t.setdefault(p[0], []).append(p)
                if cur not in nxt:
                    break
                cur = nxt[cur]
            pts = [
                (t, float(np.mean([v[1] for v in vs])), float(np.mean([v[2] for v in vs])))
                for t, vs in sorted(by_t.items())
            ]
            merged2.append({"pts": pts})
        fused_trs = merged2
    else:
        fused_trs = [{"pts": [(p[0], p[1], p[2]) for p in tr["pts"]]} for tr in fused_trs]

    # STAGE 3: Full-span persistence + fixed-wing airplane rejection + static point rejection
    mid = T // 2
    out = []
    for tr in fused_trs:
        pts = tr["pts"]
        if pts[0][0] > 7 or pts[-1][0] < T - 9 or len(pts) < 0.58 * T:
            continue
        xs = np.array([p[1] for p in pts])
        ys = np.array([p[2] for p in pts])
        path = float(np.sum(np.hypot(np.diff(xs), np.diff(ys))))
        disp = float(np.hypot(xs[-1] - xs[0], ys[-1] - ys[0]))
        straight = disp / max(path, 1e-6)
        pos_std = float(np.hypot(np.std(xs), np.std(ys)))
        if disp > 540.0 and straight > 0.96:
            continue
        if pos_std < 2.6 and disp < 5.0:
            continue
        out.append({
            "start": eval_anchor(pts, 0, W, H),
            "mid": eval_anchor(pts, mid, W, H),
            "end": eval_anchor(pts, T - 1, W, H),
        })
    out.sort(key=lambda r: (r["start"][0], r["start"][1]))
    return out


def main() -> None:
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    ffmpeg = get_ffmpeg()
    clips_out: dict[str, list[dict]] = {}
    for mp4 in sorted(ws.glob("clip_*.mp4")):
        clips_out[mp4.stem] = track_swir_clip(mp4, ffmpeg)
    ans = {"clips": clips_out}
    (ws / "answer.json").write_text(json.dumps(ans, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
