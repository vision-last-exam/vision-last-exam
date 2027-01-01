"""Relate wet magnetization and absorption, then track the same block across treatment."""

from pathlib import Path
from PIL import Image
import numpy as np
import json, sys
from scipy.fft import rfft2, irfft2
from scipy.optimize import linear_sum_assignment
from scipy.ndimage import gaussian_filter


def inputs(folder, p):
    return np.stack(
        [
            np.asarray(
                Image.open(f).convert("L").resize((320, 240), Image.Resampling.BOX),
                dtype="float32",
            )
            for f in sorted(folder.glob(p + "*.webp"))
        ]
    )


def bands(ims, low=0.7, high=3):
    def smooth(a, sigma):
        return gaussian_filter(a, (0, sigma, sigma), mode="mirror")

    a = smooth(ims, low) - smooth(ims, high)
    b = a / np.sqrt(smooth(a**2, high * 2) + 9)
    return b / np.sqrt(np.sum(b**2, axis=(1, 2), keepdims=True))


def correlate(a, b, maxshift, sign=1):
    f, t = rfft2(a), rfft2(b)
    r = maxshift
    ix = np.arange(-r, r + 1)
    result = []
    for u in f:
        x = irfft2(u.conj() * t)
        result.append(sign * x[:, ix[:, None], ix])
    return np.stack(result)


# Air-dried sections named in the problem, sorted in file order.
AIR = np.array([5, 18, 24, 26, 27]) - 1


def fit(score):
    # The only absent scan is in AIR. Add a dummy row to enforce this.
    pad = np.full((1, score.shape[1]), -1e5)
    pad[:, AIR] = 0
    i, j = linear_sum_assignment(-np.vstack([score, pad]))
    assert j[-1] in AIR
    return j[:-1]


# Visible wet checks (bright) and open dry checks (dark) entering from
# the basal edge. Coordinates are example observations near the lower tip.
# See the discussion of how these were read in derivation.md.
WET = {4: (199, 430), 23: (215, 456), 25: (226, 454)}
DRY = {18: (231, 437), 24: (231, 443), 27: (205, 420)}


def refine(score, first):
    m = np.where(np.isin(first, AIR))[0]
    print("provisional group", m + 1)
    # Conserve presence or absence of a basal check in the shortlist.
    wet = np.array([int(i + 1) in WET for i in m])
    dry = np.array([int(j + 1) in DRY for j in AIR])
    cost = -score[np.ix_(m, AIR)].copy()
    cost[wet[:, None] != dry[None, :]] = 1e4
    left, right = linear_sum_assignment(cost)
    assert cost[left, right].max() < 1e3
    out = first.copy()
    out[m[left]] = AIR[right]
    print("unconstrained and constrained air scores")
    print(np.round(score[np.ix_(m, AIR)], 5))
    print(np.round(cost, 5))
    return out


def result(j):
    matched = {int(y): int(x + 1) for x, y in enumerate(j)}
    return {"wet": {f"Y{n + 1:02}": matched.get(int(n)) for n in AIR}}


def solve(folder):
    m, y = (bands(inputs(folder, k)) for k in "MY")
    s = correlate(m, y, 16).max((-1, -2))
    first = fit(s)
    print("registration only", result(first))
    return result(refine(s, first))


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    answer = solve(folder)
    print(answer)
    if "--write" in sys.argv:
        (folder / "answer.json").write_text(json.dumps(answer) + "\n")
