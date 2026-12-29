#!/usr/bin/env python3
"""Blind non-ML astrophysics oracle for `phys-sungrazer-comets-001`.

Algorithm (pure decoded video pixels, zero ephemeris/catalog priors, zero ML models):
1. Estimate interior valid LASCO C3 aperture mask (10th-percentile + morphological close + erosion
   to reject central occulting disk, 0/180-deg support pylon, and rotated detector corners).
2. Subtract temporal median corona and apply spatial Difference-of-Gaussians (DoG) to suppress
   static solar corona and broad Coronal Mass Ejections (CMEs) while isolating compact PSF sources.
3. Estimate sub-pixel background star-field drift via high-pass phase correlation with robust
   median-step outlier clamping (immune to Solar Energetic Particle proton-storm frames).
4. Warp frames into frame-0 stellar coordinates, build a temporal-median star-field template,
   and subtract the registered star field from every frame (with saturated-star core damping).
5. Suppress single-pixel cosmic-ray impulses, normalize by local spatial MAD noise to form Z-maps,
   and run exhaustive 3D velocity-space trimmed shift-and-stack (KBMOD) over non-sidereal velocities.
6. Refine candidate trajectories with two-stage IRLS linear -> quadratic Keplerian centroid fitting
   and verify via full-resolution trimmed shift-and-stack, split-half temporal consistency (H1 & H2),
   time-shifted counterfactual null subtraction, 2D PSF compactness, and inward heliophysical motion.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path

import cv2
import numpy as np


def read_video_gray(path: Path) -> np.ndarray:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {path}")
    frames: list[np.ndarray] = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr[:, :, 0].astype(np.float32))
    cap.release()
    if len(frames) < 6:
        raise RuntimeError(f"Too few frames decoded from {path}: {len(frames)}")
    return np.stack(frames, axis=0)


def solve_clip(frames: np.ndarray) -> list[dict[str, list[float]]]:
    T, H, W = frames.shape
    sc = W / 1024.0
    cx0, cy0 = W / 2.0, H / 2.0
    yy, xx = np.mgrid[0:H, 0:W]
    rr = np.hypot(xx - cx0, yy - cy0)

    # 1. Valid interior aperture mask
    med = np.median(frames, axis=0)
    p10 = np.percentile(frames, 10, axis=0)
    valid_raw = (p10 > 14.0) & (med > 20.0) & (rr > 0.095 * W) & (rr < 0.455 * W)
    valid_closed = cv2.morphologyEx(
        valid_raw.astype(np.uint8),
        cv2.MORPH_CLOSE,
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)),
    )
    er_k = max(13, int(round(21 * sc)) | 1)
    valid_er = cv2.erode(valid_closed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (er_k, er_k))) > 0

    # 2. Temporal median coronal subtraction + spatial DoG
    res = (frames - med[None]) * (valid_closed[None] > 0)
    dog = np.empty_like(res)
    for t in range(T):
        g1 = cv2.GaussianBlur(res[t], (3, 3), 0.85)
        g2 = cv2.GaussianBlur(res[t], (11, 11), 3.0)
        dog[t] = (g1 - g2) * valid_er

    # 3. Robust sub-pixel background star-field drift estimation (immune to SEP proton storms)
    ann = (valid_er & (rr > 0.15 * W) & (rr < 0.42 * W)).astype(np.float32)
    hp = np.empty_like(dog)
    for t in range(T):
        vals = dog[t][ann > 0]
        p995 = float(np.percentile(vals, 99.5)) if vals.size > 100 else 10.0
        hp[t] = np.clip(dog[t], 0.0, max(p995, 1.0)) * ann

    sdx: list[float] = []
    sdy: list[float] = []
    sresp: list[float] = []
    for t in range(T - 1):
        (dx, dy), resp = cv2.phaseCorrelate(hp[t], hp[t + 1])
        sdx.append(float(dx))
        sdy.append(float(dy))
        sresp.append(float(resp))

    good = [i for i, r in enumerate(sresp) if r >= max(0.05, float(np.percentile(sresp, 30)))] or list(range(len(sdx)))
    mdx = float(np.median([sdx[i] for i in good]))
    mdy = float(np.median([sdy[i] for i in good]))
    cdx, cdy = [0.0], [0.0]
    for dx, dy, r in zip(sdx, sdy, sresp):
        if r < 0.04 or math.hypot(dx - mdx, dy - mdy) > max(3.5 * sc, 2.0 * math.hypot(mdx, mdy) + 1.0):
            dx, dy = mdx, mdy
        cdx.append(cdx[-1] + dx)
        cdy.append(cdy[-1] + dy)
    vx_star = cdx[-1] / max(T - 1, 1)
    vy_star = cdy[-1] / max(T - 1, 1)

    # 4. Registered stellar-frame template subtraction + bright star core damping
    al = np.stack(
        [cv2.warpAffine(dog[t], np.float32([[1, 0, -cdx[t]], [0, 1, -cdy[t]]]), (W, H)) for t in range(T)],
        axis=0,
    )
    star_tpl = np.median(al, axis=0)
    tv = star_tpl[ann > 0]
    tmad = float(np.median(np.abs(tv - np.median(tv))) * 1.4826) + 1e-4
    bcore = cv2.dilate(
        (star_tpl > 7.0 * tmad).astype(np.uint8),
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)),
    )

    # 5. Per-frame cosmic-ray spike suppression + local spatial MAD noise normalization
    Z = np.empty_like(dog)
    for t in range(T):
        M = np.float32([[1, 0, cdx[t]], [0, 1, cdy[t]]])
        cl = (dog[t] - cv2.warpAffine(star_tpl, M, (W, H))) * valid_er
        smask = cv2.warpAffine(bcore, M, (W, H), flags=cv2.INTER_NEAREST) > 0
        med3 = cv2.medianBlur(cl, 3)
        fc = np.where((cl > 3.0 * np.maximum(med3, 0.0) + 3.5) & (med3 < 1.2), med3, cl)
        sm = cv2.GaussianBlur(fc, (3, 3), 0.85)
        loc_sig = np.maximum(cv2.blur(np.abs(sm), (41, 41)) * 1.2533, 0.30)
        zt = (sm / loc_sig) * valid_er
        zt[smask] = np.minimum(zt[smask], 0.0)
        Z[t] = np.clip(zt, -3.5, 12.0)

    # 6. Exhaustive 3D KBMOD velocity-space shift-and-stack (up to 2 iterative residual passes)
    S = 4
    Hc, Wc = H // S, W // S
    v_max_c = 4.2 * sc * (4.0 / S)
    vs_grid = np.arange(-v_max_c, v_max_c + 1e-6, 0.25)
    t_mid = (T - 1) / 2.0
    dt_c = np.arange(T, dtype=np.float32) - t_mid
    vx_s_c, vy_s_c = vx_star / S, vy_star / S
    min_disp_c = (55.0 * sc) / S
    min_ns_c = (1.8 * sc) / S
    k_drop = max(3, T // 6)
    ts = np.arange(T, dtype=np.float64)
    yy25, xx25 = np.mgrid[0:25, 0:25]
    rr25 = np.hypot(xx25 - 12, yy25 - 12)
    inner_ring_mask = (rr25 >= 5.0) & (rr25 <= 10.0)
    k_dil = np.ones((5, 5), np.uint8)

    tracks: list[dict[str, list[float]]] = []
    Z_work = Z.copy()

    for _pass in range(2):
        Zc = np.empty((T, Hc, Wc), dtype=np.float32)
        for t in range(T):
            Zc[t] = cv2.dilate(Z_work[t], k_dil)[S // 2 :: S, S // 2 :: S]

        best_map = np.full((Hc, Wc), -1e9, dtype=np.float32)
        best_vx = np.zeros((Hc, Wc), dtype=np.float32)
        best_vy = np.zeros((Hc, Wc), dtype=np.float32)

        for vx in vs_grid:
            for vy in vs_grid:
                spd = math.hypot(vx, vy)
                if spd * (T - 1) < min_disp_c:
                    continue
                if math.hypot(vx - vx_s_c, vy - vy_s_c) < min_ns_c:
                    continue
                stack = np.zeros((T, Hc, Wc), dtype=np.float32)
                for t in range(T):
                    sx = int(round(-vx * dt_c[t]))
                    sy = int(round(-vy * dt_c[t]))
                    x0d, x1d = max(0, sx), min(Wc, Wc + sx)
                    y0d, y1d = max(0, sy), min(Hc, Hc + sy)
                    if x1d > x0d and y1d > y0d:
                        stack[t, y0d:y1d, x0d:x1d] = Zc[t, y0d - sy : y1d - sy, x0d - sx : x1d - sx]
                part = np.partition(stack, (k_drop, T - k_drop - 1), axis=0)
                score = part[k_drop : T - k_drop].mean(axis=0)
                better = score > best_map
                best_map[better] = score[better]
                best_vx[better] = vx
                best_vy[better] = vy

        bm_vals = best_map[best_map > -1e5]
        bm_med = float(np.median(bm_vals))
        bm_mad = float(np.median(np.abs(bm_vals - bm_med)) * 1.4826)
        bm_thr = max(1.85, bm_med + 4.5 * bm_mad)
        lm = (best_map == cv2.dilate(best_map, np.ones((3, 3), np.uint8))) & (best_map > bm_thr)
        ys, xs = np.where(lm)
        cands = sorted(
            [(float(best_map[y, x]), int(x), int(y), float(best_vx[y, x]), float(best_vy[y, x])) for y, x in zip(ys, xs)],
            reverse=True,
        )

        found_this_pass = False
        for _sc_c, xc, yc, vxc, vyc in cands[:25]:
            xm0, ym0 = (xc + 0.5) * S, (yc + 0.5) * S
            vx0, vy0 = vxc * S, vyc * S
            px = xm0 + vx0 * (ts - t_mid)
            py = ym0 + vy0 * (ts - t_mid)
            if any(
                math.hypot(px[T // 2] - tr["mid"][0], py[T // 2] - tr["mid"][1]) < 14 * sc
                and math.hypot(px[0] - tr["start"][0], py[0] - tr["start"][1]) < 14 * sc
                for tr in tracks
            ):
                continue

            # Two-stage IRLS centroid fit: stage 0 linear (outlier-immune chord), stage 1 quadratic (Keplerian acceleration)
            ok_fit = True
            ot_final: list[int] = []
            for it in range(2):
                r_win = max(5, int(round((10 if it == 0 else 5) * sc)))
                ot, ox, oy, ow = [], [], [], []
                for t in range(T):
                    ci, ri = int(round(px[t])), int(round(py[t]))
                    if r_win + 2 <= ci < W - r_win - 2 and r_win + 2 <= ri < H - r_win - 2:
                        patch = Z_work[t, ri - r_win : ri + r_win + 1, ci - r_win : ci + r_win + 1]
                        my, mx = np.unravel_index(np.argmax(patch), patch.shape)
                        pk = float(patch[my, mx])
                        if pk > 2.0:
                            sub = np.maximum(patch[max(0, my - 1) : my + 2, max(0, mx - 1) : mx + 2], 0.0)
                            syg, sxg = np.mgrid[
                                max(0, my - 1) : min(patch.shape[0], my + 2),
                                max(0, mx - 1) : min(patch.shape[1], mx + 2),
                            ]
                            sw = float(sub.sum()) + 1e-6
                            ot.append(t)
                            ox.append(ci + float((sub * sxg).sum() / sw) - r_win)
                            oy.append(ri + float((sub * syg).sum() / sw) - r_win)
                            ow.append(min(pk, 12.0))
                if len(ot) < max(7, int(0.45 * T)):
                    ok_fit = False
                    break
                ot_a = np.array(ot, dtype=np.float64)
                ox_a = np.array(ox, dtype=np.float64)
                oy_a = np.array(oy, dtype=np.float64)
                ow_a = np.array(ow, dtype=np.float64)
                deg = 1 if (it == 0 or len(ot_a) < 10) else 2
                for _ in range(2):
                    cxp = np.polyfit(ot_a, ox_a, deg, w=ow_a)
                    cyp = np.polyfit(ot_a, oy_a, deg, w=ow_a)
                    err = np.hypot(ox_a - np.polyval(cxp, ot_a), oy_a - np.polyval(cyp, ot_a))
                    thr_e = max(3.5 * sc, 2.2 * float(np.median(err)) + 1.0)
                    inl = err < thr_e
                    if int(inl.sum()) >= deg + 2:
                        ot_a, ox_a, oy_a, ow_a = ot_a[inl], ox_a[inl], oy_a[inl], ow_a[inl]
                if deg == 2 and (ot_a.min() > 2 or ot_a.max() < T - 3):
                    cxp = np.polyfit(ot_a, ox_a, 1, w=ow_a)
                    cyp = np.polyfit(ot_a, oy_a, 1, w=ow_a)
                px = np.polyval(cxp, ts)
                py = np.polyval(cyp, ts)
                ot_final = ot_a.astype(int).tolist()

            if not ok_fit or not ot_final:
                continue
            if min(ot_final) > T // 3 or max(ot_final) < 2 * T // 3:
                continue

            vx_f = (px[-1] - px[0]) / max(T - 1, 1)
            vy_f = (py[-1] - py[0]) / max(T - 1, 1)
            disp = math.hypot(px[-1] - px[0], py[-1] - py[0])
            if math.hypot(vx_f - vx_star, vy_f - vy_star) < 1.8 * sc or disp < 65.0 * sc:
                continue

            # Heliophysical inward sungrazer criterion (excludes outward CMEs / streamers)
            r_start = math.hypot(px[0] - cx0, py[0] - cy0)
            r_end = math.hypot(px[-1] - cx0, py[-1] - cy0)
            if (r_start - r_end) < 40.0 * sc:
                continue

            # Smooth orbital chord check
            mid_dev = math.hypot(px[T // 2] - 0.5 * (px[0] + px[-1]), py[T // 2] - 0.5 * (py[0] + py[-1]))
            if mid_dev > 25.0 * sc:
                continue
            if not (10 <= px[0] < W - 10 and 10 <= py[0] < H - 10 and 10 <= px[-1] < W - 10 and 10 <= py[-1] < H - 10):
                continue

            # Full-resolution trajectory-registered shift-and-stack + split-half consistency + time-shifted null test
            st_p, st_null = [], []
            hits_h1 = hits_h2 = 0
            half_T = T // 2
            for t in range(T):
                M = np.float32([[1, 0, 12.0 - px[t]], [0, 1, 12.0 - py[t]]])
                p25 = cv2.warpAffine(Z_work[t], M, (25, 25))
                p25_n = cv2.warpAffine(Z_work[(t + half_T) % T], M, (25, 25))
                st_p.append(p25)
                st_null.append(p25_n)
                if p25[10:15, 10:15].max() > 2.0:
                    if t < half_T:
                        hits_h1 += 1
                    else:
                        hits_h2 += 1

            arr_raw = np.stack(st_p, axis=0)
            kd = max(2, T // 6)
            tr = np.sort(arr_raw, axis=0)[kd:-kd].mean(axis=0)
            tr_n = np.sort(np.stack(st_null, axis=0), axis=0)[kd:-kd].mean(axis=0)
            kh = max(1, half_T // 5)
            cpk_h1 = float(np.sort(arr_raw[:half_T], axis=0)[kh:-kh].mean(axis=0)[10:15, 10:15].max())
            cpk_h2 = float(np.sort(arr_raw[half_T:], axis=0)[kh:-kh].mean(axis=0)[10:15, 10:15].max())

            ring = np.concatenate([tr[:4, :].ravel(), tr[-4:, :].ravel(), tr[4:-4, :4].ravel(), tr[4:-4, -4:].ravel()])
            rmed = float(np.median(ring))
            rmad = float(np.median(np.abs(ring - rmed)) * 1.4826) + 0.15
            cpk = float(tr[10:15, 10:15].max())
            cpk_null = float(tr_n[10:15, 10:15].max())
            net_cpk = cpk - max(cpk_null, 0.0)
            ssnr = (cpk - rmed) / rmad
            inner_p90 = float(np.percentile(tr[inner_ring_mask], 90))
            min_hh = max(4, int(0.45 * half_T))

            if (
                ssnr < 9.5
                or net_cpk < 2.5
                or cpk < 2.8
                or min(cpk_h1, cpk_h2) < 1.35
                or hits_h1 < min_hh
                or hits_h2 < min_hh
                or inner_p90 > 0.55 * cpk
            ):
                continue

            if any(
                min(
                    math.hypot(px[0] - tr0["start"][0], py[0] - tr0["start"][1]),
                    math.hypot(px[T // 2] - tr0["mid"][0], py[T // 2] - tr0["mid"][1]),
                    math.hypot(px[-1] - tr0["end"][0], py[-1] - tr0["end"][1]),
                )
                < 14 * sc
                for tr0 in tracks
            ):
                continue

            tracks.append(
                {
                    "start": [round(float(px[0]), 2), round(float(py[0]), 2)],
                    "mid": [round(float(px[T // 2]), 2), round(float(py[T // 2]), 2)],
                    "end": [round(float(px[-1]), 2), round(float(py[-1]), 2)],
                }
            )
            for t in range(T):
                cv2.circle(Z_work[t], (int(round(px[t])), int(round(py[t]))), max(5, int(round(7 * sc))), 0.0, -1)
            found_this_pass = True

        if not found_this_pass:
            break

    return tracks


def main() -> None:
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    assets_dir = ws / "assets" if (ws / "assets").is_dir() else ws
    clip_paths = sorted(assets_dir.glob("clip_*.mp4"))
    if not clip_paths:
        raise FileNotFoundError(f"No clip_*.mp4 files found under {assets_dir}")

    def _run_one(cp: Path) -> tuple[str, list[dict[str, list[float]]]]:
        return cp.stem, solve_clip(read_video_gray(cp))

    workers = min(4, max(1, os.cpu_count() or 2), len(clip_paths))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(_run_one, clip_paths))
    clips_out = {cid: trs for cid, trs in sorted(results)}

    out_path = ws / "answer.json"
    out_path.write_text(json.dumps({"clips": clips_out}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
