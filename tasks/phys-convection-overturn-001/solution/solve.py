"""Blind video-only physical oracle for `phys-convection-overturn-001`.

Reads only /workspace/beakers/run_01.mp4 .. run_13.mp4.
Locates each beaker's vertical graduation scale from left-wall tick periodicity,
tracks the sharp green-channel vertical density-interface gradient over time,
identifies convective breakthrough and knee-arrested double-diffusive terrace
height, and writes /workspace/answer.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d


def estimate_beaker_scale(im0: np.ndarray) -> tuple[float, float]:
    """Estimate fractional y-coordinates (from top, 0..1) of the 1000 mL and 200 mL
    printed graduation marks using vertical black-hat filtering on the left glass rim."""
    H, W = im0.shape[:2]
    gray = cv2.cvtColor(im0, cv2.COLOR_BGR2GRAY)
    strip = gray[:, :max(8, int(0.08 * W))]
    # Vertical black-hat isolates thin dark horizontal graduation ticks while rejecting dark syrup and curved glass shading
    bh = cv2.morphologyEx(strip, cv2.MORPH_BLACKHAT, np.ones((7, 1), np.uint8)).astype(np.float32)
    tick_sig = np.percentile(bh, 80, axis=1)
    tick_sig = tick_sig / (float(np.percentile(tick_sig, 96)) + 1e-4)

    best_score = -1e9
    best_pair = (0.150, 0.803)
    for y1000 in np.linspace(0.130, 0.184, 28):
        for dy100 in np.linspace(0.079, 0.0835, 19):
            ys = [y1000 + k * dy100 for k in range(9)]
            if ys[-1] > 0.825:
                continue
            sc = 0.0
            for k, yf in enumerate(ys):
                yi = int(round(yf * H))
                w = 1.5 if k % 2 == 0 else 0.7
                sc += w * float(tick_sig[max(0, yi - 2):min(H, yi + 3)].max())
            sc -= 25.0 * ((y1000 - 0.150) ** 2 + 4.0 * (dy100 - 0.0816) ** 2)
            if sc > best_score:
                best_score = sc
                best_pair = (float(y1000), float(y1000 + 8.0 * dy100))
    return best_pair


def analyze_video(mp4_path: Path) -> dict:
    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        raise RuntimeError(f'Cannot open {mp4_path}')
    profs = []
    im0 = None
    while True:
        ok, im = cap.read()
        if not ok:
            break
        if im0 is None:
            im0 = im.copy()
        h, w = im.shape[:2]
        g = im[:, int(0.28 * w):int(0.92 * w), 1].astype(np.float64).mean(axis=1)[::-1]
        profs.append(g)
    cap.release()
    assert im0 is not None and len(profs) >= 10

    P = np.array(profs)
    K, H = P.shape
    ts = np.arange(K, dtype=np.float64) * 5.0
    sig_y = max(3.0, 0.012 * H)

    y1000, y200 = estimate_beaker_scale(im0)

    def hfrac_to_ml(h_from_bottom: float) -> int:
        y_top = 1.0 - h_from_bottom
        ml = 200.0 + (y200 - y_top) / (y200 - y1000) * 800.0
        return max(0, int(round(ml)))

    k0 = int(np.argmax(np.gradient(gaussian_filter1d(P[0], sig_y))))
    h0_f = k0 / H

    h_ab = np.empty(K, dtype=np.float64)
    for t_i in range(K):
        dg = np.gradient(gaussian_filter1d(P[t_i], sig_y))
        ka = int(np.argmax(dg[k0 + 1:])) + k0 + 1
        h_ab[t_i] = ka / H

    ha_s = gaussian_filter1d(h_ab, 3.0)
    idx = np.where((ts > 120.0) & (ha_s > h0_f + 0.08))[0]
    if len(idx) == 0:
        t_over = float(ts[-1])
        terrace_formed = False
        h1_f = h0_f
    else:
        j0 = int(idx[0])
        t_over = float(ts[j0])
        if t_over > ts[-1] - 120.0:
            terrace_formed = False
            h1_f = h0_f
        else:
            terrace_formed = True
            dh_dt = np.gradient(gaussian_filter1d(h_ab, 4.0), ts)
            j_pk = j0 + int(np.argmax(dh_dt[j0:min(K, j0 + 40)]))
            pk_v = float(dh_dt[j_pk])
            j_kn = j_pk + 2
            while j_kn < K - 6 and dh_dt[j_kn] > max(0.00035, 0.18 * pk_v):
                j_kn += 1
            h1_f = float(np.median(h_ab[j_kn:min(K, j_kn + 15)]))

    return {
        'initial_ml': hfrac_to_ml(h0_f),
        'overturn_s': int(round(t_over)),
        'terrace_formed': bool(terrace_formed),
        'terrace_ml': hfrac_to_ml(h1_f) if terrace_formed else None,
    }


def main():
    ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/workspace')
    runs = {}
    for mp4 in sorted((ws / 'beakers').glob('run_*.mp4')):
        runs[mp4.stem] = analyze_video(mp4)
    (ws / 'answer.json').write_text(json.dumps({'runs': runs}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
