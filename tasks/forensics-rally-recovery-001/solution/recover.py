"""Offline reconstruction from two movie files only. No key or source access."""

import json
import sys
from pathlib import Path

import av
import cv2
import numpy as np
from scipy.fft import fft, ifft, rfft
from scipy.optimize import linear_sum_assignment as hungarian


def media(path, rail, kind):
    n = 21 if rail == "A" else 14
    with av.open(str(path / (rail + ".mov"))) as f:
        if kind == "audio":
            return (
                np.concatenate([a.to_ndarray().ravel() for a in f.decode(audio=0)])
                .astype(float)
                .reshape(-1, n, 1920)
            )
        f.streams.video[0].thread_count = 1
        return np.stack(
            [a.to_ndarray(format="gray") for a in f.decode(video=0)]
        ).reshape(-1, n, 256, 1080)


cv2.setNumThreads(1)


def motion(img, x, other, span=0, win=21):
    q, z, e = cv2.calcOpticalFlowPyrLK(
        img, other, x, None, winSize=(win, win), maxLevel=3
    )
    good = (z[:, 0] == 1) & (e[:, 0] < 32)
    p = x[good, 0]
    q = q[good, 0]
    m, sel = cv2.estimateAffinePartial2D(
        p, q, ransacReprojThreshold=0.55 + 0.14 * span, maxIters=300
    )
    if m is None:
        return np.zeros(5)
    center = np.array([540.0, 56.0])
    d = m[:, :2] @ center + m[:, 2] - center
    return np.array([*d, m[1, 0], m[0, 0] - 1, sel.sum() / len(x)])


def extract(y, b):
    n = len(y)
    g = np.zeros((n, n, 5))
    for i, img in enumerate(y):
        x = cv2.goodFeaturesToTrack(img, 320, 0.003, 8)
        for j in range(i + 1, n) if b else [i + 1] if i < n - 1 else []:
            if b and i % 2 == 1:
                continue
            if b and j % 2 == 1 and j != i + 1:
                continue
            s = int(j != i + 1 or (b and j % 2 == 0))
            r = motion(img, x, y[j], s * 5, 21 + 6 * s)
            g[i, j] = r
            g[j, i] = -r
            g[j, i, -1] = r[-1]
    return g


def common(k, dy):
    """Transport a small camera similarity to a common row, retaining roll."""
    i, j, r, z, w = np.moveaxis(k, -1, 0)
    return np.stack([i - dy * r, j + dy * z, 300 * r], axis=-1)


def cost(d, r, base=0.28, fac=0.12):
    delta = np.linalg.norm(d - r, axis=-1)
    return np.log1p((delta / (base + fac * np.linalg.norm(d, axis=-1))) ** 2)


def weights(A, B, arm):
    t = np.arange(20)
    u = np.arange(0, 14, 2)
    a = common(A[:, t, t + 1], arm)
    b = common(B[:, u, u + 1], -arm)
    local = cost(a[None, :, None], b[:, None, :, None])
    pos = np.pad(a.cumsum(1), ((0, 0), (1, 0), (0, 0)))[:, :20]
    delta = pos[:, None, :, :] - pos[:, :, None, :]
    d = B[:, u[:, None], u]
    g = common(d, -arm)
    r = np.clip((d[..., -1] - 0.07) / 0.27, 0, 1)
    return local, delta, g, r


def edge(delta, g, r, wt=1):
    return (
        cost(delta[None, None], g[:, :, None, None], 0.42, 0.13)
        * wt
        * r[:, :, None, None]
    )


def fit(L, E, n=2, cap=np.inf):
    # Sum of within-block evidence and between-block consistency.
    # Prioritize blocks with steep cost increases among the nearest alternatives.
    ranking = np.argsort(L, axis=1)
    order = np.argsort(-np.ptp(np.sort(L, axis=1)[:, :5], axis=1))
    options = L[np.arange(7), ranking[:, 0]]
    answers = []
    slots = [-1] * 7

    def search(k, used, total):
        nonlocal cap
        if k == 7:
            answers.append((float(total), slots.copy()))
            answers.sort()
            if len(answers) >= n:
                del answers[n:]
                cap = answers[-1][0]
            return
        j = order[k]
        reserve = total + options[order[k + 1 :]].sum()
        for x in ranking[j]:
            if reserve + L[j, x] >= cap:
                break
            x = int(x)
            mask = 3 << x
            if used & mask:
                continue
            val = total + L[j, x]
            for p in order[:k]:
                val += E[j, p, x, slots[p]] / 3
            if val >= cap:
                continue
            slots[j] = x
            search(k + 1, used | mask, val)

    search(0, 0, 0.0)
    return answers


def attempt(A, B, arm, penalty=0, wt=1):
    """A relaxed assignment drops collisions of adjacent starts and all edge costs.
    Its lower bound can prune parents without losing either of the two best fits.
    """
    L, d, g, r = weights(A, B, arm)
    L = L + penalty
    lower = np.array([[x[hungarian(x)].sum() for x in row] for row in L])
    results = []
    for j, row in enumerate(lower):
        best = []
        for i in np.argsort(row):
            if len(best) > 1 and row[i] >= best[1][0]:
                break
            E = edge(d[i], g[j], r[j], wt)
            best.extend(
                (c, int(i) + 1, s)
                for c, s in fit(
                    L[j, i], E, cap=best[1][0] if len(best) == 2 else np.inf
                )
            )
            best = sorted(best)[:2]
        results.append(best)
    return results


def level_cv(x, n):
    """Relative cell energy scatter identifies local leveling on its native grid."""
    z = x.reshape(*x.shape[:-1], -1, n)
    e = np.mean(z * z, axis=-1)
    return np.std(e, axis=-1) / np.mean(e, axis=-1)


def unwrap(a, b):
    n = next(
        n for n in range(2, 1921) if 1920 % n == 0 and np.max(level_cv(a, n)) < 0.001
    )
    scan = np.stack([level_cv(np.roll(b, k, axis=-1), n) for k in range(n)])
    sel = scan.argmin(axis=0)
    print(
        "cell, worst relative energy scatter, smallest alternative:",
        n,
        scan.min(0).max(),
        np.sort(scan, axis=0)[1].min(),
    )
    y = np.stack([np.roll(row, int(k)) for row, k in zip(b, sel)])
    return n, y


def phase(x, n, lo):
    # The upper third has substantial shared phase on this recording. Suppress
    # differences in mic gain and response before pooling across cells.
    z = x.reshape(len(x), -1, n)
    fft_bins = rfft(z * np.hanning(n), axis=-1)[..., round(lo * n) :]
    u = fft_bins / (abs(fft_bins) + 1e-9)
    return fft(u, axis=1)


def match(a, b, n, lo=1 / 3):
    # Search all remaining buffer heads by circular correlation of short-time phases.
    A = phase(a, n, lo)
    B = phase(b, n, lo)
    scores = []
    for query in B:
        r = ifft(np.sum(A * query.conj(), axis=2), axis=1)
        scores.append(r.real.max(1) / (A.shape[1] * A.shape[2]))
    return np.stack(scores).reshape(21, 7, 22, 20).transpose(0, 2, 1, 3)


def sounds(p):
    a = media(p, "A", "audio")
    b = media(p, "B", "audio")
    A = np.concatenate([a[:, :-1], a[:, 1:]], axis=-1).reshape(-1, 3840)
    n, y = unwrap(A, b.reshape(-1, 3840))
    return match(A, y, n)


def envelope(a, b, lower):
    x = cv2.absdiff(a, b).astype(float)
    zone = x[:96] if lower else x[-96:]
    mask = cv2.blur(zone, (23, 13)) > max(13, 3 * np.median(zone))
    # columns of either moving edge in the margin
    profile = []
    for row in [mask[:, ::-1], mask]:
        p = np.where(row, np.arange(row.shape[1]), -1).max(axis=1)
        profile.append(np.median(p.reshape(-1, 12), axis=1))
    return profile


def foreground(a, b, arm):
    """Moving silhouette continuation supplies information when the camera pauses."""
    # Project each near-linear boundary track to the center of the gap
    y = (np.arange(8) + 0.5) * 12

    def predict(x, sign):
        slope = (x @ (y - y.mean())) / np.sum((y - y.mean()) ** 2)
        resid = (x - x.mean(-1, keepdims=True)) - slope[..., None] * (y - y.mean())
        ok = (
            (x.min(-1) > 20)
            & (x.max(-1) < 1060)
            & (np.std(resid, axis=-1) < 10)
            & (abs(slope) < 2)
        )
        return x.mean(-1) + sign * (arm + 48) * slope, ok, slope

    p, h, m = predict(a, 1)
    q, k, n = predict(b, -1)
    err = abs(p[None, :, None] - q[:, None, :, None])
    ok = (
        h[None, :, None]
        & k[:, None, :, None]
        & (np.abs(n[:, None, :, None] - m[None, :, None]) < 1)
    )
    v = np.where(ok, np.exp(-0.5 * (err / 32) ** 2), 0.0)
    return np.max(v, axis=-1)


lsd = cv2.createLineSegmentDetector()


def edges(y, lower):
    segs = lsd.detect(y)[0]
    if segs is None:
        return np.zeros((0, 2))
    x, y, u, v = segs.reshape(-1, 4).T
    slope = (x - u) / (y - v + 1e-6)
    sel = (
        (abs(y - v) > 40)
        & (abs(slope) > 0.12)
        & (abs(slope) < 2)
        & ((np.minimum(y, v) < 20) if lower else (np.maximum(y, v) > 236))
    )
    return np.stack(
        [(x + slope * ((0 if lower else 256) - y))[sel], slope[sel]], axis=1
    )


def estimates(a, b):
    x, m = a.T
    y, n = b.T
    diff = m[:, None] - n
    h = (n + m[:, None]) / 2
    ok = abs(diff) < 0.045
    return ((y - x[:, None])[ok] / h[ok]).tolist()


def estimate(a, b, index):
    obs = []
    for j, (i, m) in enumerate(index):
        for p, t in enumerate(m):
            for k in range(2):
                obs.extend(
                    estimates(edges(a[i, t + k], False), edges(b[j, 2 * p + k], True))
                )
    return np.array(obs)


def features(root):
    frames = []
    flows = []
    profiles = []
    for rail in "AB":
        y = media(root, rail, "video")
        lower = rail == "B"
        region = y[:, :, :112] if lower else y[:, :, -112:]
        flows.append(np.stack([extract(c, lower) for c in region]))
        profiles.append(
            np.array(
                [
                    [
                        envelope(c[i], c[i + 1], lower)
                        for i in range(0, len(c) - 1, 2 if lower else 1)
                    ]
                    for c in y
                ]
            )
        )
        frames.append(y)
    # Estimate the effective lever arm from the median change of horizontal flow per unit roll.
    A, B = flows
    # Seed midway between touching bands and one band of separation.
    coarse = attempt(A, B, 112 * 0.75)
    index = [(i - 1, x) for ((_, i, x), _) in coarse]
    votes = estimate(*frames, index)
    ratios = []
    for j, (i, s) in enumerate(index):
        for k, x in enumerate(s):
            u = A[i, x, x + 1]
            v = B[j, 2 * k, 2 * k + 1]
            if abs(u[2] + v[2]) > 0.001:
                ratios.append((u[0] - v[0]) / (u[2] + v[2]))
    return A, B, *profiles, votes, np.median(ratios)


def decode(m, acoustic, gain=1.5, width=6):
    A, B, a, b, votes, arm = m
    grid = np.arange(257)
    votescore = np.exp(-0.5 * ((grid[:, None] - votes) / width) ** 2).sum(1)
    gap = grid[votescore.argmax()]
    bonus = foreground(a, b, gap / 2)
    video = attempt(A, B, arm, gain * (1 - bonus**2))
    print("line votes, estimated gap, effective arm:", len(votes), gap, arm)
    print("smallest picture cost gap:", min(d - c for ((c, *_), (d, *_)) in video))
    # Independently check all 440 possible parents and start slots per sound.
    sound = acoustic.transpose(0, 2, 1, 3).reshape(21, 7, -1)
    z = np.sort(sound, axis=-1)
    print("smallest two-mic score gap:", np.min(z[:, :, -1] - z[:, :, -2]))
    adj = {}
    for j, ((_, i, x), _) in enumerate(video):
        parent, offset = np.divmod(np.argmax(sound[j], axis=-1), 20)
        assert len(set(parent)) == 1 and i not in adj
        adj[i] = (int(parent[0]) + 1, j + 1, x, offset.tolist())
    ends = {v[0] for v in adj.values()}
    (head,) = set(adj) - ends
    order = []
    while head in adj:
        nxt, j, x, y = adj.pop(head)
        order.append([head, j, x, y])
        head = nxt
    assert not adj and len(order) == 21
    return order + [[head]]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    answer = decode(features(root), sounds(root))
    (root / "answer.json").write_text(json.dumps(answer) + "\n")
