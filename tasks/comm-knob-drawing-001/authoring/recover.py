#!/usr/bin/env python3
"""Recover the characters from the video alone, to show that the task is solvable.

    python3 recover.py input.mp4 [drawing.png]

Uses only the video, the rules in instruction.md and the 21 character shapes.
It does not read plan.json, gt.json or any output of render.py except the video.
"""
import re
import sys
from multiprocessing import get_context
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


def skin(img):
    """Hands: clearly warmer than the pale knobs."""
    b, r = img[..., 0].astype(np.int16), img[..., 2].astype(np.int16)
    return ((r - b) > 30).astype(np.uint8)


def ring(r0, r1):
    n = int(r1) + 1
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    k = ((x * x + y * y >= r0 * r0) & (x * x + y * y <= r1 * r1)).astype(np.float32)
    return k / k.sum()


def open_frame(cap):
    ok, img = cap.read()
    return img if ok else None


def steady(first, img, pts):
    """Transform that maps this frame back onto the first one, from fixed points on the toy."""
    cur, ok, _ = cv2.calcOpticalFlowPyrLK(first, cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), pts, None, winSize=(41, 41), maxLevel=3)
    m, _ = cv2.estimateAffinePartial2D(cur[ok[:, 0] == 1], pts[ok[:, 0] == 1], ransacReprojThreshold=1.5)
    return m


def find_caps(video):
    """Outline of each knob's pale face, as an ellipse in first-frame coordinates."""
    img = open_frame(cv2.VideoCapture(video))
    pale = ((img.min(2) > 200) & (np.ptp(img, axis=2) < 25)).astype(np.uint8)
    pale = cv2.morphologyEx(pale, cv2.MORPH_OPEN, np.ones((9, 9)))
    out = []
    for x0 in (0, img.shape[1] // 2):
        half = pale[:, x0:x0 + img.shape[1] // 2].copy()
        cs, _ = cv2.findContours(half, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        hull = cv2.convexHull(max(cs, key=cv2.contourArea))
        (cx, cy), axes, tilt = cv2.fitEllipse(hull)
        out.append(((cx + x0, cy), axes, tilt))
    return out


def scan(job):
    """Best notch candidate for both knobs in a range of frames: x, y, relative contrast."""
    video, start, stop, caps = job
    cv2.setNumThreads(1)
    cap = cv2.VideoCapture(video)
    first = cv2.cvtColor(open_frame(cap), cv2.COLOR_BGR2GRAY)
    fixed = np.zeros_like(first)
    fixed[: int(first.shape[0] * .38)] = 255                 # the taped card and the toy's edges
    pts = cv2.goodFeaturesToTrack(first, 200, .02, 15, mask=fixed)
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    disc, around, rows = ring(0, 9), ring(17, 23), []
    for _ in range(start, stop):
        img = open_frame(cap)
        m, row = steady(first, img, pts), []
        for (cx, cy), axes, tilt in caps:
            half = int(max(axes) / 2) + 30
            x0, y0 = int(cx) - half, int(cy) - half
            view = cv2.warpAffine(img, m - [[0, 0, x0], [0, 0, y0]], (2 * half, 2 * half))
            grey = view.mean(2).astype(np.float32)
            inside = np.zeros(grey.shape, np.uint8)
            cv2.ellipse(inside, ((cx - x0, cy - y0), (axes[0] * .80, axes[1] * .80), tilt), 1, -1)
            hand = cv2.dilate(skin(view), np.ones((29, 29)))
            level = cv2.filter2D(grey, -1, around)
            spread = np.sqrt(np.maximum(cv2.filter2D(grey * grey, -1, around) - level ** 2, 0)) / level
            dip = (level - cv2.filter2D(grey, -1, disc)) / level
            dip[(inside == 0) | (hand > 0) | (spread > .03)] = 0
            y, x = np.unravel_index(int(np.argmax(dip)), dip.shape)
            row.append((x + x0, y + y0, dip[y, x]))
        rows.append(row)
    return rows


def find_marks(video):
    """Notch position in every frame for both knobs, or NaN when it is not clearly visible."""
    cap = cv2.VideoCapture(video)
    n, fps, caps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS), find_caps(video)
    cuts = np.linspace(0, n, 17).astype(int)
    with get_context("spawn").Pool(8) as pool:       # a plain fork can deadlock after OpenCV has started threads
        rows = sum(pool.map(scan, [(video, a, b, caps) for a, b in zip(cuts, cuts[1:])], 1), [])
    marks = np.array(rows, float)
    marks[marks[..., 2] < .03] = np.nan
    return marks, fps


def knob_angle(p):
    """Clockwise angle in degrees, after mapping the notch's elliptical track to a circle."""
    good = ~np.isnan(p[:, 0])
    for _ in range(3):                                       # refit without detections that are off the track
        c, axes, tilt = cv2.fitEllipse(p[good, :2].astype(np.float32))
        t = np.radians(tilt)
        rot = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        circle = (rot.T @ np.diag([2 / axes[0], 2 / axes[1]]) @ rot @ (p[:, :2] - c).T).T
        good = np.abs(np.linalg.norm(circle, axis=1) - 1) < .06
    raw = np.arctan2(circle[good, 0], -circle[good, 1])
    frames = np.flatnonzero(good)
    angle = np.degrees(np.unwrap(raw))                       # nearest turn: valid below half a turn per gap
    return np.interp(np.arange(len(p)), frames, angle - angle[0]), np.diff(frames).max(), good.mean()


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
        print(f"{name} knob: notch found in {seen:.0%} of frames, longest time between sightings {gap / fps:.2f} s")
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
