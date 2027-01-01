#!/usr/bin/env python3
"""Reproducible anti-shortcut audit for game-rhythm-judge-av-001."""
import json
import shutil
import subprocess
from pathlib import Path
import cv2
import numpy as np


def find_ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def loo_eval(X: np.ndarray, y: np.ndarray, name: str) -> None:
    n = len(y)
    c_ok = 0
    nn_ok = 0
    for i in range(n):
        mask = np.ones(n, dtype=bool)
        mask[i] = False
        Xtr, ytr = X[mask], y[mask]
        mu = Xtr.mean(axis=0)
        sd = Xtr.std(axis=0) + 1e-8
        Xtr_n = (Xtr - mu) / sd
        xi_n = (X[i] - mu) / sd
        # Centroid
        best_c, best_d = None, 1e18
        for cls in sorted(set(ytr)):
            d = float(np.linalg.norm(xi_n - Xtr_n[ytr == cls].mean(axis=0)))
            if d < best_d:
                best_d, best_c = d, cls
        if best_c == y[i]:
            c_ok += 1
        # 1-NN
        dists = np.linalg.norm(Xtr_n - xi_n, axis=1)
        if ytr[int(np.argmin(dists))] == y[i]:
            nn_ok += 1
    print(f"  {name:30s}: LOO centroid={c_ok}/{n} ({100*c_ok/n:.0f}%)  1-NN={nn_ok}/{n} ({100*nn_ok/n:.0f}%)  reward={int(max(c_ok, nn_ok)==n)}")


def main() -> None:
    ffmpeg = find_ffmpeg()
    task_root = Path(__file__).resolve().parent.parent
    assets = task_root / "environment" / "assets"
    gmap = json.loads((task_root / "tests" / "gt.json").read_text(encoding="utf-8"))["judgments"]
    cids = sorted(gmap.keys())
    y = np.array([1 if gmap[c] == "has_ok" else 0 for c in cids])

    X_size = []
    X_aud = []
    X_vis = []
    X_border = []
    for c in cids:
        p = assets / f"{c}.mp4"
        X_size.append([p.stat().st_size])

        # Visual + top-border reflection check
        cap = cv2.VideoCapture(str(p))
        prev = None
        diffs = []
        top_rgb = []
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            g = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (128, 108)).astype(np.float32)
            if prev is not None:
                diffs.append(float(np.abs(g - prev).mean()))
            prev = g
            # Top 16px border (closest to arcade screen!) -> checks reflection flash leak
            top_rgb.append(fr[:16, :, :].mean(axis=(0, 1)))
        cap.release()
        diffs = np.array(diffs)
        top_rgb = np.array(top_rgb)
        X_vis.append([diffs.mean(), diffs.std(), diffs.max(), float(np.percentile(diffs, 90))])
        X_border.append(np.concatenate([top_rgb.mean(axis=0), top_rgb.std(axis=0)]))

        # Audio-only coarse summary stats (RMS, flux, band energies, spectral centroid)
        res = subprocess.run(
            [ffmpeg, "-v", "error", "-i", str(p), "-vn", "-ac", "1", "-ar", "48000", "-f", "s16le", "-"],
            capture_output=True,
            check=True,
        )
        sig = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0
        # 10 ms frame RMS
        fr_n = 480
        m = len(sig) // fr_n
        rms = np.sqrt(np.mean(sig[: m * fr_n].reshape(m, fr_n) ** 2, axis=1))
        drms = np.maximum(0.0, np.diff(rms))
        mag = np.abs(np.fft.rfft(sig))
        freqs = np.fft.rfftfreq(len(sig), 1.0 / 48000.0)
        low_e = float(np.mean(mag[(freqs >= 60) & (freqs < 400)] ** 2))
        mid_e = float(np.mean(mag[(freqs >= 400) & (freqs < 2000)] ** 2))
        hi_e = float(np.mean(mag[(freqs >= 2000) & (freqs < 10000)] ** 2))
        cent = float(np.sum(freqs * mag) / (np.sum(mag) + 1e-8))
        X_aud.append([rms.mean(), rms.std(), drms.mean(), drms.max(), low_e, mid_e, hi_e, cent])

    print("=== Anti-Shortcut Audit: game-rhythm-judge-av-001 ===")
    print(f"Majority class baseline       : {max((y==0).sum(), (y==1).sum())}/{len(y)} (50%)  reward=0")
    loo_eval(np.array(X_size, dtype=np.float64), y, "file_size_only")
    loo_eval(np.array(X_border, dtype=np.float64), y, "top_border_screen_reflection")
    loo_eval(np.array(X_vis, dtype=np.float64), y, "visual_motion_energy_only")
    loo_eval(np.array(X_aud, dtype=np.float64), y, "audio_only_coarse_stats")


if __name__ == "__main__":
    main()
