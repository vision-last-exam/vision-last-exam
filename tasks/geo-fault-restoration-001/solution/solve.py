"""Restore channel centre lines in strike/normal coordinates using only the supplied DEM."""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d, map_coordinates
from scipy.signal import find_peaks

U = np.array([1143, 1169])
A = np.deg2rad(46.9)
T = -np.array([np.cos(A), np.sin(A)])
N = np.array([T[1], -T[0]])


def xy(s, h):
    return np.floor(U + s*T + h*N + 0.5).astype(int).tolist()


def section(z, h, sigma=1.0):
    s = np.arange(-3000, 3001)
    x, y = U[:, None] + T[:, None]*s + N[:, None]*h
    keep = (x >= 0) & (x <= 2047) & (y >= 0) & (y <= 2047)
    vals = map_coordinates(z, [y[keep], x[keep]], order=1)
    return s[keep], gaussian_filter1d(vals, sigma, mode="nearest")


def tracks(z, sigma=1.0, span=8):
    # Estimate the trend outside the sharp bend where the modern channel turns.
    # Step out from each section, biasing both fits away from the fault zone.
    profiles = {}
    for h in range(-span-4, 33+span+4):
        s, row = section(z, h, sigma)
        p = find_peaks(-row, prominence=0.05)[0]
        profiles[h] = s[p], row[p]

    def follow(s0, h0, direction, length):
        s = s0
        for i in range(1, length+1):
            h = h0 + direction*i
            positions, elevations = profiles[h]
            j = np.argmin(abs(positions - s))
            if abs(positions[j] - s) > 3:
                break
            s = positions[j]
            yield h, s, elevations[j]

    def fit(s0, h0, bias):
        points = list(follow(s0, h0, -1, span-bias))
        points += list(follow(s0, h0, 1, span+bias))
        if len(points) < 2*span-2:
            return None
        h, s, elev = np.array(points).T
        # Project to the midplane, so the precise scarp position is unnecessary.
        (trend, grade), (strike, height) = np.polyfit(h-16, np.c_[s, elev], 1)
        return np.array([trend, grade, strike, height])

    upstream = fit(0, 0, -4)
    s, row = section(z, 32, sigma)
    results = []
    for j in find_peaks(-row, prominence=0.1)[0]:
        if j < 6 or j+6 >= len(s):
            continue
        downstream = fit(s[j], 32, 2)
        if downstream is None or downstream[1] >= 0:
            continue
        # A horizontal translation preserves strike-relative direction, grade
        # and the projected longitudinal profile better than the absolute DN.
        turn, grade, slip, step = downstream - upstream
        cost = np.linalg.norm([turn, grade, step/32])
        results.append((float(cost), int(s[j]), float(slip), downstream))
    return upstream, sorted(results, key=lambda r: r[0])


def restore(z):
    _, ranked = tracks(z)
    _, s, slip, _ = ranked[0]
    return {"downstream_channel_xy": xy(s, 32),
            "slip_sense": "right_lateral" if slip > 0 else "left_lateral"}


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    dem = np.asarray(Image.open(root / "assets/dem.png"), dtype=float)*0.004
    (root / "answer.json").write_text(json.dumps(restore(dem)) + "\n", encoding="utf-8")
