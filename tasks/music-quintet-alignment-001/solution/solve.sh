#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json, os, shutil, subprocess
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
FFMPEG = os.environ.get("VLE_FFMPEG") or shutil.which("ffmpeg")
if not FFMPEG:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

SCALE_C = [0, 2, 4, 5, 7, 9, 11]
CLEF_BASES = [30, 30, 24, 24, 18]  # Vn1(treble), Vn2(treble), Va1(alto), Va2(alto), Vc(bass)


def diatonic_to_midi(d_idx: int) -> int:
    octv, deg = divmod(d_idx, 7)
    return 12 * (octv + 1) + SCALE_C[deg]


def score_to_pitch_roll(png_path: Path, n_bins: int = 120) -> np.ndarray:
    img = cv2.imread(str(png_path), cv2.IMREAD_GRAYSCALE)
    H, W = img.shape
    ink = (img < 145).astype(np.uint8)
    line_ys = np.where(ink.mean(axis=1) > 0.45)[0]
    groups = []
    for y in line_ys:
        if not groups or y - groups[-1][-1] > 2:
            groups.append([y])
        else:
            groups[-1].append(y)
    lines = [float(np.mean(g)) for g in groups]
    staves = [lines[i:i + 5] for i in range(0, len(lines) - 4, 5)]

    y_top_all, y_bot_all = int(staves[0][0]), int(staves[-1][-1])
    col_cov = ink[y_top_all:y_bot_all + 1, :].mean(axis=0)
    bar_xs_raw = np.where(col_cov > 0.85)[0]
    bar_xs = []
    for x in bar_xs_raw:
        if not bar_xs or x - bar_xs[-1][-1] > 4:
            bar_xs.append([x])
        else:
            bar_xs[-1].append(x)
    bars = [float(np.mean(g)) for g in bar_xs if np.mean(g) > 70]

    no_staff = ink.copy()
    for y_l in line_ys:
        y_up, y_dn = max(0, y_l - 2), min(H - 1, y_l + 2)
        thin = (ink[y_up, :] == 0) & (ink[y_dn, :] == 0)
        no_staff[y_l, thin] = 0
    closed = cv2.morphologyEx(no_staff, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    inv = (1 - closed).astype(np.uint8)
    nh_h, lbl_h, st_h, _ = cv2.connectedComponentsWithStats(inv)
    filled = closed.copy()
    for k in range(1, nh_h):
        w, h, a = st_h[k, cv2.CC_STAT_WIDTH], st_h[k, cv2.CC_STAT_HEIGHT], st_h[k, cv2.CC_STAT_AREA]
        if 3 <= w <= 18 and 3 <= h <= 14 and a <= 160:
            filled[lbl_h == k] = 1
    v_open = cv2.morphologyEx(filled, cv2.MORPH_OPEN, np.ones((5, 1), np.uint8))
    nh_mask = cv2.morphologyEx(v_open, cv2.MORPH_OPEN, np.ones((4, 6), np.uint8))
    nh_mask[:, :85] = 0

    x0 = 85.0
    if not bars or bars[-1] < W - 40:
        bars.append(float(W - 10))
    edges = [x0] + [b for b in bars if b > x0 + 20]
    n_meas = max(1, len(edges) - 1)

    def x_to_bin(x: float) -> float:
        for mi in range(n_meas):
            if x <= edges[mi + 1] or mi == n_meas - 1:
                frac = np.clip((x - edges[mi]) / max(1.0, edges[mi + 1] - edges[mi]), 0.0, 1.0)
                return (mi + frac) / n_meas * n_bins
        return n_bins - 1.0

    staff_notes = [[] for _ in range(5)]
    num, _, stats, ctrs = cv2.connectedComponentsWithStats(nh_mask)
    for k in range(1, num):
        w, h, area = stats[k, cv2.CC_STAT_WIDTH], stats[k, cv2.CC_STAT_HEIGHT], stats[k, cv2.CC_STAT_AREA]
        if not (6 <= w <= 24 and 5 <= h <= 18 and 30 <= area <= 320):
            continue
        cx, cy = float(ctrs[k][0]), float(ctrs[k][1])
        si = int(np.argmin([abs(cy - st[2]) for st in staves]))
        st = staves[si]
        sp = float(np.median(np.diff(st)))
        step = int(round((st[4] - cy) / (0.5 * sp)))
        midi = diatonic_to_midi(CLEF_BASES[si] + step)
        mi_note = next((m for m in range(n_meas) if cx <= edges[m + 1]), n_meas - 1)
        staff_notes[si].append((cx, midi, mi_note))

    roll60 = np.zeros((n_bins, 60), dtype=np.float32)
    roll12 = np.zeros((n_bins, 12), dtype=np.float32)
    for si in range(5):
        ns = sorted(staff_notes[si], key=lambda z: z[0])
        for idx, (cx, midi, mi_note) in enumerate(ns):
            b0 = int(np.clip(round(x_to_bin(cx)), 0, n_bins - 1))
            m_end = int(round((mi_note + 1) / n_meas * n_bins))
            if idx + 1 < len(ns) and ns[idx + 1][2] == mi_note:
                b1 = int(np.clip(round(x_to_bin(ns[idx + 1][0])), b0 + 1, m_end))
            else:
                b1 = max(b0 + 1, min(n_bins, m_end))
            for b in range(b0, b1):
                if 36 <= midi < 96:
                    roll60[b, midi - 36] += 1.0
                    if midi + 12 < 96:
                        roll60[b, midi + 12 - 36] += 0.25
                roll12[b, midi % 12] += 1.0
    r60 = roll60 / (np.linalg.norm(roll60, axis=1, keepdims=True) + 1e-6)
    r12 = roll12 / (np.linalg.norm(roll12, axis=1, keepdims=True) + 1e-6)
    return np.hstack([0.65 * r60, 0.35 * r12])


def audio_to_pitch_roll(mp4_path: Path, n_bins: int = 120) -> np.ndarray:
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(mp4_path), "-ac", "1", "-ar", "22050", "-f", "f32le", "-"],
        capture_output=True, check=True,
    ).stdout
    y = np.frombuffer(raw, dtype=np.float32)
    sr = 22050
    nfft = 8192
    win = np.hanning(nfft)
    starts = np.linspace(0, max(1, len(y) - nfft), n_bins).astype(int)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    midi_f = 440.0 * (2.0 ** ((np.arange(36, 96) - 69.0) / 12.0))
    roll60 = np.zeros((n_bins, 60), dtype=np.float32)
    for bi, s in enumerate(starts):
        seg_y = y[s:s + nfft]
        if len(seg_y) < nfft:
            seg_y = np.pad(seg_y, (0, nfft - len(seg_y)))
        spec = np.abs(np.fft.rfft(seg_y * win))
        for mi, mf in enumerate(midi_f):
            m1 = (freqs >= mf * 0.975) & (freqs <= mf * 1.025)
            m2 = (freqs >= mf * 1.975) & (freqs <= mf * 2.025)
            roll60[bi, mi] = (float(spec[m1].max()) if m1.any() else 0.0) + 0.3 * (float(spec[m2].max()) if m2.any() else 0.0)
    roll60 = np.log1p(roll60 * 4.0)
    roll60 = np.maximum(0.0, roll60 - np.percentile(roll60, 60, axis=1, keepdims=True))
    roll12 = np.zeros((n_bins, 12), dtype=np.float32)
    for mi in range(60):
        roll12[:, (36 + mi) % 12] += roll60[:, mi]
    r60 = roll60 / (np.linalg.norm(roll60, axis=1, keepdims=True) + 1e-6)
    r12 = roll12 / (np.linalg.norm(roll12, axis=1, keepdims=True) + 1e-6)
    return np.hstack([0.65 * r60, 0.35 * r12])


def dtw_sim(A: np.ndarray, B: np.ndarray) -> float:
    S = A @ B.T
    N, M = S.shape
    dp = np.full((N + 1, M + 1), -1e9, dtype=np.float64)
    dp[0, 0] = 0.0
    for i in range(1, N + 1):
        for j in range(1, M + 1):
            dp[i, j] = S[i - 1, j - 1] + max(dp[i - 1, j - 1], dp[i - 1, j], dp[i, j - 1])
    return float(dp[N, M] / (N + M))


score_files = sorted((WS / "scores").glob("score_*.png"))
clip_files = sorted((WS / "clips").glob("clip_*.mp4"))
S_rolls = [score_to_pitch_roll(p) for p in score_files]
A_rolls = [audio_to_pitch_roll(p) for p in clip_files]

K = len(score_files)
M = np.zeros((K, K), dtype=np.float64)
for i in range(K):
    for j in range(K):
        M[i, j] = dtw_sim(S_rolls[i], A_rolls[j])

ri, cj = linear_sum_assignment(-M)
matches = {score_files[i].stem: clip_files[j].stem for i, j in zip(ri, cj)}
(WS / "answer.json").write_text(json.dumps({"matches": matches}, indent=2) + "\n", encoding="utf-8")
PY
