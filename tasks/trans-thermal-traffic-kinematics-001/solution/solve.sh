#!/usr/bin/env bash
set -euo pipefail

export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

PYTHON_BIN="${VLE_PYTHON:-python3}"
WS_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
export VLE_WORKSPACE_DIR="${WS_DIR}"

"${PYTHON_BIN}" - <<'PY'
#!/usr/bin/env python3
"""Reference solver for trans-thermal-traffic-kinematics-001 (Method 1 — ZERO KLT code).

Algorithm (completely independent of sparse Shi-Tomasi/KLT optical flow):
1. Sensor FPN estimation (temporal median) + Horizontal-Strip 2D Normalized Cross-Correlation
   (cv2.matchTemplate TM_CCOEFF_NORMED with parabolic subpixel peak fitting) + RANSAC linear
   perspective gradient fit dx_bg(y) = a*y + b outside roadway_roi_xyxy.
2. Vertical-jitter-immune (+/-1 px minimum) multi-scale ground-stabilized symmetric difference
   gated against |I - FPN| to suppress horizontal shoulder/median pitch jitter and road markings.
3. Duration-saturated padded 3D lane-strip kymograph (t, x) slant-stack matching pursuit.
4. Velocity-coherent 3-frame median silhouette extraction + unclipped rigid-body ZNCC template
   tracking (cv2.matchTemplate) + Theil-Sen x-velocity and linear y-trajectory fit.
5. Physical-vehicle deduplication and duration-weighted Edie space-mean ground speed aggregation.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import cv2
import numpy as np

WS_DIR = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
CAL_PATH = WS_DIR / "roadway_calibration.json"
OUT_PATH = WS_DIR / "answer.json"
EXPORT_TRACKS_PATH = os.environ.get("VLE_EXPORT_TRACKS", "").strip()


def classify_regime(v_kmh: float) -> str:
    if v_kmh < 26.95:
        return "queued_jam"
    if v_kmh < 80.5:
        return "moderate_flow"
    return "free_flow"


def estimate_perspective_bg_ncc(
    grays: list[np.ndarray], road_roi: list[int], m_px: float, fps: float
) -> tuple[float, np.ndarray, np.ndarray, list[np.ndarray], float]:
    """FPN-subtracted horizontal-strip 2D NCC ego-motion with perspective gradient fit."""
    T, H, W = len(grays), grays[0].shape[0], grays[0].shape[1]
    rx1, ry1, rx2, ry2 = road_roi
    y_mid = 0.5 * (ry1 + ry2)
    fpn = np.median(np.stack(grays[::4], axis=0), axis=0).astype(np.float32)
    fg = [g.astype(np.float32) - fpn for g in grays]

    strip_h = 22
    strip_step = 14
    tx0, tx1 = 60, W - 60
    sx0, sx1 = 16, W - 16
    max_dy_s = 5
    step_t = 3

    band_ys = [
        y0
        for y0 in range(10, H - strip_h - 10, strip_step)
        if (y0 + strip_h <= ry1 - 8 or y0 >= ry2 + 8)
    ]
    by_list, bdx_list = [], []
    for y0 in band_ys:
        dxs_b = []
        sy0, sy1 = max(0, y0 - max_dy_s), min(H, y0 + strip_h + max_dy_s)
        for t in range(0, T - step_t, 5):
            tpl = fg[t][y0 : y0 + strip_h, tx0:tx1]
            if float(tpl.std()) < 1.2:
                continue
            srch = fg[t + step_t][sy0:sy1, sx0:sx1]
            res = cv2.matchTemplate(srch, tpl, cv2.TM_CCOEFF_NORMED)
            _, mx, _, (px, py) = cv2.minMaxLoc(res)
            if mx < 0.35:
                continue
            sub_x = float(px)
            if 0 < px < res.shape[1] - 1:
                a0, b0, c0 = float(res[py, px - 1]), float(res[py, px]), float(res[py, px + 1])
                den = a0 - 2.0 * b0 + c0
                if abs(den) > 1e-6:
                    sub_x += 0.5 * (a0 - c0) / den
            dx_f = (sx0 + sub_x - tx0) / step_t
            dy_f = (sy0 + py - y0) / step_t
            if abs(dy_f) < 2.0 and 0.25 < abs(dx_f) < 9.5:
                dxs_b.append(dx_f)
        if len(dxs_b) >= 8:
            vals = np.array(dxs_b, dtype=np.float64)
            cands = np.percentile(vals, np.linspace(5, 95, 25))
            dists = np.abs(vals[None, :] - cands[:, None]) <= 0.16
            best_m = dists[int(np.argmax(dists.sum(axis=1)))]
            if int(best_m.sum()) >= max(6, int(0.38 * len(vals))):
                by_list.append(y0 + 0.5 * strip_h)
                bdx_list.append(float(np.median(vals[best_m])))

    by = np.array(by_list, dtype=np.float64)
    bd = np.array(bdx_list, dtype=np.float64)
    best_inl, best_ab = None, (0.0, float(np.median(bd)) if len(bd) else 0.0)
    for i in range(len(by)):
        for j in range(i + 1, len(by)):
            if abs(by[j] - by[i]) < 55.0:
                continue
            a = (bd[j] - bd[i]) / (by[j] - by[i])
            if abs(a) > 0.0042:
                continue
            b = bd[i] - a * by[i]
            inl = np.abs(bd - (a * by + b)) <= 0.10
            if best_inl is None or int(inl.sum()) > int(best_inl.sum()):
                best_inl, best_ab = inl, (a, b)
    if best_inl is not None and int(best_inl.sum()) >= 3:
        a, b = np.polyfit(by[best_inl], bd[best_inl], 1)
    else:
        a, b = best_ab

    dx_mid = float(a * y_mid + b)
    drone_kmh = -dx_mid * fps * m_px * 3.6

    if best_inl is not None and int(best_inl.sum()) >= 2:
        inlier_y0s = [int(round(by[k] - 0.5 * strip_h)) for k in range(len(by)) if best_inl[k]]
    else:
        inlier_y0s = band_ys[:6]
    if len(inlier_y0s) > 6:
        idxs = np.linspace(0, len(inlier_y0s) - 1, 6, dtype=int)
        inlier_y0s = [inlier_y0s[k] for k in idxs]

    dxs = np.zeros(T - 1, dtype=np.float64)
    dys = np.zeros(T - 1, dtype=np.float64)
    tx0_1, tx1_1 = 36, W - 36
    pad_s = 12
    for t in range(T - 1):
        xs_t, ys_t = [], []
        for y0 in inlier_y0s:
            yc = y0 + 0.5 * strip_h
            dx_exp = a * yc + b
            sx0_1 = max(0, int(round(tx0_1 + dx_exp - pad_s)))
            sx1_1 = min(W, int(round(tx1_1 + dx_exp + pad_s)))
            sy0, sy1 = max(0, y0 - 4), min(H, y0 + strip_h + 4)
            tpl = fg[t][y0 : y0 + strip_h, tx0_1:tx1_1]
            if float(tpl.std()) < 1.2 or (sx1_1 - sx0_1) <= (tx1_1 - tx0_1) + 2:
                continue
            srch = fg[t + 1][sy0:sy1, sx0_1:sx1_1]
            res = cv2.matchTemplate(srch, tpl, cv2.TM_CCOEFF_NORMED)
            _, mx, _, (px, py) = cv2.minMaxLoc(res)
            if mx < 0.35:
                continue
            sub_x = float(px)
            if 0 < px < res.shape[1] - 1:
                a0, b0, c0 = float(res[py, px - 1]), float(res[py, px]), float(res[py, px + 1])
                den = a0 - 2.0 * b0 + c0
                if abs(den) > 1e-6:
                    sub_x += 0.5 * (a0 - c0) / den
            dx_val = (sx0_1 + sub_x - tx0_1) + a * (y_mid - yc)
            dy_val = sy0 + py - y0
            if abs(dy_val) < 3.5 and abs(dx_val - dx_mid) < 2.2:
                xs_t.append(dx_val)
                ys_t.append(dy_val)
        if xs_t:
            dxs[t] = float(np.median(xs_t))
            dys[t] = float(np.median(ys_t))
        else:
            dxs[t] = dxs[t - 1] if t > 0 else dx_mid
            dys[t] = dys[t - 1] if t > 0 else 0.0
    return drone_kmh, dxs, dys, fg, float(a)


def jitter_immune_motion_residual(
    fg_full: list[np.ndarray], road_roi: list[int], dxs: np.ndarray, dys: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Vertical-jitter-immune (+/-1 px) ground-stabilized symmetric difference gated with |I - FPN|."""
    T = len(fg_full)
    rx1, ry1, rx2, ry2 = road_roi
    rw, rh = rx2 - rx1, ry2 - ry1
    H, W = fg_full[0].shape
    cum_x = np.concatenate([[0.0], np.cumsum(dxs)])
    cum_y = np.concatenate([[0.0], np.cumsum(dys)])

    sm = [cv2.GaussianBlur(f, (5, 3), 0.8) for f in fg_full]
    roi_sm = np.stack([f[ry1:ry2, rx1:rx2] for f in sm], axis=0)
    sym_e = np.zeros((T, rh, rw), dtype=np.float32)

    base_x = np.arange(rx1, rx2, dtype=np.float32)[None, :]
    base_y = np.arange(ry1, ry2, dtype=np.float32)[:, None]

    def warp_jitter_diff(t_src: int, t_dst: int) -> np.ndarray:
        dx = np.float32(cum_x[t_src] - cum_x[t_dst])
        dy = np.float32(cum_y[t_src] - cum_y[t_dst])
        mx = np.broadcast_to(base_x + dx, (rh, rw)).astype(np.float32)
        my = np.broadcast_to(base_y + dy, (rh, rw)).astype(np.float32)
        valid = (mx >= 1.0) & (mx <= W - 2.0) & (my >= 2.0) & (my <= H - 3.0)
        cur = roi_sm[t_dst]
        w0 = cv2.remap(sm[t_src], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        dmin = np.abs(cur - w0)
        for dj in (-1.0, 1.0):
            wj = cv2.remap(sm[t_src], mx, my + np.float32(dj), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            dmin = np.minimum(dmin, np.abs(cur - wj))
        return np.where(valid, dmin, np.nan)

    for dt in (6, 16, 28):
        for t in range(T):
            diffs = []
            if t - dt >= 0:
                diffs.append(warp_jitter_diff(t - dt, t))
            if t + dt < T:
                diffs.append(warp_jitter_diff(t + dt, t))
            if len(diffs) == 2:
                both = (~np.isnan(diffs[0])) & (~np.isnan(diffs[1]))
                only0 = (~np.isnan(diffs[0])) & np.isnan(diffs[1])
                only1 = np.isnan(diffs[0]) & (~np.isnan(diffs[1]))
                d_comb = np.zeros((rh, rw), dtype=np.float32)
                d_comb[both] = np.minimum(diffs[0][both], diffs[1][both])
                d_comb[only0] = diffs[0][only0] * 0.70
                d_comb[only1] = diffs[1][only1] * 0.70
            elif len(diffs) == 1:
                d_comb = np.where(np.isnan(diffs[0]), 0.0, diffs[0] * 0.70).astype(np.float32)
            else:
                continue
            sym_e[t] = np.maximum(sym_e[t], d_comb)

    energy = np.minimum(sym_e, np.abs(roi_sm))
    return energy, cum_x, cum_y


def track_clip_kymograph_zncc(
    grays: list[np.ndarray], road_roi: list[int], m_px: float, fps: float
) -> tuple[float, float, list[dict]]:
    T, H, W = len(grays), grays[0].shape[0], grays[0].shape[1]
    rx1, ry1, rx2, ry2 = road_roi
    rw, rh = rx2 - rx1, ry2 - ry1
    lane_px = 3.6576 / m_px
    kmh_per_pxf = fps * m_px * 3.6

    drone_kmh, dxs, dys, fg_full, persp_a = estimate_perspective_bg_ncc(grays, road_roi, m_px, fps)
    is_oblique_top = abs(persp_a) >= 0.0013 and 0.5 * (ry1 + ry2) < 220
    y_lane_px = (0.58 * lane_px) if is_oblique_top else (0.90 * lane_px)

    energy, cum_x, cum_y = jitter_immune_motion_residual(fg_full, road_roi, dxs, dys)
    med_e = float(np.median(energy))
    tau_lo = max(2.0, 1.8 * med_e)
    tau_hi = max(8.0, 4.5 * med_e)
    F_img = np.clip((energy - tau_lo) / max(1.0, tau_hi - tau_lo), 0.0, 1.0).astype(np.float32)

    min_gx = int(np.floor(np.min(-cum_x))) - 2
    max_gx = int(np.ceil(np.max(rw - cum_x))) + 2
    cw = max_gx - min_gx
    ds = 2
    cw_ds = (cw + ds - 1) // ds
    rw_ds = rw // ds

    F_stab = np.zeros((T, rh, cw_ds), dtype=np.float32)
    M_stab = np.zeros((T, cw_ds), dtype=np.float32)
    for t in range(T):
        ox = int(round(-cum_x[t])) - min_gx
        row_ds = cv2.resize(F_img[t], (rw_ds, rh), interpolation=cv2.INTER_AREA)
        ox_ds = max(0, ox // ds)
        w_ds = min(rw_ds, cw_ds - ox_ds)
        if w_ds > 0:
            F_stab[t, :, ox_ds : ox_ds + w_ds] = row_ds[:, :w_ds]
            M_stab[t, ox_ds : ox_ds + w_ds] = 1.0

    max_v_ds = (148.0 / kmh_per_pxf) / ds
    pad_ds = int(np.ceil(max_v_ds * (T / 2.0))) + 4
    acc_w = cw_ds + 2 * pad_ds

    ts_sub = np.arange(0, T, 2)
    t_c = ts_sub.astype(np.float32) - (T / 2.0)
    M_sub = M_stab[ts_sub]
    med_dx_bg = float(np.median(dxs))

    strip_h = max(8, int(round(0.36 * y_lane_px)))
    strip_step = max(3, int(round(0.10 * y_lane_px)))
    y_centers = list(range(strip_h // 2 + 2, rh - strip_h // 2 - 2, strip_step))
    if not y_centers:
        y_centers = [rh // 2]

    strips_init = np.stack(
        [F_stab[ts_sub, max(0, yc - strip_h // 2) : min(rh, yc + strip_h // 2 + 1), :].mean(axis=1) for yc in y_centers],
        axis=0,
    )
    best_all = (-1.0, 1.0, 60.0)
    for sgn_try in (1.0, -1.0):
        for v_kmh in range(10, 146, 4):
            v_pxf = sgn_try * (v_kmh / kmh_per_pxf)
            v_img_est = v_pxf + med_dx_bg
            if abs(v_img_est) < 1.3:
                continue
            v_ds = v_pxf / ds
            min_cnt = max(6, int(np.ceil(0.45 * rw / max(2.0, abs(v_img_est)) / 2.0)))
            shifts = np.round(v_ds * t_c).astype(int)
            acc = np.zeros((len(y_centers), acc_w), dtype=np.float32)
            cnt = np.zeros(acc_w, dtype=np.float32)
            for ti in range(len(ts_sub)):
                off = pad_ds - int(shifts[ti])
                acc[:, off : off + cw_ds] += strips_init[:, ti, :]
                cnt[off : off + cw_ds] += M_sub[ti]
            valid = cnt >= min_cnt
            if np.any(valid):
                wt = np.minimum(1.0, cnt[valid] / 12.0)
                sc = float(np.max((acc[:, valid] / np.maximum(1.0, cnt[valid])[None, :]) * wt[None, :]))
                if sc > best_all[0]:
                    best_all = (sc, sgn_try, float(v_kmh))
    sgn, v_mode_kmh = best_all[1], best_all[2]

    v_lo_kmh = max(10.0, min(0.45 * v_mode_kmh, v_mode_kmh - 30.0))
    v_hi_kmh = min(144.0, max(v_mode_kmh * 1.90, v_mode_kmh + 52.0))
    step_v = 2.0 if v_mode_kmh < 45.0 else 3.0
    v_grid_kmh = np.arange(v_lo_kmh, v_hi_kmh + 0.5, step_v)
    v_grid_ds = sgn * (v_grid_kmh / kmh_per_pxf) / ds

    work_F = F_stab.copy()
    work_img = F_img.copy()

    def best_ridge(WF: np.ndarray):
        strips = np.stack(
            [WF[ts_sub, max(0, yc - strip_h // 2) : min(rh, yc + strip_h // 2 + 1), :].mean(axis=1) for yc in y_centers],
            axis=0,
        )
        n_s = len(y_centers)
        best_val = 0.0
        best_params = None
        for vi, v_ds in enumerate(v_grid_ds):
            v_pxf = sgn * (v_grid_kmh[vi] / kmh_per_pxf)
            v_img_est = v_pxf + med_dx_bg
            if abs(v_img_est) < 1.3:
                continue
            min_cnt = max(5, int(np.ceil(0.32 * rw / max(2.0, abs(v_img_est)) / 2.0)))
            shifts = np.round(v_ds * t_c).astype(int)
            acc = np.zeros((n_s, acc_w), dtype=np.float32)
            cnt = np.zeros(acc_w, dtype=np.float32)
            for ti in range(len(ts_sub)):
                off = pad_ds - int(shifts[ti])
                acc[:, off : off + cw_ds] += strips[:, ti, :]
                cnt[off : off + cw_ds] += M_sub[ti]
            valid = cnt >= min_cnt
            if not np.any(valid):
                continue
            full_cnt = rw / max(2.0, abs(v_img_est)) / 2.0
            span_wt = np.minimum(1.0, cnt[valid] / max(5.0, 0.70 * full_cnt))
            norm = (acc[:, valid] / np.maximum(1.0, cnt[valid])[None, :]) * (0.85 + 0.15 * span_wt[None, :])
            mx_flat = int(np.argmax(norm))
            mx_val = float(norm.ravel()[mx_flat])
            if mx_val > best_val:
                si, xi_v = divmod(mx_flat, norm.shape[1])
                x0_ds = int(np.where(valid)[0][xi_v]) - pad_ds
                best_val = mx_val
                best_params = (y_centers[si], x0_ds, float(v_grid_kmh[vi]))
        return best_val, best_params

    raw_tracks = []
    for _it in range(32):
        val, params = best_ridge(work_F)
        if params is None or val < 0.20:
            break
        yc_roi, x0_ds, v_init_kmh = params
        v_init_pxf = sgn * (v_init_kmh / kmh_per_pxf)

        x_img_line = (x0_ds * ds + min_gx) + v_init_pxf * (np.arange(T) - T / 2.0) + cum_x
        in_roi = (x_img_line >= 4.0) & (x_img_line <= rw - 4.0)
        y_lo = max(0, int(round(yc_roi - 0.36 * y_lane_px)))
        y_hi = min(rh, int(round(yc_roi + 0.36 * y_lane_px)))

        f_scores = np.zeros(T, dtype=np.float32)
        for t in np.where(in_roi)[0]:
            xc = int(round(x_img_line[t]))
            xl, xr = max(0, xc - 16), min(rw, xc + 17)
            if xr > xl:
                f_scores[t] = float(work_img[t, y_lo:y_hi, xl:xr].mean())

        active_ts = np.where(f_scores >= 0.15)[0]
        if len(active_ts) < 7:
            for t in np.where(in_roi)[0]:
                xs_d = int(round(x0_ds + (v_init_pxf / ds) * (t - T / 2.0)))
                if 0 <= xs_d < cw_ds:
                    work_F[t, y_lo:y_hi, max(0, xs_d - 10) : min(cw_ds, xs_d + 11)] = 0.0
            continue

        margin_x = max(32.0, min(0.24 * rw, 2.0 / m_px))
        inner_ts = [t for t in active_ts if margin_x <= x_img_line[t] <= rw - margin_x]
        if not inner_ts:
            inner_ts = active_ts.tolist()
        t0 = max(inner_ts, key=lambda t: float(f_scores[t]) - 0.0005 * abs(x_img_line[t] - 0.5 * rw))

        xc0 = int(round(x_img_line[t0]))
        band_y0 = max(0, int(round(yc_roi - 0.44 * y_lane_px)))
        band_y1 = min(rh, int(round(yc_roi + 0.44 * y_lane_px)))
        y_acc = np.zeros(band_y1 - band_y0, dtype=np.float32)
        for dt_p in (-1, 0, 1):
            tp = t0 + dt_p
            if 0 <= tp < T:
                xcp = int(round(x_img_line[tp]))
                xl, xr = max(0, xcp - 18), min(rw, xcp + 19)
                if xr > xl:
                    y_acc += work_img[tp, band_y0:band_y1, xl:xr].mean(axis=1)
        if y_acc.max() > 1e-4:
            y_norm = y_acc / y_acc.max()
            pk = int(np.argmax(y_norm))
            yt_loc = pk
            while yt_loc > 0 and y_norm[yt_loc - 1] >= 0.28 and (pk - yt_loc) < int(0.36 * y_lane_px):
                yt_loc -= 1
            yb_loc = pk
            while yb_loc < len(y_norm) - 1 and y_norm[yb_loc + 1] >= 0.28 and (yb_loc - pk) < int(0.36 * y_lane_px):
                yb_loc += 1
            yt_v, yb_v = band_y0 + yt_loc, band_y0 + yb_loc + 1
            yc_ref = 0.5 * (yt_v + yb_v)
        else:
            yc_ref = float(yc_roi)
            yt_v = max(0, int(round(yc_ref - 0.25 * y_lane_px)))
            yb_v = min(rh, int(round(yc_ref + 0.25 * y_lane_px)))

        by0 = max(0, int(round(yc_ref - 0.28 * y_lane_px)))
        by1 = min(rh, int(round(yc_ref + 0.28 * y_lane_px)))

        profs = []
        for dt_p in (-1, 0, 1):
            tp = t0 + dt_p
            if 0 <= tp < T:
                sh = int(round((v_init_pxf + med_dx_bg) * dt_p))
                p_raw = work_img[tp, by0:by1, :].mean(axis=0)
                p_al = np.zeros(rw, dtype=np.float32)
                if sh == 0:
                    p_al[:] = p_raw
                elif 0 < sh < rw:
                    p_al[: rw - sh] = p_raw[sh:]
                elif -rw < sh < 0:
                    p_al[-sh:] = p_raw[: rw + sh]
                profs.append(p_al)
        x_prof = np.median(np.stack(profs, axis=0), axis=0) if len(profs) >= 2 else work_img[t0, by0:by1, :].mean(axis=0)

        gap_max_px = int(round(1.6 / m_px))
        s_lo, s_hi = max(0, xc0 - 22), min(rw, xc0 + 23)
        if s_hi > s_lo and x_prof[s_lo:s_hi].max() >= 0.20:
            xc0 = s_lo + int(np.argmax(x_prof[s_lo:s_hi]))
        pk_val = float(x_prof[xc0])
        veh_thr = max(0.24, 0.34 * pk_val)
        xl_v, last_on = xc0, xc0
        for x in range(xc0, -1, -1):
            if x_prof[x] >= veh_thr:
                xl_v = last_on = x
            elif last_on - x > gap_max_px:
                break
        xr_v, last_on = xc0, xc0
        for x in range(xc0, rw):
            if x_prof[x] >= veh_thr:
                xr_v = last_on = x
            elif x - last_on > gap_max_px:
                break
        max_len_px = int(round(20.0 / m_px))
        if xr_v - xl_v > max_len_px:
            xl_v = max(xl_v, xc0 - max_len_px // 2)
            xr_v = min(xr_v, xc0 + max_len_px // 2)

        xs_seg = np.arange(xl_v, xr_v + 1, dtype=np.float64)
        ws_seg = np.maximum(0.0, x_prof[xl_v : xr_v + 1].astype(np.float64) - 0.5 * veh_thr)
        veh_xc0 = float(np.sum(xs_seg * ws_seg) / np.sum(ws_seg)) if float(ws_seg.sum()) > 1e-6 else 0.5 * (xl_v + xr_v)

        # Use contrast-weighted full-vehicle centroid directly (no peak-jump offset on long semi-trucks!)
        core_dx = 0.0

        y_col = work_img[t0, band_y0:band_y1, xl_v : xr_v + 1].mean(axis=1)
        if y_col.max() > 1e-4:
            y_on = np.where(y_col >= 0.30 * y_col.max())[0]
            if len(y_on) >= 3:
                yt_v = band_y0 + int(y_on[0])
                yb_v = band_y0 + int(y_on[-1]) + 1
            ys_seg = np.arange(yt_v, yb_v, dtype=np.float64)
            wy_seg = np.maximum(0.0, y_col[yt_v - band_y0 : yb_v - band_y0].astype(np.float64))
            veh_yc0 = float(np.sum(ys_seg * wy_seg) / np.sum(wy_seg)) if float(wy_seg.sum()) > 1e-6 else 0.5 * (yt_v + yb_v)
        else:
            veh_yc0 = 0.5 * (yt_v + yb_v)

        bw_raw = max(24, xr_v - xl_v + 1)
        bh_raw = max(14, yb_v - yt_v + 1)
        tpl_w = max(28, min(116, bw_raw + 8))
        tpl_h = max(16, min(int(round(0.72 * y_lane_px)), bh_raw + 6))

        tx0_i = max(rx1 + 2, min(rx2 - tpl_w - 2, int(round(rx1 + veh_xc0 - 0.5 * tpl_w))))
        ty0_i = max(ry1 + 1, min(ry2 - tpl_h - 1, int(round(ry1 + veh_yc0 - 0.5 * tpl_h))))
        tpl = grays[t0][ty0_i : ty0_i + tpl_h, tx0_i : tx0_i + tpl_w].astype(np.float32)
        if tpl.size == 0 or float(tpl.std()) < 1.5:
            for t in range(T):
                xs_d = int(round(x0_ds + (v_init_pxf / ds) * (t - T / 2.0)))
                if 0 <= xs_d < cw_ds:
                    work_F[t, by0:by1, max(0, xs_d - 12) : min(cw_ds, xs_d + 13)] = 0.0
            continue

        off_xc = (rx1 + veh_xc0) - (tx0_i + 0.5 * tpl_w)
        off_yc = (ry1 + veh_yc0) - (ty0_i + 0.5 * tpl_h)

        def zncc_walk(step_dir: int):
            pts = []
            cx, cy = tx0_i + 0.5 * tpl_w, ty0_i + 0.5 * tpl_h
            t = t0
            vx_est = v_init_pxf
            while True:
                tn = t + step_dir
                if tn < 0 or tn >= T:
                    break
                dt_i = min(t, tn)
                pred_x = cx + step_dir * (vx_est + dxs[dt_i])
                pred_y = cy + step_dir * dys[dt_i]
                if pred_x - 0.5 * tpl_w < rx1 + 1 or pred_x + 0.5 * tpl_w > rx2 - 1:
                    break
                sx0_w = max(0, int(round(pred_x - 0.5 * tpl_w - 14)))
                sx1_w = min(W, int(round(pred_x + 0.5 * tpl_w + 14)))
                sy0_w = max(0, int(round(pred_y - 0.5 * tpl_h - 5)))
                sy1_w = min(H, int(round(pred_y + 0.5 * tpl_h + 5)))
                if sx1_w - sx0_w <= tpl_w + 1 or sy1_w - sy0_w <= tpl_h + 1:
                    break
                patch = grays[tn][sy0_w:sy1_w, sx0_w:sx1_w].astype(np.float32)
                res = cv2.matchTemplate(patch, tpl, cv2.TM_CCOEFF_NORMED)
                _, mx, _, (px, py) = cv2.minMaxLoc(res)
                if mx < 0.46:
                    break
                sub_x = float(px)
                if 0 < px < res.shape[1] - 1:
                    a0, b0, c0 = float(res[py, px - 1]), float(res[py, px]), float(res[py, px + 1])
                    den = a0 - 2.0 * b0 + c0
                    if abs(den) > 1e-6:
                        sub_x += 0.5 * (a0 - c0) / den
                cx = sx0_w + sub_x + 0.5 * tpl_w
                cy = sy0_w + py + 0.5 * tpl_h
                pts.append((tn, cx + off_xc, cy + off_yc, mx))
                if len(pts) >= 4:
                    p_prev = pts[-4]
                    td = tn - p_prev[0]
                    if td != 0:
                        vx_est = ((cx + off_xc - cum_x[tn]) - (p_prev[1] - cum_x[p_prev[0]])) / td
                t = tn
            return pts

        zncc_pts = sorted(zncc_walk(-1) + [(t0, rx1 + veh_xc0, ry1 + veh_yc0, 1.0)] + zncc_walk(+1))
        med_corr = float(np.median([p[3] for p in zncc_pts])) if len(zncc_pts) > 1 else 0.0

        if len(zncc_pts) >= 7:
            ts_z = np.array([p[0] for p in zncc_pts], dtype=np.float64)
            xs_z = np.array([p[1] - cum_x[p[0]] for p in zncc_pts], dtype=np.float64)
            ys_z = np.array([p[2] - cum_y[p[0]] for p in zncc_pts], dtype=np.float64)
            slopes = [
                (xs_z[j] - xs_z[i]) / (ts_z[j] - ts_z[i])
                for i in range(len(ts_z))
                for j in range(i + 1, len(ts_z))
                if ts_z[j] - ts_z[i] >= 3
            ]
            v_gnd = float(np.median(slopes)) if slopes else v_init_pxf
            x_stab_0 = float(np.median(xs_z - v_gnd * ts_z))
            yslopes = [
                (ys_z[j] - ys_z[i]) / (ts_z[j] - ts_z[i])
                for i in range(len(ts_z))
                for j in range(i + 1, len(ts_z))
                if ts_z[j] - ts_z[i] >= 4
            ]
            vy_gnd = float(np.clip(np.median(yslopes), -1.2, 1.2)) if yslopes else 0.0
            y_stab_0 = float(np.median(ys_z - vy_gnd * ts_z))
        else:
            v_gnd = v_init_pxf
            vy_gnd = 0.0
            x_stab_0 = (rx1 + veh_xc0) - cum_x[t0] - v_gnd * t0
            y_stab_0 = (ry1 + veh_yc0) - cum_y[t0]

        full_traj = []
        core_traj = []
        fg_p80s = []
        fg_active = 0
        half_w, half_h = 0.5 * bw_raw, 0.5 * bh_raw
        z_map = {p[0]: (p[1], p[2]) for p in zncc_pts}
        for t in range(T):
            xc_t = z_map[t][0] if t in z_map else (x_stab_0 + v_gnd * t + cum_x[t])
            yc_t = z_map[t][1] if t in z_map else (y_stab_0 + vy_gnd * t + cum_y[t])
            if rx1 <= xc_t <= rx2 and ry1 <= yc_t <= ry2:
                xr_l = max(0, int(round(xc_t - rx1 - half_w)))
                xr_r = min(rw, int(round(xc_t - rx1 + half_w)))
                yr_t = max(0, int(round(yc_t - ry1 - half_h)))
                yr_b = min(rh, int(round(yc_t - ry1 + half_h)))
                patch_f = F_img[t, yr_t:yr_b, xr_l:xr_r]
                p80 = float(np.percentile(patch_f, 80)) if patch_f.size > 0 else 0.0
                if t in z_map or p80 >= 0.22:
                    full_traj.append((t, float(xc_t), float(yc_t)))
                    core_traj.append((t, float(np.clip(xc_t + core_dx, rx1, rx2)), float(yc_t)))
                    fg_p80s.append(p80)
                    if p80 >= 0.20:
                        fg_active += 1

        pad_x = max(10, int(round(0.65 / m_px)))
        erase_hh = max(half_h + 5.0, 0.50 * y_lane_px)
        for t in range(T):
            xc_t = z_map[t][0] if t in z_map else (x_stab_0 + v_gnd * t + cum_x[t])
            yc_t = z_map[t][1] if t in z_map else (y_stab_0 + vy_gnd * t + cum_y[t])
            ex0 = max(0, int(round(xc_t - rx1 - half_w - pad_x)))
            ex1 = min(rw, int(round(xc_t - rx1 + half_w + pad_x)))
            ey0 = max(0, int(round(yc_t - ry1 - erase_hh)))
            ey1 = min(rh, int(round(yc_t - ry1 + erase_hh)))
            if ex1 > ex0 and ey1 > ey0:
                work_img[t, ey0:ey1, ex0:ex1] = 0.0
            xs_c_g = (xc_t - cum_x[t] - rx1) - min_gx
            es0 = max(0, int(np.floor((xs_c_g - half_w - pad_x) / ds)))
            es1 = min(cw_ds, int(np.ceil((xs_c_g + half_w + pad_x) / ds)))
            if es1 > es0 and ey1 > ey0:
                work_F[t, ey0:ey1, es0:es1] = 0.0

        speed_kmh = sgn * v_gnd * kmh_per_pxf
        v_img_final = v_gnd + med_dx_bg
        uncl_dur = sum(1 for _, xc, _ in full_traj if (rx1 + 0.5 * tpl_w + 2) <= xc <= (rx2 - 0.5 * tpl_w - 2))
        zncc_cov = len(zncc_pts) / max(1.0, float(uncl_dur))
        act_frac = fg_active / max(1.0, float(len(full_traj)))
        if (
            len(full_traj) >= 8
            and len(zncc_pts) >= 7
            and zncc_cov >= 0.45
            and act_frac >= 0.65
            and med_corr >= 0.62
            and v_lo_kmh * 0.85 <= speed_kmh <= v_hi_kmh + 6.0
            and abs(v_img_final) >= 1.2
            and float(np.median(fg_p80s)) >= 0.26
            and abs(speed_kmh - v_init_kmh) <= 14.0
        ):
            span = sgn * (full_traj[-1][1] - full_traj[0][1]) / float(rw)
            raw_tracks.append({
                "t0": int(full_traj[0][0]),
                "t1": int(full_traj[-1][0]),
                "dur": int(full_traj[-1][0] - full_traj[0][0] + 1),
                "x0": round(core_traj[0][1], 2),
                "x1": round(core_traj[-1][1], 2),
                "y_med": round(float(np.median([p[2] for p in core_traj])), 2),
                "bw": int(bw_raw),
                "bh": int(bh_raw),
                "span": round(float(span), 4),
                "speed_kmh": round(float(speed_kmh), 3),
                "n_zncc": int(len(zncc_pts)),
                "med_corr": round(float(med_corr), 4),
                "full_traj": full_traj,
                "traj": [[int(t), round(float(x), 2), round(float(y), 2)] for t, x, y in core_traj],
                "score": float(med_corr * float(np.median(fg_p80s)) * len(zncc_pts)),
            })

    raw_tracks.sort(key=lambda z: -z["score"])
    kept = []
    for cand in raw_tracks:
        c_map = {p[0]: (p[1], p[2]) for p in cand["full_traj"]}
        dup = False
        for prev in kept:
            p_map = {p[0]: (p[1], p[2]) for p in prev["full_traj"]}
            sh = sorted(set(c_map) & set(p_map))
            if len(sh) >= 4:
                med_dx = float(np.median([abs(c_map[t][0] - p_map[t][0]) for t in sh]))
                med_dy = float(np.median([abs(c_map[t][1] - p_map[t][1]) for t in sh]))
                dv = abs(cand["speed_kmh"] - prev["speed_kmh"])
                same_x_dup = (
                    (med_dx <= max(3.8 / m_px, 0.52 * (cand["bw"] + prev["bw"])))
                    and (
                        (med_dy <= 0.68 * lane_px and dv <= 7.5)
                        or (med_dy <= 0.42 * y_lane_px and dv <= 15.0)
                    )
                )
                gap_m = (med_dx - 0.5 * (cand["bw"] + prev["bw"])) * m_px
                tot_len_m = (med_dx + 0.5 * (cand["bw"] + prev["bw"])) * m_px
                coupled_dup = (med_dy <= 0.28 * y_lane_px) and (gap_m <= 3.0) and (tot_len_m <= 23.0) and (dv <= 4.5)
                if same_x_dup or coupled_dup:
                    dup = True
                    break
        if not dup:
            kept.append(cand)
    return drone_kmh, sgn, kept


def main() -> None:
    cal = json.loads(CAL_PATH.read_text(encoding="utf-8"))
    out_clips = {}
    export_tracks = {}

    for cid in sorted(cal["clips"].keys()):
        cs = cal["clips"][cid]
        rel = cs["video_path"].replace("/workspace/", "", 1)
        vp = WS_DIR / rel
        cap = cv2.VideoCapture(str(vp))
        grays = []
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            grays.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
        cap.release()

        drone_kmh, sgn, all_tracks = track_clip_kymograph_zncc(
            grays, list(cs["roadway_roi_xyxy"]), float(cs["meters_per_pixel"]), float(cs["fps"])
        )
        v50 = [tr for tr in all_tracks if tr["span"] >= 0.50]
        v50.sort(key=lambda z: (z["y_med"], z["t0"]))

        edie_kmh = float(np.average([x["speed_kmh"] for x in v50], weights=[x["dur"] for x in v50]))
        fast_kmh = float(max(x["speed_kmh"] for x in v50))
        slow_kmh = float(min(x["speed_kmh"] for x in v50))
        t_dir = "left_to_right" if sgn > 0 else "right_to_left"

        out_clips[cid] = {
            "vehicle_count": int(len(v50)),
            "drone_speed_kmh": round(drone_kmh, 2),
            "traffic_ground_speed_kmh": round(edie_kmh, 2),
            "fastest_vehicle_speed_kmh": round(fast_kmh, 2),
            "slowest_vehicle_speed_kmh": round(slow_kmh, 2),
            "traffic_direction": t_dir,
            "regime": classify_regime(edie_kmh),
        }

        if EXPORT_TRACKS_PATH:
            export_tracks[cid] = {
                "drone_speed_kmh": round(drone_kmh, 3),
                "traffic_direction": t_dir,
                "vehicle_count": int(len(v50)),
                "traffic_ground_speed_kmh": round(edie_kmh, 3),
                "fastest_vehicle_speed_kmh": round(fast_kmh, 3),
                "slowest_vehicle_speed_kmh": round(slow_kmh, 3),
                "vehicles": [
                    {
                        "id": f"V{idx:02d}",
                        "t0": tr["t0"],
                        "t1": tr["t1"],
                        "dur": tr["dur"],
                        "x0": tr["x0"],
                        "x1": tr["x1"],
                        "y_med": tr["y_med"],
                        "bw": tr["bw"],
                        "bh": tr["bh"],
                        "span": tr["span"],
                        "speed_kmh": tr["speed_kmh"],
                        "med_corr": tr["med_corr"],
                        "traj": tr["traj"],
                    }
                    for idx, tr in enumerate(v50, 1)
                ],
                "sub_threshold_spans": sorted(round(float(tr["span"]), 4) for tr in all_tracks if tr["span"] < 0.50),
            }

    fastest_clip = max(out_clips.keys(), key=lambda c: out_clips[c]["traffic_ground_speed_kmh"])
    ans = {"clips": out_clips, "fastest_clip": fastest_clip}
    OUT_PATH.write_text(json.dumps(ans, indent=2) + "\n", encoding="utf-8")
    if EXPORT_TRACKS_PATH:
        Path(EXPORT_TRACKS_PATH).write_text(json.dumps(export_tracks, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(out_clips)} clips, fastest_clip={fastest_clip})")


if __name__ == "__main__":
    main()
PY
