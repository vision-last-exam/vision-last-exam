"""Given the assumed upright pair, compare placements by peak gap under non-penetration."""

import cv2 as cv, numpy as np, json
from pathlib import Path
from functools import lru_cache

assets = Path(__file__).resolve().parents[2] / "environment/assets"


def body(im, t):
    b = (cv.GaussianBlur(im, (5, 5), 0) < t).astype("uint8")
    b = cv.morphologyEx(b, cv.MORPH_CLOSE, np.ones((7, 7), "uint8"))
    _, labels, stats, _ = cv.connectedComponentsWithStats(b)
    return labels == 1 + np.argmax(stats[1:, cv.CC_STAT_AREA])


@lru_cache(None)
def data(t):
    a = body(cv.imread(str(assets / "X.png"), 0), t)
    b = body(np.rot90(cv.imread(str(assets / "F.png"), 0)).copy(), t)
    u = len(a) - 1 - a[::-1].argmax(0)
    v = b.argmax(0)
    return u, v, np.flatnonzero(a.any(0)), np.flatnonzero(b.any(0))


def test(t, scale, limit, lo=40, hi=180):
    u, v, X, F = data(t)
    x = np.arange(lo, hi + 1)
    center = (int(X[0]) + int(X[-1])) / 2
    c = np.arange(F[0], F[-1] + 1)
    thirds = np.minimum(2, 3 * (c - F[0]) // (F[-1] - F[0]))
    best = {}
    for theta in np.arange(-limit, limit + 0.01, 0.25):
        a = np.deg2rad(theta)
        cosine = scale * np.cos(a)
        slope = scale * np.sin(a)
        # Rotate sampled boundary about its center at the median y, translate in x.
        r = x - center
        s = u[x] - np.median(u[x])
        xx = r * cosine - s * slope
        yy = r * slope + s * cosine
        # Each transformed X rim sample must remain over F's horizontal support.
        ok = (xx.min() + c >= F[0]) & (xx.max() + c <= F[-1])
        gx = c[ok, None] + xx
        d = yy - np.interp(gx, np.arange(len(v)), v)
        span = d.max(1) - d.min(1)
        for k, letter in enumerate("LMR"):
            ix = np.flatnonzero(thirds[ok] == k)
            if not len(ix):
                continue
            j = ix[span[ix].argmin()]
            if letter not in best or best[letter]["gap"] > span[j] + 1e-8:
                best[letter] = dict(
                    gap=float(span[j]),
                    x=int(c[ok][j]),
                    tilt=float(theta),
                    where=int(x[d[j].argmin()]),
                    contact=int(x[d[j].argmax()]),
                    mean=float(d[j].max() - d[j].mean()),
                )
    return best


thresholds = (100, 120, 140, 160, 180)


def sweep(lo, hi):
    rows = []
    for t in thresholds:
        for s in (0.95, 1.0, 1.05):
            for limit in (0, 3):
                r = test(t, s, limit, lo, hi)
                assert r.keys() == set("LMR")
                rows.append(dict(t=t, scale=s, tilt_limit=limit, **r))
    wins = {
        k: sum(
            all(r[k]["gap"] < r[z]["gap"] - 1e-8 for z in "LMR" if z != k) for r in rows
        )
        for k in "LMR"
    }
    return dict(
        span=[int(lo), int(hi)],
        winners=wins,
        left_over_right=sum(r["L"]["gap"] < r["R"]["gap"] - 1e-8 for r in rows),
        median={
            k: round(float(np.median([r[k]["gap"] for r in rows])), 3) for k in "LMR"
        },
    ), rows


def strips():
    # Compare a separate grayscale signal rather than a binary contour.
    # No interpretation of the writing is used.
    def level(im, y, dir, start, stop):
        m = im[
            y[None, :] + dir * np.arange(start, stop)[:, None],
            np.arange(len(y))[None, :],
        ].mean(0)
        return np.convolve(m, np.ones(11) / 11, "same")

    X = cv.imread(str(assets / "X.png"), 0)
    F = np.rot90(cv.imread(str(assets / "F.png"), 0)).copy()
    result = []
    for start, stop in [
        (2, 15),
        (6, 24),
        (12, 36),
        (18, 48),
        (25, 60),
        (0, 60),
        (12, 80),
        (2, 95),
    ]:
        a, b, _, _ = data(140)
        x = np.arange(40, 181)
        u = level(X, a, -1, start, stop)[x]
        v = level(F, b, 1, start, stop)
        result.append(
            [
                start,
                stop,
                *[round(float(np.corrcoef(u, v[x + j])[0, 1]), 4) for j in (3, 183)],
            ]
        )
    return result


def audit():
    summaries = {}
    for lo, hi in [
        (40, 180),
        (30, 188),
        (35, 185),
        (38, 182),
        (45, 175),
        (50, 170),
        (55, 165),
        (65, 180),
        (86, 180),
    ]:
        q, rows = sweep(lo, hi)
        summaries[str(lo) + "-" + str(hi)] = q
        if lo == 40:
            detail = rows
    stability = []
    u = np.array([data(t)[0] for t in thresholds])
    for cut in range(2, 13):
        # Longest contiguous stretch of observed X boundary with bounded
        # variation over the five thresholds. All cutoffs are reported.
        ok = (np.ptp(u, 0) <= cut) & (
            u.max(0) < len(cv.imread(str(assets / "X.png"), 0)) - 1
        )
        runs = np.flatnonzero(np.diff(np.r_[False, ok, False])).reshape(-1, 2)
        i, j = max(runs, key=lambda z: z[1] - z[0])
        q, _ = sweep(int(i), int(j) - 1)
        stability.append(dict(cut=cut, **q))
    return dict(bounds=summaries, stability=stability, main=detail, grayscale=strips())


if __name__ == "__main__":
    print(json.dumps(audit(), indent=1))
