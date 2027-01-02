import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2 as c
import numpy as np

c.setNumThreads(1)


def blur(x, r):
    return c.GaussianBlur(x, (0, 0), r)


def relative(x):
    return x / np.sqrt(blur(x * x, 13) + 0.45 * (x * x).mean())


def norm(m):
    return m / (np.sqrt((m * m).sum()) + 1e-7)


def relief(im):
    """Estimate local relief with a directional phase shift of atlas texture."""
    v = relative(im - np.median(im))
    v = blur(v, 1.7) - blur(v, 10)
    fy = np.fft.fftfreq(len(im))[:, None]
    fx = np.fft.rfftfreq(len(im))
    p = (fx - 0.25 * fy) / np.maximum(1e-5, np.hypot(fx, fy))
    return relative(np.float32(np.fft.irfft2(np.fft.rfft2(v) * (0.38 + 1j * p))))


def solve(path):
    data = c.imread(str(path), -1).astype("f")

    def smooth(r):
        return c.GaussianBlur(data, (int(r) * 8 + 1, 1), r)

    # Isolate boulder-scale features and preserve unmeasured gaps.
    lines = np.tanh((smooth(1.5) - smooth(8)) / 220)
    strip = np.zeros((65, 273), "f")
    strip[8 : 57 : 48 // (len(lines) - 1), 8:-8] = lines
    a = blur(strip, 1.95)
    b = blur(strip, 1.1)

    def rot(im, d, size, f):
        M = c.getRotationMatrix2D((136, 32), -d, f)
        M[:, 2] += np.array([size - 136, size - 32])
        m = c.warpAffine(im, M, (2 * size + 1,) * 2)
        return m / np.sqrt(np.sum(m * m))

    # Quarter-size search with nonmaximum suppression for each heading.
    guesses = []
    for d in range(0, 360, 2):
        v = c.matchTemplate(small, rot(a, d, 34, 0.25), c.TM_CCORR) / divisor - penalty
        for _ in range(3):
            _, score, _, (x, y) = c.minMaxLoc(v)
            v[max(y - 5, 0) : y + 6, max(x - 5, 0) : x + 6] = -999
            guesses.append((score, 4 * x + 138, 4 * y + 138, d))
    # Refine candidate matches and sample both optical signals along each row.
    best = (-1e10,)
    for _, x, y, d in sorted(guesses, reverse=True)[:48]:
        area = h[y - 144 : y + 145, x - 144 : x + 145]
        if area.shape != (289, 289):
            continue
        for j in np.arange(d - 2, d + 2.1, 0.5):
            _, _, _, (u, v) = c.minMaxLoc(
                c.matchTemplate(area, rot(b, j, 133, 1), c.TM_CCORR)
            )
            xx, yy = x + u - 11, y + v - 11
            angle = np.deg2rad(j)
            X, Y = np.meshgrid(
                np.arange(-128, 129, dtype="f"),
                np.linspace(-24, 24, len(lines), dtype="f"),
            )
            X, Y = (
                np.float32(xx + X * np.cos(angle) - Y * np.sin(angle)),
                np.float32(yy + X * np.sin(angle) + Y * np.cos(angle)),
            )
            hh = c.remap(h, X, Y, c.INTER_LINEAR)
            hh -= c.GaussianBlur(hh, (41, 1), 7)
            hh = norm(hh)
            opt = c.remap(L, X, Y, c.INTER_LINEAR)
            p = norm(np.gradient(smooth(2), axis=1))
            sim = (hh * norm(lines)).sum() - 0.22 * (p * norm(opt)).sum() * (
                np.cos(angle) - 0.25 * np.sin(angle)
            )
            best = max(
                best, (sim - 0.02 * penalty[(y - 138) // 4, (x - 138) // 4], xx, yy, j)
            )
    _, x, y, d = best
    t = np.deg2rad(d)
    return path.stem, (
        np.array([x, y]) + np.array([[-128], [128]]) * [np.cos(t), np.sin(t)]
    ).tolist()


root = Path(sys.argv[1])
a = c.imread(str(root / "atlas.png"), 0).astype("f")
L = relative(blur(a, 2) - blur(a, 10))
h = relief(a)
small = c.resize(h, (400, 400), interpolation=c.INTER_AREA)
divisor = np.sqrt(c.boxFilter(small**2, -1, (42, 42))[34:-34, 34:-34] + 0.3)
yy, xx = np.mgrid[-166:166, -166:166]
# A soft centrality prior discourages isolated matches at the map edge.
penalty = np.maximum(0, np.hypot(yy, xx) - 80) * 0.07
with ThreadPoolExecutor(4) as pool:
    Path(sys.argv[2]).write_text(
        json.dumps(dict(pool.map(solve, sorted(root.glob("P*png")))))
    )
