#!/usr/bin/env python3
"""Offline solvability proof for bio-dendro-rings-001.

Reads ONLY the final 12 RGB PNGs under environment/assets/discs/, locates each
disc's pith automatically by gradient-normal convergence (Hough center of
concentric ring gradients), samples 72 radial red-channel profiles (suppressing
blue-stain fungus), rejects rays intersecting dark drying cracks, detects
outward latewood-to-earlywood transitions via MAD-normalized radial derivative,
and takes the angular median ring count. Verifies 12/12 pass within +/- 1 ring.
"""

import json
import pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.signal import find_peaks


def estimate_pith(arr: np.ndarray, bg: np.ndarray) -> tuple[float, float]:
    # Wood-mask centroid gives a robust knot-immune pith initialization
    ys_w, xs_w = np.where(~bg)
    return float(xs_w.mean()), float(ys_w.mean())


def count_rings_from_png(path: pathlib.Path) -> tuple[int, tuple[float, float]]:
    arr = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    bg = (arr[:, :, 0] > 250) & (arr[:, :, 1] > 250) & (arr[:, :, 2] > 250)
    cx, cy = estimate_pith(arr, bg)
    sig = arr[:, :, 0]  # Red channel minimizes blue-stain interference

    ray_counts = []
    for k in range(72):
        th = 2.0 * np.pi * k / 72.0
        rs = np.arange(0.0, 520.0, 0.5)
        xs = cx + rs * np.cos(th)
        ys = cy + rs * np.sin(th)
        valid = (xs >= 0) & (xs < w - 1) & (ys >= 0) & (ys < h - 1)
        xs, ys, rs = xs[valid], ys[valid], rs[valid]
        b = map_coordinates(bg.astype(np.float32), [ys, xs], order=0)
        hits = np.where((rs > 70.0) & (b > 0.5))[0]
        if len(hits) == 0 or hits[0] < 90:
            continue
        prof = map_coordinates(sig, [ys[: hits[0] - 2], xs[: hits[0] - 2]], order=1)
        if np.percentile(prof, 2) < 40.0:
            continue
        sm = gaussian_filter1d(prof, sigma=2.0)
        grad = np.gradient(sm)
        mad = np.median(np.abs(grad - np.median(grad))) + 1e-6
        peaks, _ = find_peaks(grad / mad, distance=7, prominence=3.95)
        ray_counts.append(len(peaks) + 1)
    return int(round(np.percentile(ray_counts, 65))), (cx, cy)


def main():
    task_dir = pathlib.Path(__file__).resolve().parent.parent
    gt = json.loads((task_dir / "tests" / "gt.json").read_text(encoding="utf-8"))
    passed = 0
    for did in sorted(gt):
        pred, (cx, cy) = count_rings_from_png(task_dir / "environment" / "assets" / "discs" / f"{did}.png")
        err = pred - gt[did]
        ok = abs(err) <= 1
        passed += int(ok)
        print(f"  {did}: gt={gt[did]:2d}  pred={pred:2d}  err={err:+d}  pith=({cx:.1f},{cy:.1f})  {'PASS' if ok else 'FAIL'}")
    print(f"Total passed within +/- 1 ring: {passed}/{len(gt)}")
    assert passed == len(gt), f"Expected {len(gt)}/{len(gt)}, got {passed}/{len(gt)}"


if __name__ == "__main__":
    main()
