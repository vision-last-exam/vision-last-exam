#!/usr/bin/env python3
"""Recover the characters from the video alone, to show that the task is solvable.

    python3 recover.py input.mp4 [drawing.png]

Uses only the video, the rules in instruction.md and the 21 character shapes.
It does not read plan.json, gt.json or any output of render.py except the video.
"""
import re
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent


def glyphs():
    """The character shapes from plan.py, without importing or running its plan."""
    src = (HERE / "plan.py").read_text()
    ns = {}
    exec(re.search(r"^GLYPHS = \{.*?^\}", src, re.M | re.S).group(0), ns)
    return ns["GLYPHS"]


def find_marks(video):
    """Pixel position of the red mark in the left and right half of each frame, or NaN."""
    cap, rows = cv2.VideoCapture(video), []
    while True:
        ok, img = cap.read()
        if not ok:
            break
        b, g, r = (img[..., i].astype(np.int16) for i in range(3))
        red = ((r - g > 70) & (r - b > 60) & (g < 110)).astype(np.uint8)
        half, row = img.shape[1] // 2, []
        for x0 in (0, half):
            n, _, st, cen = cv2.connectedComponentsWithStats(red[:, x0:x0 + half])
            i = 1 + int(np.argmax(st[1:, 4])) if n > 1 else 0
            row.append((cen[i][0] + x0, cen[i][1], st[i, 4]) if i and st[i, 4] > 60 else (np.nan,) * 3)
        rows.append(row)
    return np.array(rows, float), cap.get(cv2.CAP_PROP_FPS)


def knob_angle(p):
    """Clockwise angle in degrees, after mapping the mark's elliptical track to a circle."""
    full = p[:, 2] > 0.85 * np.nanmedian(p[:, 2])            # partly covered marks have a shifted centre
    pts = p[full, :2]
    c, axes, tilt = cv2.fitEllipse(pts.astype(np.float32))
    t = np.radians(tilt)
    rot = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
    circle = (rot.T @ np.diag([2 / axes[0], 2 / axes[1]]) @ rot @ (pts - c).T).T
    raw = np.degrees(np.arctan2(circle[:, 0], -circle[:, 1]))
    frames = np.flatnonzero(full)
    angle = np.degrees(np.unwrap(np.radians(raw)))           # nearest turn: valid below half a turn per gap
    return np.interp(np.arange(len(p)), frames, angle - angle[0]), np.diff(frames).max(), full.mean()


def dense(path, step=0.05):
    out = [np.asarray(path[:1], float)]
    for a, b in zip(path, path[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out.append(a + (b - a) * np.arange(1, n + 1)[:, None] / n)
    return np.concatenate(out)


def distance(p, q):
    """Mean distance between two paths compared in drawing order (dynamic time warping)."""
    d = np.linalg.norm(p[:, None] - q[None], axis=2)
    acc = np.full((len(p) + 1, len(q) + 1), np.inf)
    acc[0, 0] = 0
    for i in range(len(p)):
        for j in range(len(q)):
            acc[i + 1, j + 1] = d[i, j] + min(acc[i, j], acc[i, j + 1], acc[i + 1, j])
    return acc[-1, -1] / max(len(p), len(q))


def main():
    marks, fps = find_marks(sys.argv[1])
    tracks = [knob_angle(marks[:, k]) for k in (0, 1)]
    for name, (_, gap, seen) in zip(("left", "right"), tracks):
        print(f"{name} knob: mark fully visible in {seen:.0%} of frames, longest time between sightings {gap / fps:.2f} s")
    xy = np.stack([tracks[0][0], tracks[1][0]], 1)
    lo, hi = np.percentile(xy[:, 1], [0.5, 99.5])
    xy = (xy - [0, lo]) / ((hi - lo) / 5) - [0, 1]          # joining line at y = -1, top of characters at y = 4
    if len(sys.argv) > 2:
        p = xy - xy.min(0)
        img = np.full((int(p[:, 1].max() * 40) + 60, int(p[:, 0].max() * 40) + 60, 3), 255, np.uint8)
        q = np.stack([p[:, 0] * 40 + 30, img.shape[0] - 30 - p[:, 1] * 40], 1)
        cv2.polylines(img, [np.int32(q * 16)], False, (0, 0, 0), 3, cv2.LINE_AA, 4)
        cv2.imwrite(sys.argv[2], img)

    above = xy[:, 1] > -0.5
    edges = np.flatnonzero(np.diff(np.r_[False, above, False].astype(int)))
    shapes, text = glyphs(), ""
    for a, b in zip(edges[::2], edges[1::2]):
        part = xy[a:b]
        if np.ptp(part[:, 1]) < 2:
            continue
        seg = dense(part[np.r_[True, np.linalg.norm(np.diff(part, axis=0), axis=1) > 0.02]], 0.1)[::2]
        scores = {}
        for ch, g in shapes.items():
            ref = dense([(g[0][0], -.5), *g, (g[-1][0], -.5)], 0.1)[::2]
            shift = (seg[:, 0].min() + seg[:, 0].max() - ref[:, 0].min() - ref[:, 0].max()) / 2
            scores[ch] = distance(seg - [shift, 0], ref)
        best = sorted(scores, key=scores.get)[:2]
        print(f"  {best[0]}  error {scores[best[0]]:.3f} grid units; next best {best[1]} at {scores[best[1]]:.3f}")
        text += best[0]
    print("recovered:", text)


if __name__ == "__main__":
    main()
