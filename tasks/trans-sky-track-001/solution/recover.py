"""Reference solution using only /workspace data. No station metadata."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

import invert
import sky as s


def video(path):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(path),
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(raw, np.uint8).reshape(-1, 688, 1280)


def clock(seq, cat, stats=None):
    n = len(seq)
    j = n // 2
    near = np.argsort(
        np.abs(seq[:, ::4, ::4].astype(float) - seq[j, ::4, ::4]).mean((1, 2))
    )
    mock = [seq[near[1]], seq[j], seq[near[2]]]
    par, rot = s.calibrate(mock, cat, s.seeds(cat[0]))
    pts = s.spots(mock)

    d, _k = cKDTree(cat[0]).query(s.rays(pts[:, 1:], par) @ rot)
    stars = pts[(d < 0.0025) & (pts[:, 0] > 10), 1:]
    speed = 2 * np.pi * 10.24 / 86164.09
    rows = []
    for x, y in np.rint(stars).astype(int):
        if x < 22 or x >= 1258 or y < 22 or y >= 666:
            continue
        # center by locating peak and centroid
        box = seq[:, y - 19 : y + 20, x - 19 : x + 20].astype(float)

        bg = gaussian_filter(box, [0, 3.5, 3.5])
        blur = gaussian_filter(box, [0, 0.7, 0.7]) - bg
        yy, xx = np.unravel_index(
            blur[:, 6:-6, 6:-6].reshape(n, -1).argmax(axis=1), (27, 27)
        )
        u, v = np.mgrid[-4:5, -4:5]
        cut = blur[
            np.arange(n)[:, None, None],
            yy[:, None, None] + 6 + u,
            xx[:, None, None] + 6 + v,
        ]
        w = np.maximum(cut - cut[:, 4, 4][:, None, None] * 0.1, 0)
        dx, dy = [(a * w).sum((1, 2)) / w.sum((1, 2)) for a in (v, u)]
        r = s.rays(np.array([xx + x - 13 + dx, yy + y - 13 + dy]).T, par) @ rot
        q = np.unwrap(np.arctan2(r[:, 1], r[:, 0]))
        rows.append(-(q - q[j]) / speed)
    rows = np.array(rows)
    print("ns", len(rows))
    for i in range(4):
        m = np.median(rows, axis=0)
        diff = rows - m[None, :]
        rows -= np.median(diff, axis=1)[:, None]
        if i == 0:
            rows = rows[np.median(abs(diff), axis=1) < 1.0]
    trend = np.median(rows, axis=0)
    # iterate adjusted mean
    for i in range(6):
        diff = rows - trend[None, :]
        w = 1 / (1 + (diff / 0.55) ** 2)
        rows -= (w * diff).sum(1)[:, None] / w.sum(1)[:, None]
        trend = (rows * w).sum(0) / w.sum(0)
    tick = np.rint(np.diff(np.sort(trend))).astype(int)
    assert min(tick) > 0
    slots = np.r_[0, np.cumsum(tick)][np.argsort(np.argsort(trend))]
    residual = trend - slots
    residual -= residual.mean()
    if stats is not None:
        # For a free common phase, cut the residuals modulo 1 at each circular gap.
        cycle = np.sort(trend % 1)
        gaps = np.sort(np.diff(np.r_[cycle, cycle[0] + 1]))
        assert abs(1 - gaps[-1] - np.ptp(residual)) < 1e-6
        stats.append(
            {
                "n": int(n),
                "stars": len(rows),
                "radius": float(np.ptp(residual) / 2),
                "alternative_radius": float((1 - gaps[-2]) / 2),
                "separation_error": float(
                    max(abs(np.diff(residual[np.argsort(slots)])))
                ),
                "inferred": slots.tolist(),
                "drift": (trend - trend.min()).tolist(),
            }
        )
    print(
        "clock residual",
        np.round(residual, 3),
        "gap error",
        max(abs(np.diff(residual[np.argsort(slots)]))),
    )
    return slots, par, rot


def read(path, cam, cat, threshold=39, stats=None):
    seq = video(path / ["A.mp4", "B.mp4"][cam])
    slots, par, rot = clock(seq, cat, stats)
    order = np.argsort(slots)
    det = []
    for i, ends, power in s.lines(seq[order], threshold):
        t = int(slots[order[i]])
        det.append(
            {
                "frame": t,
                "camera": cam,
                "pixels": ends,
                "sky": s.rays(ends, par) @ rot,
                "power": power,
            }
        )
    return det, slots, int(slots[len(seq) // 2]), par, rot


def align(a, b, ra, rb, stats=None):
    # At the same exposure the overlapping rays occupy the same short arc.
    def fix(q, shift):
        return q["sky"] @ s.rotz((rb + shift - ra) * 2 * np.pi * s.SPACING / 86164.09)

    rows = []
    for x in a:
        for y in b:
            dt = x["frame"] - y["frame"]
            u = x["sky"]
            w = fix(y, dt)
            e = s.deg(u[:, None], w)
            d = min(e.trace(), np.fliplr(e).trace()) / 2
            rows.append([dt, float(d), x["frame"]])
    print("matches", sorted(rows, key=lambda x: x[1])[:12])
    counts = {}
    for t, d, f in rows:
        if d < 0.95:
            counts[t] = counts.get(t, 0) + 1
    dt = max(counts, key=counts.get)
    if stats is not None:
        stats.append(
            {
                "offset": dt,
                "matches": [r for r in rows if r[1] < 0.95],
                "alternative": min(d for t, d, _ in rows if t != dt),
            }
        )
    print("offset", dt, counts)
    return dt, [dict(q, frame=q["frame"] + dt, sky=fix(q, dt)) for q in b]


def optical(path, threshold=39, stats=None):
    cat = s.catalog(path)
    a, sa, ra, _, _ = read(path, 0, cat, threshold, stats)
    b, sb, rb, par, rot = read(path, 1, cat, threshold, stats)
    dt, b = align(a, b, ra, rb, stats)
    print("A", sa, "B", sb + dt)
    print(
        "lines A", [(q["frame"], q["pixels"].mean(0).astype(int).tolist()) for q in a]
    )
    print(
        "lines B", [(q["frame"], q["pixels"].mean(0).astype(int).tolist()) for q in b]
    )
    key = max(t for t in sa if sum(q["frame"] == t for q in a) == 3)
    print("key slot", key)
    for q in a + b:
        q["sky"] = q["sky"] @ s.rotz((ra - key) * 2 * np.pi * s.SPACING / 86164.09)
        # Use a common epoch and express frame offsets relative to it.
        q["frame"] -= int(key)
    reference = rot @ s.rotz((rb + dt - key) * 2 * np.pi * s.SPACING / 86164.09)
    cross = []
    for i, ends, power in s.lines(video(path / "C.mp4"), 25):
        if np.max(ends[:, 0]) < 640:
            cross.append(
                {
                    "frame": i + 47 - int(key),
                    "sky": s.rays(ends, par) @ reference,
                    "pixels": ends,
                }
            )
    assert len({r["frame"] for r in cross}) == len(cross) == 6
    return a + b, sa, sb + dt, int(key), cat, cross


def join(lines):
    from scipy.sparse.csgraph import connected_components

    adj = np.eye(len(lines), dtype=bool)
    for i, a in enumerate(lines):
        for j, b in enumerate(lines[:i]):
            gap = abs(a["frame"] - b["frame"])
            if gap > 5:
                continue
            x, y = a["sky"], b["sky"]
            d = s.deg(x[:, None], y).min()
            error = abs(d - (s.deg(*x) + s.deg(*y)) * 0.5 * (gap - 1))

            def cross(u, v):
                return np.degrees(np.arcsin(abs(u @ s.unit(np.cross(*v))))).mean()

            if gap <= 1:
                adj[i, j] = d < 1.6
            elif error < max(2, 0.35 * d):
                adj[i, j] = max(cross(x, y), cross(y, x)) < 0.65
    _, cc = connected_components(adj, directed=False)
    anchor = sorted(
        [i for i, a in enumerate(lines) if not a["camera"] and a["frame"] == 0],
        key=lambda i: lines[i]["pixels"][:, 1].mean(),
    )
    assert len(set(cc[anchor])) == len(anchor) == 3
    return [[lines[j] for j in np.where(cc == c)[0]] for c in cc[anchor]]


def events(g, cat, key):
    stars = s.closest(g, cat)
    hip = stars[0][0]
    target = cat[0][cat[2] == hip][0]

    def distance(q):
        rays = s.unit(np.linspace(*q["sky"], 101)) @ s.rotz(
            -2 * np.pi * s.SPACING * q["frame"] / 86164.09
        )
        return s.deg(rays, target).min()

    hit = sorted({q["frame"] + key for q in g if distance(q) <= 1.5})
    print("stars", stars[:2], hit)
    return stars[0][0], list(map(int, hit))


def run(path):
    stats = []
    lines, sa, sb, key, cat, cross = optical(path, stats=stats)
    print("Clock fit and offset checks", stats)
    groups = join(lines)
    t, rows = invert.solve(
        invert.records(path), [s.summary(g) for g in groups + [cross]]
    )
    planes = [[addr, ft, *events(g, cat, key)] for g, (addr, ft) in zip(groups, rows)]
    return {
        "a": sa.tolist(),
        "b": sb.tolist(),
        "utc": s.hhmm(t),
        "planes": planes,
        "crossing": rows[-1][0],
    }


if __name__ == "__main__":
    ans = run(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(ans, indent=2) + "\n", encoding="utf8")
