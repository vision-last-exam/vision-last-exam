#!/usr/bin/env python3
"""Ruthless Anti-Shortcut & Anti-Neon Red-Team Ablation Suite for ind-bimanual-wrist-exo-sync-001.

Runs 11 classical CV, motion-correlation, and supervised/unsupervised latent-projection baselines
offline inside vle-pinned-cv413:latest across all 12 wrist snippets x 16 overhead clips, asserting
that EVERY non-target shortcut scores reward = 0 and <= 3/12 item accuracy (<= 2/12 joint):
  1. Metadata / File-Size / Lexicographic Order
  2. Static Median-Frame RGB + HSV Histogram Re-ID
  3. Cross-View SIFT + RANSAC Homography Inlier Count (4-way D4 rotations)
  4. Cross-View ORB + RANSAC Inlier Count
  5. 1D Global Frame-Diff Motion Speed Envelope ZNCC
  6. 1D Split Left/Right Overhead ROI Frame-Diff Speed ZNCC
  7. 1D Dense Farneback Optical-Flow Magnitude ZNCC
  8. 1D White-Workpiece Pixel-Area Curve ZNCC
  9. Spatial-Grid (4x3) Appearance+Motion PCA Unsupervised CCA
 10. Oracle-Supervised 11-Pair LOOCV Ridge Regression (20-PC wrist -> exo latent projection)
 11. Constant Offset Loophole Audit (midrange, median, zero, center)
"""

from __future__ import annotations

import argparse
import json
import subprocess
from decimal import Decimal
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

WRIST_IDS = [f"wrist_{i:02d}" for i in range(1, 13)]
EXO_IDS = [f"exo_{chr(65 + j)}" for j in range(16)]
TOL = Decimal("0.28")


def decode_rgb(path: Path, w: int = 160, h: int = 120) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path),
        "-vf", f"scale={w}:{h}:flags=area",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    buf = subprocess.check_output(cmd)
    n = len(buf) // (h * w * 3)
    return np.frombuffer(buf[: n * h * w * 3], dtype=np.uint8).reshape(n, h, w, 3)


def zncc_slide(w_sig: np.ndarray, e_sig: np.ndarray) -> tuple[float, int]:
    """Max ZNCC of w_sig (Tw, D) over all valid windows inside e_sig (Te, D)."""
    tw = w_sig.shape[0]
    te = e_sig.shape[0]
    w0 = w_sig - np.mean(w_sig, axis=0, keepdims=True)
    wn = float(np.linalg.norm(w0)) + 1e-8
    best_r, best_l = -1.0, 0
    for lag in range(te - tw + 1):
        seg = e_sig[lag : lag + tw]
        s0 = seg - np.mean(seg, axis=0, keepdims=True)
        sn = float(np.linalg.norm(s0)) + 1e-8
        r = float(np.sum(w0 * s0)) / (wn * sn)
        if r > best_r:
            best_r, best_l = r, lag
    return best_r, best_l


def score_prediction(pred_map: dict[str, str], pred_off: dict[str, float], gt: dict) -> tuple[int, int, int]:
    gt_map = gt["wrist_to_exo"]
    gt_off = {k: Decimal(str(v)) for k, v in gt["exo_offset_sec"].items()}
    bij = 0
    jnt = 0
    for k in WRIST_IDS:
        lok = pred_map[k] == gt_map[k]
        ook = abs(Decimal(f"{pred_off[k]:.4f}") - gt_off[k]) <= TOL
        bij += int(lok)
        jnt += int(lok and ook)
    reward = 1 if jnt == 12 else 0
    return reward, bij, jnt


def solve_hungarian(sim: np.ndarray, lags: np.ndarray) -> tuple[dict[str, str], dict[str, float]]:
    r, c = linear_sum_assignment(-sim)
    pmap = {WRIST_IDS[ri]: EXO_IDS[ci] for ri, ci in zip(r, c)}
    poff = {WRIST_IDS[ri]: round(int(lags[ri, ci]) * 0.04, 2) for ri, ci in zip(r, c)}
    return pmap, poff


def resolve_assets_dir(task_root: Path, assets_arg: Path | None, workspace_arg: Path | None) -> Path:
    if assets_arg is not None:
        return assets_arg.resolve()
    if workspace_arg is not None:
        ws = workspace_arg.resolve()
        if (ws / "exo").is_dir() and (ws / "wrist").is_dir():
            return ws
    cand = task_root / "environment" / "assets"
    if cand.is_dir():
        return cand
    ws_default = Path("/workspace")
    if (ws_default / "exo").is_dir() and (ws_default / "wrist").is_dir():
        return ws_default
    return cand


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task-root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--assets-dir", type=Path, default=None)
    ap.add_argument("--workspace", type=Path, default=None)
    args = ap.parse_args()

    task_root = args.task_root.resolve()
    assets = resolve_assets_dir(task_root, args.assets_dir, args.workspace)
    gt = json.loads((task_root / "tests" / "gt.json").read_text(encoding="utf-8"))

    w_clips = [decode_rgb(assets / "wrist" / f"{wid}.mp4") for wid in WRIST_IDS]
    e_clips = [decode_rgb(assets / "exo" / f"{eid}.mp4") for eid in EXO_IDS]
    w_sizes = [(assets / "wrist" / f"{wid}.mp4").stat().st_size for wid in WRIST_IDS]
    e_sizes = [(assets / "exo" / f"{eid}.mp4").stat().st_size for eid in EXO_IDS]

    failures: list[str] = []

    def report(name: str, pmap: dict[str, str], poff: dict[str, float], max_bij: int = 3, max_jnt: int = 2) -> None:
        rew, bij, jnt = score_prediction(pmap, poff, gt)
        print(f"  {name:56s} -> reward={rew}, bij={bij:2d}/12, joint={jnt:2d}/12")
        if rew != 0 or bij > max_bij or jnt > max_jnt:
            failures.append(f"{name}: reward={rew}, bij={bij}/12, joint={jnt}/12 exceeded bounds")

    print("=== Running 11 Anti-Shortcut & Anti-Neon Red-Team Baselines ===")

    # 1. Metadata / File-Size Rank Matching
    sim_sz = -np.abs(np.array(w_sizes, dtype=float)[:, None] / np.mean(w_sizes)
                     - np.array(e_sizes, dtype=float)[None, :] / np.mean(e_sizes))
    report("1. Metadata / File-Size Rank Heuristic", *solve_hungarian(sim_sz, np.full((12, 16), 82)))

    # 2. Static Median RGB + HSV Histogram Re-ID
    def hist_feat(clip: np.ndarray) -> np.ndarray:
        med = np.median(clip, axis=0).astype(np.uint8)
        hsv = cv2.cvtColor(med, cv2.COLOR_RGB2HSV)
        parts = [np.histogram(med[:, :, c], bins=16, range=(0, 256))[0] for c in range(3)]
        parts += [np.histogram(hsv[:, :, c], bins=16, range=(0, 256))[0] for c in range(3)]
        v = np.concatenate(parts).astype(np.float32)
        return (v - np.mean(v)) / (np.std(v) + 1e-6)

    wh = [hist_feat(c) for c in w_clips]
    eh = [hist_feat(c) for c in e_clips]
    sim_h = np.array([[float(np.dot(a, b)) for b in eh] for a in wh])
    report("2. Static Median RGB+HSV Histogram Re-ID", *solve_hungarian(sim_h, np.full((12, 16), 82)))

    # 3. Cross-View SIFT + RANSAC (4-way D4 orientations on mid-clip keyframes)
    sift = cv2.SIFT_create()
    bf_l2 = cv2.BFMatcher(cv2.NORM_L2)
    sim_sift = np.zeros((12, 16))
    lag_sift = np.full((12, 16), 82)
    e_kps = [[sift.detectAndCompute(cv2.cvtColor(ec[t], cv2.COLOR_RGB2GRAY), None) for t in range(22, 190, 28)] for ec in e_clips]
    for i in range(12):
        wg0 = cv2.cvtColor(w_clips[i][22], cv2.COLOR_RGB2GRAY)
        w_rots = [wg0, cv2.rotate(wg0, cv2.ROTATE_90_CLOCKWISE),
                  cv2.rotate(wg0, cv2.ROTATE_180), cv2.rotate(wg0, cv2.ROTATE_90_COUNTERCLOCKWISE)]
        w_kd = [sift.detectAndCompute(wr, None) for wr in w_rots]
        for j in range(16):
            best_inl, best_t = 0.0, 82
            for t_idx, (kpe, dese) in enumerate(e_kps[j]):
                if dese is None or len(kpe) < 4:
                    continue
                for kpw, desw in w_kd:
                    if desw is None or len(kpw) < 4:
                        continue
                    ms = bf_l2.knnMatch(desw, dese, k=2)
                    good = [m for pair in ms if len(pair) == 2 for m, n in [pair] if m.distance < 0.78 * n.distance]
                    if len(good) >= 4:
                        p1 = np.float32([kpw[m.queryIdx].pt for m in good])
                        p2 = np.float32([kpe[m.trainIdx].pt for m in good])
                        _, inl = cv2.findHomography(p1, p2, cv2.RANSAC, 5.0)
                        cnt = float(np.sum(inl)) if inl is not None else 0.0
                        if cnt > best_inl:
                            best_inl = cnt
                            best_t = max(0, 22 + t_idx * 28 - 22)
            sim_sift[i, j] = best_inl
            lag_sift[i, j] = best_t
    report("3. Cross-View SIFT + D4 RANSAC Homography", *solve_hungarian(sim_sift, lag_sift))

    # 4. Cross-View ORB + RANSAC
    orb = cv2.ORB_create(nfeatures=300)
    bf_ham = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    sim_orb = np.zeros((12, 16))
    for i in range(12):
        kpw, desw = orb.detectAndCompute(cv2.cvtColor(w_clips[i][22], cv2.COLOR_RGB2GRAY), None)
        for j in range(16):
            kpe, dese = orb.detectAndCompute(cv2.cvtColor(e_clips[j][105], cv2.COLOR_RGB2GRAY), None)
            if desw is not None and dese is not None and len(kpw) >= 4 and len(kpe) >= 4:
                ms = sorted(bf_ham.match(desw, dese), key=lambda x: x.distance)[:30]
                if len(ms) >= 4:
                    p1 = np.float32([kpw[m.queryIdx].pt for m in ms])
                    p2 = np.float32([kpe[m.trainIdx].pt for m in ms])
                    _, inl = cv2.findHomography(p1, p2, cv2.RANSAC, 5.0)
                    sim_orb[i, j] = float(np.sum(inl)) if inl is not None else 0.0
    report("4. Cross-View ORB + RANSAC Homography", *solve_hungarian(sim_orb, np.full((12, 16), 82)))

    # 5. 1D Global Frame-Diff Speed Envelope ZNCC
    w_fd = [np.mean(np.abs(np.diff(c.astype(np.float32), axis=0)), axis=(1, 2, 3))[:, None] for c in w_clips]
    e_fd = [np.mean(np.abs(np.diff(c.astype(np.float32), axis=0)), axis=(1, 2, 3))[:, None] for c in e_clips]
    sim_5, lag_5 = np.zeros((12, 16)), np.zeros((12, 16), dtype=int)
    for i in range(12):
        for j in range(16):
            sim_5[i, j], lag_5[i, j] = zncc_slide(w_fd[i], e_fd[j])
    report("5. 1D Global Frame-Diff Motion Speed ZNCC", *solve_hungarian(sim_5, lag_5))

    # 6. 1D Split Left/Right Overhead ROI Frame-Diff Speed ZNCC (max over left-half & right-half)
    w_u_fd = [np.mean(np.abs(np.diff(c[:, :74, :].astype(np.float32), axis=0)), axis=(1, 2, 3))[:, None] for c in w_clips]
    e_l_fd = [np.mean(np.abs(np.diff(c[:, :, :80].astype(np.float32), axis=0)), axis=(1, 2, 3))[:, None] for c in e_clips]
    e_r_fd = [np.mean(np.abs(np.diff(c[:, :, 80:].astype(np.float32), axis=0)), axis=(1, 2, 3))[:, None] for c in e_clips]
    sim_6, lag_6 = np.zeros((12, 16)), np.zeros((12, 16), dtype=int)
    for i in range(12):
        for j in range(16):
            rL, lL = zncc_slide(w_u_fd[i], e_l_fd[j])
            rR, lR = zncc_slide(w_u_fd[i], e_r_fd[j])
            sim_6[i, j], lag_6[i, j] = (rL, lL) if rL >= rR else (rR, lR)
    report("6. 1D Split Left/Right Overhead Frame-Diff ZNCC", *solve_hungarian(sim_6, lag_6))

    # 7. 1D Dense Farneback Optical-Flow Speed ZNCC
    def farneback_1d(clip: np.ndarray, y_max: int) -> np.ndarray:
        gs = [cv2.cvtColor(f[:y_max], cv2.COLOR_RGB2GRAY) for f in clip]
        out = []
        for t in range(len(gs) - 1):
            fl = cv2.calcOpticalFlowFarneback(gs[t], gs[t + 1], None, 0.5, 2, 13, 2, 5, 1.1, 0)
            out.append([float(np.mean(np.hypot(fl[..., 0], fl[..., 1])))])
        return np.array(out, dtype=np.float32)

    wf_1d = [farneback_1d(c, 74) for c in w_clips]
    ef_1d = [farneback_1d(c, 120) for c in e_clips]
    sim_7, lag_7 = np.zeros((12, 16)), np.zeros((12, 16), dtype=int)
    for i in range(12):
        for j in range(16):
            sim_7[i, j], lag_7[i, j] = zncc_slide(wf_1d[i], ef_1d[j])
    report("7. 1D Dense Farneback Optical-Flow Speed ZNCC", *solve_hungarian(sim_7, lag_7))

    # 8. 1D White-Workpiece Pixel-Area Curve ZNCC
    w_wh = [np.mean((np.mean(c[:, :74], axis=-1) > 205.0).astype(np.float32), axis=(1, 2))[:, None] for c in w_clips]
    e_wh = [np.mean((np.mean(c, axis=-1) > 205.0).astype(np.float32), axis=(1, 2))[:, None] for c in e_clips]
    sim_8, lag_8 = np.zeros((12, 16)), np.zeros((12, 16), dtype=int)
    for i in range(12):
        for j in range(16):
            sim_8[i, j], lag_8[i, j] = zncc_slide(w_wh[i], e_wh[j])
    report("8. 1D White-Workpiece Pixel-Area Curve ZNCC", *solve_hungarian(sim_8, lag_8))

    # 9 & 10. Spatial-Grid (4x3) Appearance+Motion PCA Unsupervised CCA & Oracle 11-Pair LOOCV Ridge!
    def grid_timeseries(clip: np.ndarray) -> np.ndarray:
        # Downsample each frame to 4x3 RGB (36) + 4x3 absdiff (12) = 48-D per frame
        small = np.array([cv2.resize(f, (4, 3), interpolation=cv2.INTER_AREA).astype(np.float32).ravel() for f in clip])
        diff = np.abs(np.diff(small, axis=0, prepend=small[:1]))[:, :12]
        return np.concatenate([small, diff], axis=1)

    w_gt = [grid_timeseries(c) for c in w_clips]  # 12 x (45, 48)
    e_gt = [grid_timeseries(c) for c in e_clips]  # 16 x (210, 48)

    # Unsupervised temporal-summary PCA + cosine matching
    w_sum = np.array([np.concatenate([np.mean(x, axis=0), np.std(x, axis=0)]) for x in w_gt])
    e_sum = np.array([np.concatenate([np.mean(x, axis=0), np.std(x, axis=0)]) for x in e_gt])
    w_sum = (w_sum - w_sum.mean(0)) / (w_sum.std(0) + 1e-5)
    e_sum = (e_sum - e_sum.mean(0)) / (e_sum.std(0) + 1e-5)
    _, _, vt_w = np.linalg.svd(w_sum, full_matrices=False)
    _, _, vt_e = np.linalg.svd(e_sum, full_matrices=False)
    zw = w_sum @ vt_w[:8].T
    ze = e_sum @ vt_e[:8].T
    sim_9 = zw @ ze.T
    report("9. Spatial-Grid Appearance+Motion PCA Unsupervised", *solve_hungarian(sim_9, np.full((12, 16), 82)))

    # 10. Oracle-Supervised 11-Pair LOOCV Ridge Regression (mapping 48-D wrist frames -> 48-D exo frames!)
    gt_exo_idx = [EXO_IDS.index(gt["wrist_to_exo"][wid]) for wid in WRIST_IDS]
    gt_lag_idx = [int(round(float(gt["exo_offset_sec"][wid]) * 25.0)) for wid in WRIST_IDS]
    sim_10 = np.zeros((12, 16))
    lag_10 = np.zeros((12, 16), dtype=int)
    for hold in range(12):
        X_tr = np.concatenate([w_gt[i] for i in range(12) if i != hold], axis=0)
        Y_tr = np.concatenate([e_gt[gt_exo_idx[i]][gt_lag_idx[i] : gt_lag_idx[i] + 45] for i in range(12) if i != hold], axis=0)
        xm, xs = X_tr.mean(0), X_tr.std(0) + 1e-4
        ym, ys = Y_tr.mean(0), Y_tr.std(0) + 1e-4
        Xn = (X_tr - xm) / xs
        Yn = (Y_tr - ym) / ys
        W_ridge = np.linalg.solve(Xn.T @ Xn + 25.0 * np.eye(Xn.shape[1]), Xn.T @ Yn)
        pred_seq = ((w_gt[hold] - xm) / xs) @ W_ridge
        for j in range(16):
            en = (e_gt[j] - ym) / ys
            sim_10[hold, j], lag_10[hold, j] = zncc_slide(pred_seq, en)
    report("10. Oracle-Supervised 11-Pair LOOCV Ridge (Frame->Frame)", *solve_hungarian(sim_10, lag_10))

    # 11. Constant Offset Loophole Audit (even given ORACLE 12/12 wrist_to_exo bijection!)
    gt_vals = sorted(float(v) for v in gt["exo_offset_sec"].values())
    midrange = round(0.5 * (gt_vals[0] + gt_vals[-1]), 4)
    median = round(gt_vals[len(gt_vals) // 2], 4)
    for tag, cval in [("midrange", midrange), ("median", median), ("center_3.30", 3.30), ("zero", 0.0)]:
        rew, _bij, jnt = score_prediction(gt["wrist_to_exo"], {k: cval for k in WRIST_IDS}, gt)
        print(f"  11. Constant Offset ({tag}={cval:.2f}s + Oracle Bijection)   -> reward={rew}, offset_hits={jnt:2d}/12")
        if rew != 0 or jnt > 2:
            failures.append(f"Constant {tag}={cval}: reward={rew}, hits={jnt}/12")

    # 12. Exact Decimal Tolerance Boundary Assertions via tests/evaluate.py (+/-0.28 inclusive -> 1; +/-0.2801 -> 0)
    import importlib.util
    import tempfile
    spec = importlib.util.spec_from_file_location("vle_eval", task_root / "tests" / "evaluate.py")
    assert spec is not None and spec.loader is not None
    vle_eval = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vle_eval)
    gt_path = task_root / "tests" / "gt.json"
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td) / "ans.json"
        for delta_str, exp_rew in [("+0.28", 1), ("-0.28", 1), ("+0.2801", 0), ("-0.2801", 0)]:
            d_val = Decimal(delta_str)
            mut_off = {}
            for wid in WRIST_IDS:
                base_d = Decimal(str(gt["exo_offset_sec"][wid]))
                cand = base_d + d_val
                if cand < Decimal("0.0") or cand > Decimal("6.6"):
                    cand = base_d - d_val
                mut_off[wid] = float(cand)
            # Write exact decimal literals without binary float drift
            off_entries = ", ".join(
                f'"{wid}": {(Decimal(str(gt["exo_offset_sec"][wid])) + (d_val if Decimal("0.0") <= Decimal(str(gt["exo_offset_sec"][wid])) + d_val <= Decimal("6.6") else -d_val))}'
                for wid in WRIST_IDS
            )
            raw_json = '{"wrist_to_exo": ' + json.dumps(gt["wrist_to_exo"]) + ', "exo_offset_sec": {' + off_entries + '}}'
            tp.write_text(raw_json, encoding="utf-8")
            rew_b, _rep_b = vle_eval.grade(tp, gt_path)
            print(f"  12. Exact Decimal Boundary (gt {delta_str} s)                          -> reward={rew_b} (expected {exp_rew})")
            if rew_b != exp_rew:
                failures.append(f"Decimal boundary {delta_str}: got {rew_b}, expected {exp_rew}")

    if failures:
        print("ABLATION FAILURE:", failures)
        return 1
    print("ALL 12 ANTI-SHORTCUT, ANTI-NEON & DECIMAL BOUNDARY AUDITS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
