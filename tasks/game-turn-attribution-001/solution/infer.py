"""Fit a shared mapping between unsigned movement energy and layer-change context."""

import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment

from video import (
    FRAMES,
    indicators,
    predictors,
    progress,
    read_video,
    standardize,
    table,
)


def assignment(a):
    # Axis 0 is a log interval. Axis 1 alternates positive and negative
    # playback of each clip. Neither direction can reuse the same movie.
    best = a.reshape(len(a), -1, 2)
    i, j = linear_sum_assignment(-best.max(2))
    return 2 * j + best[i, j].argmax(1)


def signed(y):
    return (1 + y // 2) * (1 - 2 * (y % 2))


def inputs(signal, logs, width=0.30, blur=1.5):
    x = standardize(gaussian_filter1d(signal**0.75, blur, axis=1), 0.001)
    r = standardize(np.concatenate([predictors(t, width) for t in logs]), 0.10)
    return x, r


def initial(x, logs):
    # Try every kind of turn or transition as a potential cue, at several
    # offsets, with both signs of the association. No paired examples.
    area = x[:, :, [0, 5]].mean(-1)
    clips = np.stack([area, area[:, ::-1]], axis=1).reshape(-1, FRAMES)
    out = set()
    for lag in [-1.0, -0.65, -0.25, 0.0, 0.4]:
        curves = []
        for log in logs:
            d = progress(len(log))[:, :, None] - np.arange(1, len(log) + 1) - lag
            curves.append(np.exp(-0.5 * (d / 0.42) ** 2) @ indicators(log))
        patterns = standardize(np.concatenate(curves), 0.06)
        for a in patterns.transpose(2, 0, 1) @ clips.T:
            out.add(tuple(assignment(a)))
            out.add(tuple(assignment(-a)))
    return np.array(sorted(out))


def covariance(x, r, reg):
    # Given a pairing, its cross-covariance describes the player's response
    # to each layer context. Whiten highly correlated log features.
    n, t, d = r.shape
    rows = r.reshape(n * t, d)
    vals, basis = np.linalg.eigh(rows.T @ rows / len(rows) + reg * np.eye(d))
    z = r @ ((basis / np.sqrt(vals)) @ basis.T)
    clips = np.stack([x, x[:, ::-1]], axis=1).reshape(2 * n, t, -1)
    out = z.transpose(0, 2, 1).reshape(n * d, t) @ clips.transpose(1, 0, 2).reshape(
        t, -1
    )
    return out.reshape(n, d, 2 * n, -1).transpose(0, 2, 1, 3).reshape(2 * n * n, -1) / t


def fit(x, r, starts, reg=0.30):
    # Score a permutation by the sum of covariance inner products between
    # distinct intervals. The diagonal is excluded to avoid rewarding an
    # interval for predicting itself.
    n = len(x)
    offset = np.arange(n) * 2 * n
    f = covariance(x, r, reg)
    gram = f @ f.T
    self_score = gram.diagonal()

    def objective(p):
        q = offset + p
        return float(gram[np.ix_(q, q)].sum() - self_score[q].sum())

    def improve(a):
        # Maximize a linear lower bound on the objective at each iterate.
        for _ in range(20):
            grad = gram[:, offset + a].sum(1) - 0.5 * self_score
            b = assignment(grad.reshape(n, -1))
            if np.array_equal(a, b):
                break
            a = b
        return a

    i, j = np.tile(np.stack(np.triu_indices(n, 1)), 8)
    mask = np.repeat(np.arange(8), len(i) // 8)
    exchange = mask >= 4

    def refine(a):
        # Check every pair of assignments with both permutations and all
        # four direction choices. Recompute gains after every accepted move.
        a = a.copy()
        for _ in range(64):
            q = offset + a
            total = gram[:, q].sum(1)
            s0, t0 = q[i], q[j]
            s = offset[i] + 2 * (np.where(exchange, a[j], a[i]) // 2) + (mask // 2) % 2
            t = offset[j] + 2 * (np.where(exchange, a[i], a[j]) // 2) + mask % 2

            def contribution(u, v, total=total, s0=s0, t0=t0):
                return (
                    total[u]
                    + total[v]
                    - gram[u, s0]
                    - gram[u, t0]
                    - gram[v, s0]
                    - gram[v, t0]
                    + gram[u, v]
                )

            gain = contribution(s, t) - contribution(s0, t0)
            h = gain.argmax()
            if gain[h] < 1.0e-8:
                break
            a[i[h]] = s[h] % (2 * n)
            a[j[h]] = t[h] % (2 * n)
        return a

    candidates = {tuple(improve(a)) for a in starts}
    top = sorted(candidates, key=lambda v: objective(np.array(v)), reverse=True)[:24]
    return max((refine(np.array(y)) for y in top), key=objective)


def main():
    logs = json.loads(Path("recorder.json").read_text())["logs"]
    signal = read_video("input.mp4", 2 * len(logs))
    x, r = inputs(signal, logs)
    ans = fit(x, r, initial(x, logs))
    Path("answer.json").write_text(
        json.dumps(table(logs, signed(ans)), separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
