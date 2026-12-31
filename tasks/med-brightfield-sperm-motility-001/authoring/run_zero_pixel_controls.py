#!/usr/bin/env python3
"""
Zero-pixel controls, naive 1-feature baselines, domain-naive CV shortcuts
(temporal-only tracker, naive static dark-blob threshold), and principled
zero-leakage Beer-Lambert brightfield solver verification for
vle/med-brightfield-sperm-motility-001.

Runs directly on the final encoded asset `environment/assets/brightfield_motility.mp4`
and evaluates every candidate prediction with the real `tests/evaluate.py` grader.
"""

from __future__ import annotations

import csv
import json
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import find_objects, gaussian_filter, label, maximum_filter, sobel
from scipy.optimize import linear_sum_assignment
from scipy.stats import spearmanr

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR / "tests"))
import evaluate as verifier  # noqa: E402

ASSETS_DIR = TASK_DIR / "environment" / "assets"
MP4_PATH = ASSETS_DIR / "brightfield_motility.mp4"
MANIFEST_PATH = ASSETS_DIR / "clip_manifest.csv"
GT_PATH = TASK_DIR / "tests" / "gt.json"

W, H, OUT_H = 1320, 1080, 1112
FPS = 59.940059 / 2.0


def load_manifest() -> list[dict]:
    with MANIFEST_PATH.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def decode_all_microscopy_frames(mp4_path: Path, total_frames: int) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(mp4_path),
        "-f", "rawvideo", "-pix_fmt", "gray", "-"
    ]
    raw = subprocess.check_output(cmd)
    n = len(raw) // (W * OUT_H)
    assert n == total_frames, f"Expected {total_frames} frames, got {n}"
    arr = np.frombuffer(raw[:n * W * OUT_H], dtype=np.uint8).reshape(n, OUT_H, W)
    return arr[:, :H, :]


def extract_naive_features(frames: np.ndarray) -> dict[str, float]:
    bg = np.median(frames[::4], axis=0).astype(np.float32)
    local_bg = gaussian_filter(bg, sigma=18.0)
    static_dark = local_bg - bg
    b0 = np.concatenate([frames[0, 0, :], frames[0, -1, :], frames[0, :, 0], frames[0, :, -1]])
    diff_l1 = float(np.mean(np.abs(frames[1:].astype(np.float32) - frames[:-1].astype(np.float32))))
    grads = [
        float(np.mean(np.hypot(sobel(f.astype(np.float32), axis=1), sobel(f.astype(np.float32), axis=0))))
        for f in frames[::20]
    ]
    mov_dark = np.maximum(bg[None, :, :] - frames[::4].astype(np.float32), 0.0)
    return {
        "mean_gray": float(frames.mean()),
        "std_gray": float(frames.std()),
        "p50": float(np.percentile(frames[::6], 50)),
        "p95": float(np.percentile(frames[::6], 95)),
        "border_mean": float(b0.mean()),
        "diff_l1": diff_l1,
        "spatial_grad": float(np.mean(grads)),
        "moving_area": float(np.mean(mov_dark > 8.0)),
        "static_dark_area": float(np.mean(static_dark > 8.0)),
    }


def extract_abs_features(absorb: np.ndarray, cx: float, cy: float) -> np.ndarray | None:
    ix, iy = int(round(cx)), int(round(cy))
    R = 16
    if ix < R or iy < R or ix >= W - R or iy >= H - R:
        return None
    patch = absorb[iy - R:iy + R + 1, ix - R:ix + R + 1]
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    rr = np.hypot(xx, yy)

    core_mean = float(patch[rr <= 4.5].mean())
    mid_mean = float(patch[(rr > 4.5) & (rr <= 9.0)].mean())
    bright_halo = float(-np.percentile(patch[(rr >= 4.0) & (rr <= 12.0)], 5))

    w_pos = np.maximum(patch * (rr <= 10.5), 0.0)
    pmax = float(w_pos.max())
    if pmax <= 1e-4:
        return None
    w_pos[w_pos < 0.35 * pmax] = 0.0
    s = float(w_pos.sum())
    if s <= 1e-6:
        return None
    mx = float((w_pos * xx).sum() / s)
    my = float((w_pos * yy).sum() / s)
    cxx = float((w_pos * (xx - mx) ** 2).sum() / s)
    cyy = float((w_pos * (yy - my) ** 2).sum() / s)
    cxy = float((w_pos * (xx - mx) * (yy - my)).sum() / s)
    tr = cxx + cyy
    disc = np.sqrt(max((cxx - cyy) ** 2 + 4 * cxy * cxy, 0.0))
    lam1 = 0.5 * (tr + disc)
    lam2 = max(0.5 * (tr - disc), 1e-6)
    elong = float(np.sqrt(lam1 / lam2))
    r_gyr = float(np.sqrt(tr))

    ang = np.arctan2(yy, xx)
    ring_m = (rr >= 7.0) & (rr <= 15.5)
    bins = np.linspace(-np.pi, np.pi, 13)
    ang_means = [float(patch[ring_m & (ang >= bins[i]) & (ang < bins[i + 1])].mean()) for i in range(12)]
    tail_asym = float(max(ang_means) - np.median(ang_means))
    area16 = float((patch * (rr <= 11.0) > 0.16).sum())
    return np.array([core_mean, mid_mean, r_gyr, tail_asym, area16, elong, bright_halo], dtype=np.float64)


def analyze_clip_principled(frames: np.ndarray) -> dict:
    T = frames.shape[0]
    bg = np.median(frames[::4], axis=0).astype(np.float32)
    local_bg = np.maximum(gaussian_filter(bg, sigma=18.0), 10.0)
    static_abs = (local_bg - bg) / local_bg
    static_dark = local_bg - bg
    struct = np.ones((3, 3), dtype=np.int32)

    # Naive static dark-blob count (for domain-naive shortcut check: fails due to static debris!)
    bg_dog = gaussian_filter(static_dark, sigma=1.8) - gaussian_filter(static_dark, sigma=7.0)
    smask = (bg_dog > 5.0) & (static_dark > 8.0)
    slbl, _ = label(smask, structure=struct)
    naive_static_blobs = 0
    for idx, sl in enumerate(find_objects(slbl), start=1):
        if sl is None:
            continue
        ys, xs = sl
        if 5 <= (xs.stop - xs.start) <= 32 and 5 <= (ys.stop - ys.start) <= 32:
            sub_m = slbl[ys, xs] == idx
            if 30 <= int(sub_m.sum()) <= 260 and float((static_dark[ys, xs] * sub_m).max()) >= 13.0:
                naive_static_blobs += 1

    # Principled relative-absorbance motile tracking
    dets_per_frame = []
    for t in range(T):
        rel = (bg - frames[t].astype(np.float32)) / local_bg
        rel_s = rel[::2, ::2]
        dog_s = gaussian_filter(rel_s, sigma=0.9) - gaussian_filter(rel_s, sigma=3.5)
        mask_s = (dog_s > 0.11) & (rel_s > 0.17)
        lbl, _ = label(mask_s, structure=struct)
        dets = []
        for idx, sl in enumerate(find_objects(lbl), start=1):
            if sl is None:
                continue
            ys, xs = sl
            if (xs.stop - xs.start) > 20 or (ys.stop - ys.start) > 20:
                continue
            sub_m = lbl[ys, xs] == idx
            area_s = int(sub_m.sum())
            if area_s < 6 or area_s > 130:
                continue
            sub_w = np.maximum(dog_s[ys, xs], 0.0) * sub_m
            if float(sub_w.max()) < 0.18 or float((rel_s[ys, xs] * sub_m).max()) < 0.27:
                continue
            s = float(sub_w.sum())
            yy, xx = np.mgrid[ys.start:ys.stop, xs.start:xs.stop]
            dets.append((float((sub_w * xx).sum() / s) * 2.0, float((sub_w * yy).sum() / s) * 2.0))
        dets_per_frame.append(dets)

    next_id = 0
    active: dict[int, dict] = {}
    finished: dict[int, list[tuple[int, float, float]]] = {}
    MAX_GATE, MAX_MISSED = 24.0, 3
    for t, dets in enumerate(dets_per_frame):
        det_arr = np.array(dets, dtype=np.float64) if dets else np.empty((0, 2))
        tids = list(active.keys())
        matched_tids: set[int] = set()
        matched_dets: set[int] = set()
        if tids and len(det_arr) > 0:
            preds, gates = [], []
            for tid in tids:
                tr = active[tid]
                lt, lx, ly = tr["pts"][-1]
                dt_f = t - lt
                preds.append((lx + tr["vx"] * dt_f * 0.85, ly + tr["vy"] * dt_f * 0.85))
                gates.append(min(36.0, MAX_GATE + 5.0 * (dt_f - 1)))
            cost = np.linalg.norm(np.array(preds)[:, None, :] - det_arr[None, :, :], axis=2)
            gated = np.where(cost <= np.array(gates)[:, None], cost, 1e6)
            r_ind, c_ind = linear_sum_assignment(gated)
            for r, c in zip(r_ind, c_ind):
                if cost[r, c] <= gates[r]:
                    tid = tids[r]
                    tr = active[tid]
                    lt, lx, ly = tr["pts"][-1]
                    dt_f = max(1, t - lt)
                    nx, ny = float(det_arr[c, 0]), float(det_arr[c, 1])
                    ivx, ivy = (nx - lx) / dt_f, (ny - ly) / dt_f
                    tr["vx"] = ivx if len(tr["pts"]) == 1 else 0.45 * tr["vx"] + 0.55 * ivx
                    tr["vy"] = ivy if len(tr["pts"]) == 1 else 0.45 * tr["vy"] + 0.55 * ivy
                    tr["pts"].append((t, nx, ny))
                    tr["missed"] = 0
                    matched_tids.add(tid)
                    matched_dets.add(c)
        for tid in tids:
            if tid not in matched_tids:
                active[tid]["missed"] += 1
                if active[tid]["missed"] > MAX_MISSED:
                    finished[tid] = active.pop(tid)["pts"]
        for c in range(len(det_arr)):
            if c not in matched_dets:
                active[next_id] = {"pts": [(t, float(det_arr[c, 0]), float(det_arr[c, 1]))], "vx": 0.0, "vy": 0.0, "missed": 0}
                next_id += 1
    for tid, tr in active.items():
        finished[tid] = tr["pts"]

    mot_frames_total = 0
    mot_feats = []
    for pts in finished.values():
        if len(pts) < 15:
            continue
        fs = np.array([p[0] for p in pts], dtype=np.float64)
        xy = np.array([[p[1], p[2]] for p in pts], dtype=np.float64)
        dt = (fs[-1] - fs[0]) / FPS
        if dt <= 0:
            continue
        sd = np.linalg.norm(np.diff(xy, axis=0), axis=1)
        df = np.diff(fs)
        if np.any(sd / np.maximum(df, 1.0) > 45.0):
            continue
        vcl = float(np.sum(sd) / dt)
        disp = float(np.linalg.norm(xy[-1] - xy[0]))
        if vcl >= 25.0 and disp >= 15.0:
            mt, mx, my = pts[len(pts) // 2]
            f_abs = (local_bg - frames[mt].astype(np.float32)) / local_bg
            feat = extract_abs_features(f_abs, mx, my)
            if feat is not None and feat[0] >= 0.30 and feat[4] >= 100.0:
                mot_frames_total += len(pts)
                if len(mot_feats) < 50:
                    mot_feats.append(feat)

    # Static dark-peak candidates in Beer-Lambert absorbance median frame
    sd_blur = gaussian_filter(static_abs, sigma=2.2)
    loc_max = (sd_blur == maximum_filter(sd_blur, size=11)) & (sd_blur > 0.19)
    ys_m, xs_m = np.where(loc_max)
    static_feats = []
    for y0, x0 in zip(ys_m, xs_m):
        feat = extract_abs_features(static_abs, float(x0), float(y0))
        if feat is not None:
            static_feats.append(feat)

    return {
        "cv_mot": mot_frames_total / float(T),
        "mot_feats": mot_feats,
        "static_feats": static_feats,
        "naive_static_blobs": naive_static_blobs,
    }


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    manifest = load_manifest()
    total_frames = max(int(r["end_frame"]) for r in manifest) + 1
    all_frames = decode_all_microscopy_frames(MP4_PATH, total_frames)

    test_ids = [r["clip_id"] for r in manifest if r["role"] == "test"]
    cal_rows = [r for r in manifest if r["role"] == "calibration"]

    # 1. Zero-pixel controls
    print("=== 1. ZERO-PIXEL CONTROLS ===")
    placeholder = {
        "motility_ascending_order": ["TEST_01", "TEST_02", "TEST_03", "TEST_04", "TEST_05", "TEST_06", "TEST_07"],
        "highest_immotile_clip": "TEST_01",
        "motility_pct": {"TEST_01": 8.5, "TEST_02": 18.5, "TEST_03": 29.5, "TEST_04": 42.5, "TEST_05": 58.5, "TEST_06": 72.5, "TEST_07": 88.5},
        "mean_total_sperm_count": {"TEST_01": 35.0, "TEST_02": 48.0, "TEST_03": 62.0, "TEST_04": 77.0, "TEST_05": 95.0, "TEST_06": 112.0, "TEST_07": 135.0},
    }
    r_ph, _ = verifier.evaluate(gt, placeholder)
    pos_matches = sum(a == b for a, b in zip(placeholder["motility_ascending_order"], gt["motility_ascending_order"]))
    imm_match = placeholder["highest_immotile_clip"] == gt["highest_immotile_clip"]
    print(f"Placeholder JSON: reward={r_ph}, pos_matches={pos_matches}/7, imm_match={imm_match}")
    assert r_ph == 0 and pos_matches == 0 and not imm_match

    mean_cal_mot = float(np.mean([float(r["known_motility_pct"]) for r in cal_rows]))
    mean_cal_tot = float(np.mean([float(r["known_mean_total_sperm_count"]) for r in cal_rows]))
    r_uni, _ = verifier.evaluate(gt, {
        "motility_ascending_order": list(test_ids),
        "highest_immotile_clip": test_ids[0],
        "motility_pct": {cid: mean_cal_mot for cid in test_ids},
        "mean_total_sperm_count": {cid: mean_cal_tot for cid in test_ids},
    })
    print(f"Uniform calibration-mean guess: reward={r_uni}")
    assert r_uni == 0

    rng = random.Random(20260417)
    mc_passes = 0
    for _ in range(10000):
        ord_mc = list(test_ids)
        rng.shuffle(ord_mc)
        r_mc, _ = verifier.evaluate(gt, {
            "motility_ascending_order": ord_mc,
            "highest_immotile_clip": rng.choice(test_ids),
            "motility_pct": {cid: rng.uniform(0.0, 95.0) for cid in test_ids},
            "mean_total_sperm_count": {cid: rng.uniform(20.0, 160.0) for cid in test_ids},
        })
        mc_passes += r_mc
    print(f"Monte Carlo (10,000 random trials): passes={mc_passes}/10000 ({mc_passes/100:.4f}%)")
    assert mc_passes == 0

    # 2. Naive 1-feature baselines on FINAL encoded MP4
    print("\n=== 2. NAIVE 1-FEATURE BASELINES (FINAL ENCODED MP4) ===")
    naive_by_clip = {}
    for r in manifest:
        s, e = int(r["start_frame"]), int(r["end_frame"])
        naive_by_clip[r["clip_id"]] = extract_naive_features(all_frames[s:e + 1])

    gt_mot_vec = [gt["motility_pct"][cid] for cid in test_ids]
    gt_tot_vec = [gt["mean_total_sperm_count"][cid] for cid in test_ids]

    naive_summary = {}
    for feat in naive_by_clip[test_ids[0]].keys():
        vals = [naive_by_clip[cid][feat] for cid in test_ids]
        rho_m = float(spearmanr(vals, gt_mot_vec).statistic)
        rho_t = float(spearmanr(vals, gt_tot_vec).statistic)
        vmin, vmax = min(vals), max(vals)
        span = (vmax - vmin) if vmax > vmin else 1.0
        best_r = 0
        for sign in (1, -1):
            order = [cid for cid, _ in sorted(zip(test_ids, vals), key=lambda kv: sign * kv[1])]
            scaled_m = {cid: ((v - vmin) / span if sign == 1 else (vmax - v) / span) * 85.0 for cid, v in zip(test_ids, vals)}
            scaled_t = {cid: 28.0 + ((v - vmin) / span if sign == 1 else (vmax - v) / span) * (146.0 - 28.0) for cid, v in zip(test_ids, vals)}
            rn, _ = verifier.evaluate(gt, {
                "motility_ascending_order": order,
                "highest_immotile_clip": order[0],
                "motility_pct": scaled_m,
                "mean_total_sperm_count": scaled_t,
            })
            best_r = max(best_r, rn)
        naive_summary[feat] = {"rho_mot": round(rho_m, 4), "rho_tot": round(rho_t, 4), "reward": best_r}
        print(f"  {feat:<18s}: rho(Mot%)={rho_m:+.3f}, rho(TotN)={rho_t:+.3f}, reward={best_r}")
        assert best_r == 0

    # 3. Analyze all clips with CV tracker & extract self-discovered motile prototype
    print("\n=== 3. DOMAIN-NAIVE CV SHORTCUTS & PRINCIPLED BRIGHTFIELD SOLVER ===")
    cv_raw = {}
    pooled_mot = []
    for r in manifest:
        cid = r["clip_id"]
        s, e = int(r["start_frame"]), int(r["end_frame"])
        d = analyze_clip_principled(all_frames[s:e + 1])
        cv_raw[cid] = d
        pooled_mot.extend(d["mot_feats"])

    # Domain-naive Shortcut A: Temporal-only DoG + Kalman-Hungarian (ignores immotile sperm!)
    mot_only_vals = [cv_raw[cid]["cv_mot"] for cid in test_ids]
    vmax_m = max(mot_only_vals) or 1.0
    ord_temp = [cid for cid in sorted(test_ids, key=lambda k: cv_raw[k]["cv_mot"])]
    r_temp, _ = verifier.evaluate(gt, {
        "motility_ascending_order": ord_temp,
        "highest_immotile_clip": ord_temp[0],
        "motility_pct": {cid: round(cv_raw[cid]["cv_mot"] / vmax_m * 85.0, 2) for cid in test_ids},
        "mean_total_sperm_count": {cid: max(1.0, round(cv_raw[cid]["cv_mot"], 2)) for cid in test_ids},
    })
    print(f"  Shortcut A (Temporal-only DoG+Tracker): rho(Mot%)={spearmanr(mot_only_vals, gt_mot_vec).statistic:+.3f}, order_ok={ord_temp == gt['motility_ascending_order']}, reward={r_temp}")
    assert r_temp == 0

    # Domain-naive Shortcut B: Naive static dark-blob threshold + temporal tracker (no Beer-Lambert / debris rejection!)
    ns_mot_pct = {cid: 100.0 * cv_raw[cid]["cv_mot"] / (cv_raw[cid]["cv_mot"] + cv_raw[cid]["naive_static_blobs"]) for cid in test_ids}
    ns_tot = {cid: cv_raw[cid]["cv_mot"] + cv_raw[cid]["naive_static_blobs"] for cid in test_ids}
    r_ns, rep_ns = verifier.evaluate(gt, {
        "motility_ascending_order": [cid for cid in sorted(test_ids, key=lambda k: ns_mot_pct[k])],
        "highest_immotile_clip": max(test_ids, key=lambda k: cv_raw[k]["naive_static_blobs"]),
        "motility_pct": {cid: round(ns_mot_pct[cid], 2) for cid in test_ids},
        "mean_total_sperm_count": {cid: round(ns_tot[cid], 2) for cid in test_ids},
    })
    print(f"  Shortcut B (Naive static dark-blob + tracker): Mot MAE={rep_ns['metrics']['motility_mae_pp']} pp, Tot MRE={rep_ns['metrics']['total_count_mre_pct']}%, reward={r_ns}")
    assert r_ns == 0

    # 4. Principled Zero-Leakage Beer-Lambert + Self-Supervised Brightfield Morphology Solver
    # Uses ONLY verified motile sperm-head absorbance prototype + 1 scalar threshold calibrated strictly on CAL_01 & CAL_02!
    proto = np.array(pooled_mot, dtype=np.float64)
    p_med = np.median(proto, axis=0)
    p_iqr = np.maximum(np.percentile(proto, 75, axis=0) - np.percentile(proto, 25, axis=0), 1e-3)

    def count_imm(cid: str, d_thresh: float) -> int:
        cnt = 0
        for f in cv_raw[cid]["static_feats"]:
            z = (f[:5] - p_med[:5]) / (p_iqr[:5] * 0.7413)
            dist = np.sqrt(
                max(0.0, -z[0]) ** 2 + max(0.0, -z[1]) ** 2 + z[2] ** 2
                + max(0.0, -z[3]) ** 2 + (z[4] ** 2 if z[4] < 0 else (0.5 * z[4]) ** 2)
            )
            if dist <= d_thresh and f[5] >= 1.12:
                cnt += 1
        return cnt

    best_d, best_loss = 2.5, 1e9
    for d_cand in np.linspace(1.6, 3.8, 45):
        losses = []
        for r in cal_rows:
            cid = r["clip_id"]
            gt_m_c = float(r["known_motility_pct"])
            gt_t_c = float(r["known_mean_total_sperm_count"])
            ni = count_imm(cid, d_cand)
            nm = cv_raw[cid]["cv_mot"]
            tot = nm + ni
            mp = 100.0 * nm / tot if tot > 0 else 0.0
            losses.append(abs(mp - gt_m_c) + abs(tot - gt_t_c) / gt_t_c * 50.0)
        if float(np.mean(losses)) < best_loss:
            best_loss = float(np.mean(losses))
            best_d = float(d_cand)

    print(f"\n  Principled Beer-Lambert Solver (CAL_01 & CAL_02 calibrated d_thresh={best_d:.2f}):")
    pred_mot, pred_tot, pred_imm = {}, {}, {}
    for r in manifest:
        cid = r["clip_id"]
        ni = count_imm(cid, best_d)
        nm = cv_raw[cid]["cv_mot"]
        tot = nm + ni
        mp = 100.0 * nm / tot if tot > 0 else 0.0
        if r["role"] == "calibration":
            print(f"    [CAL] {cid}: Mot={mp:5.1f}% (ref {r['known_motility_pct']}%), Tot={tot:5.1f} (ref {r['known_mean_total_sperm_count']})")
        else:
            pred_mot[cid] = round(mp, 2)
            pred_tot[cid] = round(tot, 2)
            pred_imm[cid] = ni

    pred_cv = {
        "motility_ascending_order": [cid for cid in sorted(test_ids, key=lambda k: pred_mot[k])],
        "highest_immotile_clip": max(test_ids, key=lambda k: pred_imm[k]),
        "motility_pct": pred_mot,
        "mean_total_sperm_count": pred_tot,
    }
    r_cv, rep_cv = verifier.evaluate(gt, pred_cv)
    print(f"\nPrincipled Beer-Lambert CV solver reward = {r_cv}")
    print(json.dumps(rep_cv["checks"], indent=2))
    print(json.dumps(rep_cv["metrics"], indent=2))
    for cid in test_ids:
        mp = rep_cv["motility_per_clip"][cid]
        tp = rep_cv["total_count_per_clip"][cid]
        print(
            f"  {cid}: Mot pred={mp['pred']:5.1f}% true={mp['true']:5.1f}% (err {mp['abs_err_pp']:4.1f} pp) | "
            f"Tot pred={tp['pred']:5.1f} true={tp['true']:5.1f} (err {tp['rel_err_pct']:4.1f}%) | "
            f"Imm pred={pred_imm[cid]:3d} true={gt['reference_immotile_count'][cid]:5.1f}"
        )
    assert r_cv == 1, f"Principled solver failed: {rep_cv['errors']}"

    m = rep_cv["metrics"]
    margins = {
        "mot_mae_x": round(m["motility_mae_tol_pp"] / max(m["motility_mae_pp"], 1e-6), 2),
        "mot_max_x": round(m["motility_clip_tol_pp"] / max(m["motility_max_abs_err_pp"], 1e-6), 2),
        "tot_mre_x": round(m["total_count_mre_tol_pct"] / max(m["total_count_mre_pct"], 1e-6), 2),
        "tot_max_x": round(m["total_count_clip_tol_pct"] / max(m["total_count_max_rel_err_pct"], 1e-6), 2),
    }
    print(f"\nSafety margins: {margins}")

    report = {
        "zero_pixel_controls": {
            "placeholder_reward": r_ph,
            "uniform_reward": r_uni,
            "monte_carlo_10000_passes": mc_passes,
        },
        "naive_baselines": naive_summary,
        "domain_naive_shortcuts": {
            "temporal_only_tracker_reward": r_temp,
            "naive_static_dark_blob_reward": r_ns,
        },
        "principled_brightfield_solver": {
            "reward": r_cv,
            "calibrated_d_thresh": best_d,
            "checks": rep_cv["checks"],
            "metrics": rep_cv["metrics"],
            "safety_margins": margins,
            "motility_per_clip": rep_cv["motility_per_clip"],
            "total_count_per_clip": rep_cv["total_count_per_clip"],
        },
    }
    (TASK_DIR / "authoring" / "controls_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\nALL CONTROLS, SHORTCUT PROBES, AND PRINCIPLED SOLVER VERIFICATION PASSED!")


if __name__ == "__main__":
    main()
