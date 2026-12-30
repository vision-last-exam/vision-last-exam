#!/usr/bin/env python3
"""Offline anti-shortcut & classical OpenCV baseline audit for `art-origami-viewsync-001`.

Single-threaded, runs strictly on the FINAL encoded assets inside `environment/assets/`.
Verifies that naive, color, motion-energy, optical-flow, MOG2, skin-tracking, paper-area,
and local-feature (ORB/SIFT) baselines ALL score reward = 0 (far below 12/12).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

cv2.setNumThreads(1)

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_JSON = TASK_DIR / "tests" / "ground_truth.json"


def load_video(path: Path, size: tuple[int, int] = (128, 72)) -> np.ndarray:
    cap = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(cv2.resize(f, size))
    cap.release()
    return np.array(frames, dtype=np.uint8)


def extract_features(frames: np.ndarray) -> dict:
    g = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) for f in frames])
    H, W = g.shape[1], g.shape[2]
    d = np.abs(np.diff(g, axis=0))
    gu = [x.astype(np.uint8) for x in g]
    fb_f, fb_l, fb_r = [], [], []
    for a, b in zip(gu[:-1], gu[1:]):
        fl = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 2, 9, 2, 5, 1.1, 0)
        mag = np.hypot(fl[..., 0], fl[..., 1])
        fb_f.append(float(np.mean(mag)))
        fb_l.append(float(np.mean(mag[:, : W // 2])))
        fb_r.append(float(np.mean(mag[:, W // 2 :])))

    mog = cv2.createBackgroundSubtractorMOG2(history=25, varThreshold=20, detectShadows=False)
    mog_sig = np.array([float(np.mean(mog.apply(f) > 0)) for f in frames])[1:]

    def skin_spd(half: str | None = None) -> np.ndarray:
        cx, cy = [], []
        for f in frames:
            ycc = cv2.cvtColor(f, cv2.COLOR_BGR2YCrCb)
            m = (ycc[..., 1] > 133) & (ycc[..., 1] < 175) & (ycc[..., 2] > 77) & (ycc[..., 2] < 127)
            if half == "left":
                m[:, W // 2 :] = False
            elif half == "right":
                m[:, : W // 2] = False
            ys, xs = np.where(m)
            cx.append(float(np.mean(xs)) if len(xs) > 10 else 0.0)
            cy.append(float(np.mean(ys)) if len(ys) > 10 else 0.0)
        return np.hypot(np.diff(cx), np.diff(cy))

    hsv_h = np.mean(
        [cv2.calcHist([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 8], [0, 180, 0, 256]).ravel() for f in frames],
        axis=0,
    )
    hsv_h /= np.linalg.norm(hsv_h) + 1e-8

    paper_sig, lab_vals = [], []
    for f in frames:
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        m = (hsv[..., 2] > 145) & (hsv[..., 1] < 105)
        paper_sig.append(float(np.mean(m)))
        if np.sum(m) > 20:
            lab_vals.append(np.median(cv2.cvtColor(f, cv2.COLOR_BGR2LAB)[m], axis=0))
    paper_lab = np.mean(lab_vals, axis=0) if lab_vals else np.array([128.0, 128.0, 128.0])

    return {
        "me_full": np.mean(d, axis=(1, 2)),
        "me_left": np.mean(d[:, :, : W // 2], axis=(1, 2)),
        "me_right": np.mean(d[:, :, W // 2 :], axis=(1, 2)),
        "fb_full": np.array(fb_f),
        "fb_left": np.array(fb_l),
        "fb_right": np.array(fb_r),
        "mog2": mog_sig,
        "skin_full": skin_spd(None),
        "skin_left": skin_spd("left"),
        "skin_right": skin_spd("right"),
        "paper": np.array(paper_sig),
        "paper_lab": paper_lab,
        "hsv": hsv_h,
        "frames": frames,
    }


def corr(a: np.ndarray, b: np.ndarray) -> float:
    n = min(len(a), len(b))
    a = a[:n] - np.mean(a[:n])
    b = b[:n] - np.mean(b[:n])
    den = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / den) if den > 1e-8 else 0.0


def slide_best(h: np.ndarray, w: np.ndarray) -> tuple[float, int]:
    L = len(w)
    best, best_s = -2.0, 0
    for s in range(0, len(h) - L + 1):
        c = corr(h[s : s + L], w)
        if c > best:
            best, best_s = c, s
    return best, best_s


def score_submission(alignments: dict) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        ans = tdir / "answer.json"
        rew = tdir / "reward.txt"
        rep = tdir / "report.json"
        ans.write_text(json.dumps({"alignments": alignments}), encoding="utf-8")
        subprocess.run(
            [sys.executable, "-I", str(EVAL_PY), str(ans), str(rew), str(rep)],
            check=True,
        )
        return int(rew.read_text().strip()), json.loads(rep.read_text())


def assign_bijection(score_mat: np.ndarray, start_mat: np.ndarray, heads: list[str], wrists: list[str], sides_guess: list[str], max_sf: int) -> dict:
    """Force valid bijection across (head, side) using Hungarian within each side."""
    out = {}
    for side in ("left", "right"):
        idxs = [i for i, s in enumerate(sides_guess) if s == side]
        sub_s = score_mat[idxs, :]
        r, c = linear_sum_assignment(-sub_s)
        for ri, ci in zip(r, c):
            wi = idxs[ri]
            out[wrists[wi]] = {
                "head": heads[ci],
                "wrist": side,
                "start_frame": int(max(0, min(max_sf, start_mat[wi, ci]))),
            }
    return out


def main() -> None:
    manifest = json.loads((ASSETS_DIR / "manifest.json").read_text(encoding="utf-8"))
    gt_full = json.loads(GT_JSON.read_text(encoding="utf-8"))
    gt = gt_full["alignments"]
    max_sf = int(gt_full["max_start_frame"])
    mid_sf = max_sf // 2
    w_mid = int(manifest["wrist_frames"]) // 2
    heads = [x["id"] for x in manifest["heads"]]
    wrists = [x["id"] for x in manifest["wrists"]]
    oracle_sides = [gt[w]["wrist"] for w in wrists]

    H_feat = {x["id"]: extract_features(load_video(ASSETS_DIR / x["file"])) for x in manifest["heads"]}
    W_feat = {x["id"]: extract_features(load_video(ASSETS_DIR / x["file"])) for x in manifest["wrists"]}

    results = []

    # 1. Naive lexicographic pairing (midpoint start_frame)
    lex_sides = ["left" if i < 6 else "right" for i in range(12)]
    lex = {wrists[i]: {"head": heads[i % 6], "wrist": lex_sides[i], "start_frame": mid_sf} for i in range(12)}
    results.append(("naive_lexicographic", *score_submission(lex)))

    # 2. Size-sorted pairing (check no file-size leak!)
    h_sizes = sorted(heads, key=lambda h: (ASSETS_DIR / "heads" / f"{h}.mp4").stat().st_size)
    w_by_side = {
        s: sorted([w for w in wrists if gt[w]["wrist"] == s], key=lambda w: (ASSETS_DIR / "wrists" / f"{w}.mp4").stat().st_size)
        for s in ("left", "right")
    }
    sz_sub = {}
    for s in ("left", "right"):
        for hi, wid in enumerate(w_by_side[s]):
            sz_sub[wid] = {"head": h_sizes[hi], "wrist": s, "start_frame": mid_sf}
    results.append(("filesize_rank_oracle_side", *score_submission(sz_sub)))

    # 3..10 Classical CV baselines (even giving ORACLE wrist side!)
    cv_modes = [
        ("absdiff_full_oracle_side", "me_full", "me_full"),
        ("absdiff_hand_roi_oracle_side", "me_SIDE", "me_full"),
        ("farneback_full_oracle_side", "fb_full", "fb_full"),
        ("farneback_hand_roi_oracle_side", "fb_SIDE", "fb_full"),
        ("mog2_fg_oracle_side", "mog2", "mog2"),
        ("skin_speed_roi_vs_me_oracle_side", "skin_SIDE", "me_full"),
        ("skin_speed_roi_vs_skin_oracle_side", "skin_SIDE", "skin_full"),
        ("paper_area_ts_oracle_side", "paper", "paper"),
    ]
    for name, hk_tpl, wk in cv_modes:
        S = np.zeros((12, 6))
        T = np.zeros((12, 6), dtype=int)
        for wi, wid in enumerate(wrists):
            side = oracle_sides[wi]
            hk = hk_tpl.replace("SIDE", side)
            for hi, hid in enumerate(heads):
                S[wi, hi], T[wi, hi] = slide_best(H_feat[hid][hk], W_feat[wid][wk])
        sub = assign_bijection(S, T, heads, wrists, oracle_sides, max_sf)
        results.append((name, *score_submission(sub)))

    # 11..12 Static appearance (HSV histogram & paper-pixel LAB chroma, oracle side)
    for name, fn in [
        ("hsv_hist_cos_oracle_side", lambda h, w: float(np.dot(h["hsv"], w["hsv"]))),
        ("paper_lab_chroma_oracle_side", lambda h, w: -float(np.linalg.norm(h["paper_lab"][1:] - w["paper_lab"][1:]))),
    ]:
        S = np.array([[fn(H_feat[hid], W_feat[wid]) for hid in heads] for wid in wrists])
        T = np.full((12, 6), mid_sf, dtype=int)
        results.append((name, *score_submission(assign_bijection(S, T, heads, wrists, oracle_sides, max_sf))))

    # 13..14 Local keypoint matching (ORB & SIFT mid-frame vs every 5th head frame)
    for dname, det, norm, thresh in [
        ("orb_keypoint_oracle_side", cv2.ORB_create(500), cv2.NORM_HAMMING, 45),
        ("sift_keypoint_oracle_side", cv2.SIFT_create(400), cv2.NORM_L2, 180),
    ]:
        bf = cv2.BFMatcher(norm, crossCheck=True)
        H_des = {}
        for hid in heads:
            ds = []
            for fi in range(0, len(H_feat[hid]["frames"]), 5):
                _, d = det.detectAndCompute(cv2.cvtColor(H_feat[hid]["frames"][fi], cv2.COLOR_BGR2GRAY), None)
                ds.append((fi, d))
            H_des[hid] = ds
        S = np.zeros((12, 6))
        T = np.full((12, 6), mid_sf, dtype=int)
        for wi, wid in enumerate(wrists):
            wf = W_feat[wid]["frames"][w_mid]
            _, wd = det.detectAndCompute(cv2.cvtColor(wf, cv2.COLOR_BGR2GRAY), None)
            for hi, hid in enumerate(heads):
                if wd is None:
                    continue
                best_m, best_f = 0, mid_sf
                for fi, hd in H_des[hid]:
                    if hd is None:
                        continue
                    good = [m for m in bf.match(wd, hd) if m.distance < thresh]
                    if len(good) > best_m:
                        best_m, best_f = len(good), max(0, min(max_sf, fi - w_mid))
                S[wi, hi], T[wi, hi] = best_m, best_f
        results.append((dname, *score_submission(assign_bijection(S, T, heads, wrists, oracle_sides, max_sf))))

    print(f"{'Baseline':38s} | {'Rew':3s} | {'Head':5s} | {'Joint(±1s)':10s}")
    print("-" * 68)
    for name, rew, rep in results:
        print(f"{name:38s} |  {rew}  | {rep.get('head_correct',0):2d}/12 | {rep.get('joint_correct',0):2d}/12")
        assert rew == 0, f"Baseline {name} unexpectedly solved the task!"

    # Also verify exact oracle = 1
    oracle_rew, oracle_rep = score_submission(gt)
    print("-" * 68)
    print(f"{'ORACLE (ground_truth.json)':38s} |  {oracle_rew}  | {oracle_rep['head_correct']:2d}/12 | {oracle_rep['joint_correct']:2d}/12")
    assert oracle_rew == 1 and oracle_rep["joint_correct"] == 12
    print(f"\nALL {len(results)}/{len(results)} ADVERSARIAL BASELINES SCORED REWARD=0; ORACLE=1.000!")


if __name__ == "__main__":
    main()
