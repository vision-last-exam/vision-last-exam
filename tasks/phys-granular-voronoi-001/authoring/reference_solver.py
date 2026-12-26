#!/usr/bin/env python3
"""Estimate the chronology, camera registrations and tagged paths from public pixels."""
import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import Delaunay, cKDTree
from scipy.spatial.distance import cdist

SIDE = 368
CENTER = (SIDE - 1) / 2
GAPS = range(5, 17)
BOUND = 64
FFT_SIZE = 480


def symmetry(code):
    reflection = np.diag([-1, 1]) if code >= 4 else np.eye(2, dtype=int)
    return reflection @ np.linalg.matrix_power(np.array([[0, -1], [1, 0]]), code % 4)


D4 = [symmetry(k) for k in range(8)]


def warp(image, code):
    return np.ascontiguousarray(np.rot90(np.fliplr(image) if code >= 4 else image, code % 4))


def peaks(score, threshold, offset):
    y, x = np.where((score == cv2.dilate(score, np.ones((15, 15), np.uint8))) &
                    (score > threshold))
    keep = (y >= 1) & (y < score.shape[0]-1) & (x >= 1) & (x < score.shape[1]-1)
    y, x = y[keep], x[keep]
    z = score[y, x]

    def refine(a, b):
        return 0.5 * (a-b) / (a+b-2*z-1e-7)

    points = np.c_[x + refine(score[y, x-1], score[y, x+1]),
                   y + refine(score[y-1, x], score[y+1, x])] + offset
    i, j = cKDTree(points).query_pairs(9, output_type="ndarray").T
    return np.delete(points, np.where(z[i] < z[j], i, j), axis=0)


def gaussian(green):
    field = cv2.GaussianBlur(green.astype(np.float32), (0, 0), 2.6)
    return peaks(field, 85, [0, 0])


def frames(path):
    reader = cv2.VideoCapture(str(path))
    try:
        while True:
            ok, frame = reader.read()
            if not ok:
                break
            yield frame[:, :, 1].copy()
    finally:
        reader.release()


def observe(assets, query, detector):
    seeds = np.array(list(query["seeds"].values()), dtype=np.float32)
    anchor = next(frames(assets / (query["anchor"] + ".mp4")))
    if detector == "template":
        patches = [cv2.getRectSubPix(anchor, (19, 19), tuple(p)) for p in seeds]
        template = np.mean(patches, axis=0).round().astype(np.uint8)
    else:
        # Estimate the illumination bias only from the public anchor coordinates.
        spots = gaussian(anchor)
        bias = np.median(spots[cdist(seeds, spots).argmin(1)] - seeds, axis=0)
    observations = {}
    for path in sorted(assets.glob("clip_*.mp4")):
        points = []
        for n, frame in enumerate(frames(path)):
            if detector == "template":
                if n == 0:
                    # Only used for the appearance of a single disk. All eight
                    # camera hypotheses remain in the registration search.
                    def quality(patch):
                        corr = cv2.matchTemplate(frame, patch, cv2.TM_CCOEFF_NORMED)
                        return np.partition(corr.ravel(), -250)[-250:].mean()
                    patch = max((warp(template, k) for k in range(8)), key=quality)
                field = cv2.matchTemplate(frame, patch, cv2.TM_CCOEFF_NORMED)
                p = peaks(field, 0.51, [9, 9])
            else:
                p = gaussian(frame)
                if n == 0:
                    # The bright lobe points away from the mean of the
                    # surrounding annulus. Use the closest cardinal direction.
                    inside = p[np.minimum(p, SIDE-1-p).min(1) > 13]
                    avg = np.mean([cv2.getRectSubPix(frame, (23, 23), tuple(v))
                                   for v in inside.astype(np.float32)], axis=0)
                    dirs = np.array([[1, 0], [0, -1], [-1, 0], [0, 1]])
                    axis = max(dirs, key=lambda u: avg[11-5*u[1], 11-5*u[0]] -
                               float(avg[11+5*u[1], 11+5*u[0]]))
                    correction = np.linalg.norm(bias) * axis
                p -= correction
                p = p[np.minimum(p, SIDE-1-p).min(axis=1) > 9]
            points.append(p)
        observations[path.stem] = points
    return observations


def endpoint(seq):
    """Velocity toward the missing interval, with local Delaunay regularization."""
    x = seq[0]
    pts = [x]
    for candidates in seq[1:4]:
        pts.append(candidates[cKDTree(candidates).query(pts[-1])[1]])
    v = (1.5*pts[0] + .5*pts[1] - .5*pts[2] - 1.5*pts[3]) / 5
    ptr, j = Delaunay(x).vertex_neighbor_vertices
    i = np.repeat(np.arange(len(x)), np.diff(ptr))
    valid = (np.linalg.norm(x[i]-x[j], axis=1) < 28) & (np.linalg.norm(v[j], axis=1) < 5)
    i, j = i[valid], j[valid]
    local = np.zeros_like(v)
    np.add.at(local, i, v[j])
    count = np.bincount(i, minlength=len(v))[:, None]
    v = np.where(np.linalg.norm(v, axis=1, keepdims=True) < 5, v, 0)
    return x, (6*v + local) / (6+count)


def spectrum(p):
    # Deposit at subpixel coordinates and blur before normalized correlation.
    field = np.zeros((FFT_SIZE, FFT_SIZE), np.float32)
    p = p + (FFT_SIZE-SIDE)//2
    x, y = p.astype(int).T
    fx, fy = (p - np.c_[x, y]).T
    for ix, wx in ((x, 1-fx), (x+1, fx)):
        for iy, wy in ((y, 1-fy), (y+1, fy)):
            np.add.at(field, (iy, ix), wx*wy)
    field = cv2.GaussianBlur(field, (15, 15), 1.6)
    return cv2.dft(field / cv2.norm(field))


@dataclass
class Join:
    score: float
    gap: int
    orientation: int
    shift: tuple
    gap_margin: float
    tolerance_margin: float
    pose_margin: float


def register(observations):
    """Exhaust all directed pairs, missing counts, D4 poses and integer shifts."""
    heads = {k: endpoint(v) for k, v in observations.items()}
    tails = {k: endpoint(v[::-1]) for k, v in observations.items()}
    surfaces = {(a, b): np.zeros((len(GAPS), 8, 2)) for a in heads for b in heads if a != b}
    offsets = np.arange(-BOUND, BOUND+1) % FFT_SIZE
    roi = np.ix_(offsets, offsets)
    shifts = {}
    for g, gap in enumerate(GAPS):
        h = (gap + 1) / 2
        ends = {a: spectrum(x+h*v) for a, (x, v) in tails.items()}
        for b, (x, v) in heads.items():
            for k, m in enumerate(D4):
                start = spectrum((x+h*v-CENTER) @ m + CENTER)
                for a, end in ends.items():
                    if a == b:
                        continue
                    prod = cv2.mulSpectrums(end, start, 0, conjB=True)
                    corr = cv2.idft(prod, flags=cv2.DFT_SCALE)[roi]
                    _, best, _, (dx, dy) = cv2.minMaxLoc(corr)
                    shifts[a, b, g, k] = (dx-BOUND, dy-BOUND)
                    corr[dy, dx] = -1
                    surfaces[a, b][g, k] = [best, corr.max()]
    edges = {}
    for (a, b), scores in surfaces.items():
        s = scores[:, :, 0]
        g, k = np.unravel_index(s.argmax(), s.shape)
        dist = abs(np.arange(len(GAPS))-g)
        top = float(s[g, k])
        edges[a, b] = Join(top, GAPS[g], int(k), shifts[a, b, g, k],
                           top-float(s[dist > 0].max()), top-float(s[dist > 1].max()),
                           top-max(float(scores[g, k, 1]), float(np.delete(s[g], k).max())))
    return edges


def orderings(anchor, edges):
    """Top two simple anchored length-12 paths by subset dynamic programming."""
    from functools import lru_cache
    names = sorted({b for _, b in edges} - {anchor})

    @lru_cache(None)
    def suffix(a, available, length):
        if not length:
            return [(0., ())]
        options = []
        for i, b in enumerate(names):
            bit = 1 << i
            if bit & available:
                for score, path in suffix(b, available ^ bit, length-1):
                    options.append((score + edges[a, b].score, (b,) + path))
        return sorted(options, reverse=True)[:2]

    return [(score, [anchor, *path]) for score, path in
            suffix(anchor, (1 << len(names))-1, 11)]


def bridge(left, right, join):
    a, u = endpoint(left[::-1])
    b, v = endpoint(right)
    h = (join.gap + 1) / 2
    return a+h*u, (b+h*v-CENTER) @ D4[join.orientation] + CENTER + join.shift


def track(query, data, order, edges, greedy=False, static=False):
    paths, margins, steps = [], [], []
    for k, name in enumerate(order):
        seq = data[name]
        for j, points in enumerate(seq):
            if not paths:
                d = cdist(list(query["seeds"].values()), points)
            elif j:
                d = cdist(paths[-1], points)
            else:
                prev = order[k-1]
                join = edges[prev, name]
                if static:
                    mapped = (points-CENTER) @ D4[join.orientation] + CENTER + join.shift
                    d = cdist(paths[-1], mapped)
                else:
                    a, b = bridge(data[prev], seq, join)
                    d = cdist(a[indices], b)
            indices = d.argmin(axis=1) if greedy else linear_sum_assignment(d)[1]
            rows = np.arange(len(indices))
            cost = d[rows, indices]
            d[rows, indices] = np.inf
            margins.append(d.min(1)-cost)
            steps.append(cost)
            paths.append(points[indices])
    return np.array(paths), np.array(margins), np.array(steps)


def opposite_angles(paths, i, j):
    """Sum of the two largest angles, one on each side of the candidate edge."""
    u, v = paths[:, i, None]-paths, paths[:, j, None]-paths
    cross = u[:, :, 0]*v[:, :, 1] - u[:, :, 1]*v[:, :, 0]
    dot = (u*v).sum(axis=2)
    angles = np.degrees(np.arctan2(np.abs(cross), dot))
    angles[:, [i, j]] = 0
    return (np.where(cross >= 0, angles, 0).max(1) +
            np.where(cross <= 0, angles, 0).max(1))


def histories(query, paths, margin=13):
    tags = list(query["seeds"])
    words = {}
    for key, pair in query["pairs"].items():
        i, j = map(tags.index, pair)
        angle = opposite_angles(paths, i, j)
        states = angle[np.abs(angle-180) >= margin] < 180
        words[key] = "".join("+" if bit else "-" for bit in
                             states[:1].tolist() + states[1:][np.diff(states)].tolist())
    return words


def answer(query, paths, order, gaps):
    words = histories(query, paths)
    snapped = (8*np.floor(paths[-1]/8 + .5)).astype(int)
    return {"ordered_clips": order, "gap_frames": gaps,
            "terminal_positions": dict(zip(query["seeds"], snapped.tolist())),
            "neighbor_changes": {key: [word.count("-+"), word.count("+-")]
                                 for key, word in words.items()}}


def reconstruct(assets, detector="template"):
    query = json.loads((assets / "queries.json").read_text(encoding="utf-8"))
    data = observe(assets, query, detector)
    edges = register(data)
    ranking = orderings(query["anchor"], edges)
    order = ranking[0][1]
    gaps = [edges[a, b].gap for a, b in zip(order, order[1:])]
    paths, margins, steps = track(query, data, order, edges, greedy=detector == "gaussian")
    if margins.min() <= 0 or ranking[0][0] <= ranking[1][0]:
        raise ValueError("ambiguous path")
    return answer(query, paths, order, gaps), (query, data, edges, ranking, paths, margins, steps)


def solve(assets, output, detector="template"):
    prediction, _ = reconstruct(assets, detector)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(prediction, indent=2) + "\n", encoding="utf-8")


# Standalone entry point
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--detector", choices=("template", "gaussian"), default="template")
    parser.add_argument("--assets", type=Path,
                        default=Path(__file__).resolve().parents[1] / "environment" / "assets")
    parser.add_argument("--output", type=Path,
                        default=Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace")) / "answer.json")
    args = parser.parse_args()
    solve(args.assets, args.output, args.detector)
