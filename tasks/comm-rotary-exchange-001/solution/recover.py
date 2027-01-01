"""Recover the dial log from the two streams alone. No training or external data."""

from pathlib import Path
import json
import sys

import av
import numpy as np
from scipy.ndimage import gaussian_filter1d as gf
from scipy.optimize import minimize


# Local horizontal registration of adjacent rows. Differencing twice
# more suppresses gradual changes in the scene between scan lines.
def observe(path):
    with av.open(str(path)) as f:
        a = np.concatenate([x.to_ndarray().ravel() for x in f.decode(audio=0)]).astype(float) / 1000
    X = np.lib.stride_tricks.sliding_window_view(np.pad(a, (52, 0)), 53)[:, ::-1].reshape(
        -1, 400, 53
    )
    Y = []
    W = []
    with av.open(str(path)) as f:
        for i, fr in enumerate(f.decode(video=0)):
            A = np.frombuffer(fr.planes[0], np.uint8).reshape(400, -1)[:, :420].astype(float)
            F = np.fft.rfft(A, axis=1)
            w = 2 * np.pi * np.fft.rfftfreq(A.shape[1])
            dx = np.fft.irfft(F * (1j * w * np.exp(-0.5 * w**2)), axis=1)[:, 8:-8]
            dx = (dx[:-1] + dx[1:]) / 2
            dy = np.diff(gf(A, 1, axis=1), axis=0)[:, 8:-8]
            g = (dx * dx).sum(1)
            d = -(dx * dy).sum(1) / np.maximum(g, 1)
            Y.append(np.diff(d, n=2) / np.sqrt(20))
            W.append(np.clip(g[1:-1] / 2400, 0.005, 1))
    return X.copy(), np.array(Y), np.array(W)


def hp(a):
    return np.diff(a, 3, axis=-1) / np.sqrt(20)


def back(a):
    return -np.diff(np.pad(a, ((0, 0), (3, 3))), 3, axis=1) / np.sqrt(20)


def blocks(X):
    power = np.mean(X[:, :, 0] ** 2, 1)
    valid = np.flatnonzero(power < np.median(power) * 1.8)
    return [i[2:-2] for i in np.split(valid, np.flatnonzero(np.diff(valid) > 1) + 1) if len(i) > 12]


# Drop differences crossing a buffer reload. Keep every possible
# 25-sample window in its 40-sample neighborhood.
def design(X, Y, W):
    xa = X.reshape(-1, 53)
    idx = np.arange(0, len(xa), 25)[:, None] + np.arange(40)
    X = np.pad(xa, ((15, 0), (0, 0)))[idx]
    idx = (np.arange(16)[:, None] * 25 + np.arange(22)).ravel()
    return X, Y[:, idx].reshape(-1, 22), W[:, idx].reshape(-1, 22)


def process(Y, ixs, lam):
    d = np.diff(np.eye(400), 3, axis=0) / np.sqrt(20)
    inv = np.linalg.solve(d.T @ d + lam * np.eye(400), d.T)
    L = []
    for ix in ixs:
        z = Y[ix] @ inv.T
        U = (z - z.mean(0)).reshape(-1, 25)
        L.append(np.corrcoef(U.T))
    return np.array(L)


def path(K):
    # Multi-start 2-opt on an open path, with endpoint moves.
    n = len(K)
    rng = np.random.default_rng(0)
    P = np.array([rng.permutation(n) for _ in range(64)])
    i, j = np.triu_indices(n, 1)
    idx = np.arange(n)
    Q = np.where((idx >= i[:, None]) & (idx <= j[:, None]), (i + j)[:, None] - idx, idx)
    for _ in range(50):
        a, b = P[:, i], P[:, j]
        c, d = P[:, i - 1], P[:, (j + 1) % n]
        z = (K[c, b] - K[c, a]) * (i != 0) + (K[a, d] - K[b, d]) * (j < n - 1)
        if z.max() < 1e-7:
            break
        P = np.take_along_axis(P, Q[z.argmax(1)], 1)
    return P[K[P[:, :-1], P[:, 1:]].sum(1).argmax()]


def infer_order(X, Y):
    # Quiet frames preserve local time correlation. During loud sounds
    # the wrapped phase has much shorter memory. Subtract their row
    # correlations to remove the common spatial response of the camera.
    power = np.mean(X[:, :, 0] ** 2, 1)
    loud = np.argsort(power)[-len(X) // 3 :]
    L = process(Y, blocks(X) + [loud], 0.003)
    return path(L[:-1].mean(0) - 0.8 * L[-1])


def make(x, j, perm):
    return x[np.arange(len(x))[:, None], j[:, None] + perm]


def project(x, y, w):
    # estimate both quadratures of a sinusoid
    c, s = x

    def dot(f, g):
        return np.sum(f * g * w, axis=-1)

    p, q = dot(c, c) + 1e-7, dot(s, s) + 1e-7
    r = dot(c, s)
    d, e = dot(c, y), dot(s, y)
    det = p * q - r * r
    a, b = (d * q - e * r) / det, (p * e - r * d) / det
    return a, b, dot(y, y) - a * d - b * e


def burst(x, y, w, seed):
    n = len(y)
    m = x.reshape(-1, x.shape[-1])

    def f(t):
        phase = (m @ t).reshape(n, -1)
        co, si = np.cos(phase), np.sin(phase)
        c, s = hp(co), hp(si)
        a, b, _ = project((c, s), y, w)
        r = a[:, None] * c + b[:, None] * s - y
        obj = 0.5 * (r * w * r).sum()
        g = (b[:, None] * co - a[:, None] * si) * back(w * r)
        return obj, m.T @ g.ravel()

    return minimize(f, seed, jac=True, method="L-BFGS-B", options={"maxiter": 25}).x


def choose(x, y, w, t, perm):
    z = x @ t
    co, si = [
        hp(np.lib.stride_tricks.sliding_window_view(v, 25, axis=1)[:, :, perm])
        for v in (np.cos(z), np.sin(z))
    ]
    a, b, err = project((co, si), y[:, None], w[:, None])
    return err.argmin(1), err.min(1) / (w * y * y).sum(1)


def align(x, y, w, perm, quick=False):
    # Whiten audio and align signed cross-correlation peaks.
    m = x.reshape(-1, 53)
    chol = np.linalg.cholesky(m.T @ m / len(m))
    q = np.linalg.solve(chol, m.T).T.copy().reshape(x.shape)

    data = q
    views = np.lib.stride_tricks.sliding_window_view(data, 25, 1)
    R = (views @ back(y * w)[:, perm.argsort()][:, None, :, None]).squeeze(-1)
    R /= np.linalg.norm(R, axis=2, keepdims=True)
    candidates = []
    for k in range(25):
        r = R[k, 7].copy()
        for _ in range(14):
            pr = R @ r
            ids = np.argmax(abs(pr), axis=1)
            val = pr[np.arange(len(R)), ids]
            r = (val**5) @ R[np.arange(len(R)), ids]
            r /= np.linalg.norm(r)
        candidates.append((np.mean(val**4), r))
    best = 10
    for _, r in sorted(candidates, key=lambda t: -t[0])[: (1 if quick else 5)]:
        impulse = np.linalg.solve(chol.T, r)
        for k in (0, -4, 4, -8, 8):
            t = chol.T @ np.roll(impulse, k)
            t /= np.linalg.norm(t)
            for it in range(7):
                ids, err = choose(q, y, w, t, perm)
                sel = np.argsort(err)[: int(len(err) * (0.60 if it < 3 else 0.92))]
                t = burst(make(q[sel], ids[sel], perm), y[sel], w[sel], t)
                if it == 2 and np.median(err) > 0.55:
                    break
            if np.mean(err) < best:
                best = np.mean(err)
                win = t
            if best < 0.1:
                break
        if best < 0.1:
            break
    if quick:
        return best, None, None
    coef = np.linalg.solve(chol.T, win)
    options = [chol.T @ np.roll(coef, k) for k in range(-15, 16)]
    win = min(options, key=lambda b: np.mean(choose(q, y, w, b, perm)[1]))
    for _ in range(7):
        ids, err = choose(q, y, w, win, perm)
        win = burst(make(q, ids, perm), y, w, win)
    # Escape shifted local fits by minimizing error using all bursts.
    for _ in range(3):
        coef = np.linalg.solve(chol.T, win)
        trials = []
        for k in range(-5, 6):
            b = chol.T @ np.roll(coef, k)
            ids, err = choose(q, y, w, b, perm)
            trials.append((np.mean(err), k, b))
        _, k, win = min(trials)
        if k == 0:
            break
        for _ in range(3):
            ids, err = choose(q, y, w, win, perm)
            win = burst(make(q, ids, perm), y, w, win)
    ids, err = choose(q, y, w, win, perm)
    return np.mean(err), np.linalg.solve(chol.T, win), ids


def toe(rows, k):
    return np.lib.stride_tricks.sliding_window_view(
        np.pad(rows, ((0, 0), (k - 1, k - 1))), k, axis=1
    )[:, :, ::-1].copy()


def split(b):
    # Convolution commutes. For two idle responses b_i and b_j,
    # b_i * signs_j = b_j * signs_i, with the gains absorbed in signs.
    # The smallest right singular vector estimates all signed gains
    # up to a common scale. Recover signs before alternating LS.
    p = len(b)
    mat = toe(b, 30)
    rows = []
    for i in range(p):
        for j in range(i):
            a = np.zeros((82, p, 30))
            a[:, j] = mat[i]
            a[:, i] = -mat[j]
            rows.append(a.reshape(82, -1))
    _, s, vt = np.linalg.svd(np.vstack(rows), full_matrices=False)
    print("Last five singular values", s[-5:])
    raw = vt[-1].reshape(p, 30)
    st = np.sign(raw)
    amp = np.abs(raw).mean(0)
    amp /= amp.mean()
    for _ in range(6):
        filt = np.linalg.lstsq(toe(st * amp, 24).reshape(-1, 24), b.ravel(), rcond=None)[0]
        H = toe(filt[None], 30)[0]
        est = np.linalg.lstsq(H, b.T, rcond=None)[0].T
        st = np.sign(est)
        amp = np.linalg.lstsq((H * st[:, None]).reshape(-1, 30), b.ravel(), rcond=None)[0]
        amp /= amp.mean()
    return st, amp, filt


def transitions():
    idx = np.indices((10, 10, 10)).reshape(3, -1).T + np.arange(3) * 10
    steps = np.ones((1001, 30))
    steps[np.arange(1, 1001)[:, None], idx] = -1
    return steps


def score_frame(a, u, v, z, perm):
    t = z @ a.transpose(0, 2, 1)
    cost = np.zeros(len(z))
    for T, y, w in zip(t, u, v):
        cs = [
            hp(np.lib.stride_tricks.sliding_window_view(x, 25, axis=1)[:, :, perm])
            for x in (np.cos(T), np.sin(T))
        ]
        _, _, err = project(cs, y, w)
        cost += err.min(1)
    return cost


def rank(a, u, v, states, perm):
    # Each residual term is nonnegative. Score two promising states
    # in full to get an upper bound on the runner-up. A partial cost
    # above that bound safely eliminates a continuation.
    order = np.argsort(-np.sum(u * u * v, axis=1))
    a, u, v = a[order], u[order], v[order]
    scores = score_frame(a[:3], u[:3], v[:3], states, perm)
    two = np.argsort(scores)[:2]
    bound = np.max(scores[two] + score_frame(a[3:], u[3:], v[3:], states[two], perm))
    for start, end in [(3, 7), (7, 16)]:
        keep = np.flatnonzero(scores <= bound + 1e-7)
        scores[keep] += score_frame(a[start:end], u[start:end], v[start:end], states[keep], perm)
    return scores


def sweep(a, u, v, st, amp, filt, perm):
    # Every legal continuation of the previous winner, including hold.
    # No label, event time or clock data enter this pass.
    cr = transitions()
    histories = []
    ratios = []
    stack = toe(filt[None], 30)[0] * amp
    for i in range(len(a) // 16):
        sl = slice(16 * i, 16 * i + 16)
        z = rank(a[sl] @ stack, u[sl], v[sl], cr * st, perm)
        order = np.argsort(z)
        st = st * cr[order[0]]
        histories.append(st)
        ratios.append(z[order[1]] / z[order[0]])
    return np.stack(histories), np.array(ratios)


def words(q):
    changes = np.diff(q, axis=0) != 0
    t = np.flatnonzero(changes.any(axis=1)) + 1
    cols = np.where(changes)[1].reshape(-1, 3) % 10
    groups = np.split(cols, np.flatnonzero(np.diff(t) > 30) + 1)
    return ["".join(map(str, g.ravel())) for g in groups]


def recover(X, Y, W):
    a, u, v = design(X, Y, W)
    order = infer_order(X, Y)
    print("Wiring path", order, flush=True)
    fits = []
    for ix in blocks(X):
        ids = (ix[:, None] * 16 + np.arange(16)).ravel()
        if not fits:
            candidates = [order.argsort(), order[::-1].argsort()]
            perm = min(candidates, key=lambda p: align(a[ids], u[ids], v[ids], p, True)[0])
        loss, b, j = align(a[ids], u[ids], v[ids], perm)
        if not fits:
            # A pilot fit only orders the two hypotheses. Try the opposite
            # orientation when the first full fit fails its residual test.
            if loss >= 0.1:
                perm = 24 - perm
                loss, b, j = align(a[ids], u[ids], v[ids], perm)
            print("Orientation", perm, flush=True)
        print("Calibration", ix[[0, -1]], loss, flush=True)
        if loss < 0.1:
            fits.append((ix, b))
            # Three independent signed gain vectors overdetermine the
            # shared response. Leave later idle intervals for validation.
            if len(fits) == 3:
                break
    assert len(fits) >= 3
    st, amp, filt = split(np.stack([b for ix, b in fits]))
    start = fits[0][0][0]
    left, _ = sweep(
        a.reshape(-1, 16, 40, 53)[:start][::-1].reshape(-1, 40, 53),
        u.reshape(-1, 16, 22)[:start][::-1].reshape(-1, 22),
        v.reshape(-1, 16, 22)[:start][::-1].reshape(-1, 22),
        st[0],
        amp,
        filt,
        perm,
    )
    q, margin = sweep(a, u, v, left[-1], amp, filt, perm)
    for (ix, b), signs in zip(fits, st):
        assert np.all(abs(q[ix] @ signs) == 30)
    print("Minimum runner-up ratio", margin.min())
    return q, amp, filt, margin, perm


if __name__ == "__main__":
    root = Path(sys.argv[1])
    q, _, _, _, _ = recover(*observe(root / "dial.mkv"))
    result = words(q)
    assert len(result) == 4 and sum(map(len, result)) == 27 * 2 * 3
    (root / "answer.json").write_text(json.dumps(dict(strokes=result)) + "\n")
