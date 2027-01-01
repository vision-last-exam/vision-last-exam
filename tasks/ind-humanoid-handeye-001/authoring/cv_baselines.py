#!/usr/bin/env python3
"""Test 4 generic classical CV baselines (TASK_DESIGN.md §2.1 #5) on head<->wrist matching."""
import glob, os, sys
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

def load_video(path):
    cap = cv2.VideoCapture(path)
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    return frames

def extract_feats(frames):
    n = len(frames)
    # 1. Mean HSV hist
    hists = []
    pink_ts = np.zeros(n, dtype=np.float64)
    motion_ts = np.zeros(n, dtype=np.float64)
    prev_g = None
    for i, f in enumerate(frames):
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        h = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256]).flatten()
        h /= (np.linalg.norm(h) + 1e-8)
        hists.append(h)
        # Pink plate mask in HSV: H in [150, 180] or [0, 15], S in [30, 180], V > 120
        m1 = cv2.inRange(hsv, (145, 30, 120), (180, 200, 255))
        m2 = cv2.inRange(hsv, (0, 30, 120), (15, 200, 255))
        pink_ts[i] = float(np.count_nonzero(m1 | m2)) / (f.shape[0] * f.shape[1])
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev_g is not None:
            motion_ts[i] = float(np.mean(np.abs(g - prev_g)))
        prev_g = g
    def znorm(x):
        s = np.std(x)
        return (x - np.mean(x)) / (s + 1e-8)
    # SIFT on 5 sampled frames
    sift = cv2.SIFT_create(nfeatures=200)
    des_list = []
    for idx in np.linspace(0, n - 1, 5, dtype=int):
        _, des = sift.detectAndCompute(cv2.cvtColor(frames[idx], cv2.COLOR_BGR2GRAY), None)
        if des is not None:
            des_list.append(des)
    return {
        "hist": np.mean(hists, axis=0),
        "pink": znorm(pink_ts),
        "motion": znorm(motion_ts),
        "sift": np.vstack(des_list) if des_list else np.zeros((1, 128), np.float32),
    }

def score_matrix(sim, name):
    r, c = linear_sum_assignment(-sim)
    hits = int(np.sum(r == c))
    n = len(r)
    print(f"[{name:24s}] Hungarian hits = {hits:2d}/{n} (reward={int(hits == n)}) | diag_mean={np.mean(np.diag(sim)):.3f} off_mean={np.mean(sim[~np.eye(n, dtype=bool)]):.3f}")

def main():
    clip_dir = sys.argv[1]
    eps = [int(x) for x in sys.argv[2].split(",")]
    heads, wrists = [], []
    for ep in eps:
        heads.append(extract_feats(load_video(f"{clip_dir}/head_ep{ep:02d}.mp4")))
        wrists.append(extract_feats(load_video(f"{clip_dir}/wrist_ep{ep:02d}.mp4")))
    n = len(eps)
    sim_hist = np.zeros((n, n))
    sim_pink = np.zeros((n, n))
    sim_mot = np.zeros((n, n))
    sim_sift = np.zeros((n, n))
    bf = cv2.BFMatcher()
    for i in range(n):
        for j in range(n):
            sim_hist[i, j] = np.dot(heads[i]["hist"], wrists[j]["hist"]) / (
                np.linalg.norm(heads[i]["hist"]) * np.linalg.norm(wrists[j]["hist"]) + 1e-8
            )
            sim_pink[i, j] = float(np.mean(heads[i]["pink"] * wrists[j]["pink"]))
            sim_mot[i, j] = float(np.mean(heads[i]["motion"] * wrists[j]["motion"]))
            matches = bf.knnMatch(heads[i]["sift"], wrists[j]["sift"], k=2)
            good = sum(1 for m_n in matches if len(m_n) == 2 and m_n[0].distance < 0.75 * m_n[1].distance)
            sim_sift[i, j] = good
    score_matrix(sim_hist, "HSV Color Histogram")
    score_matrix(sim_pink, "Pink-Mask Temporal Corr")
    score_matrix(sim_mot, "Motion-Energy Corr")
    score_matrix(sim_sift, "SIFT Keypoint Matches")

if __name__ == "__main__":
    main()
