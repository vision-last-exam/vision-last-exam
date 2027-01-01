"""Replay video measurements. No closing turns or card identities in the motion model."""

import av
from scipy.fft import rfft2, irfft2
from scipy.ndimage import gaussian_filter
from scipy.optimize import Bounds, LinearConstraint, milp
from itertools import permutations
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

per = np.array(list(permutations(range(4))))
P = len(per)
inv = np.argsort(per, axis=1)
key = {tuple(row): i for i, row in enumerate(per)}
# For a candidate accumulated mapping a and new local mapping e,
# the previous accumulator is inv(e) composed with a.
prev = np.array([[key[tuple(v[a])] for v in inv] for a in per])
idx = np.arange(P)


def solve(clicks, links, yscale, sigma=0, seed=0):
    ts = list(map(int, clicks))
    pts = np.array(list(clicks.values()), dtype=float)
    pts += np.random.default_rng(seed).normal(size=pts.shape) * sigma
    pts[:, :, 1] *= yscale
    diffs = (pts[1:, per] - pts[:-1, None]) / np.diff(ts)[:, None, None, None]
    cost = 0.25 * np.linalg.norm(diffs, axis=3).sum(axis=2)
    first = {t for t, i, u, j in links}
    last = {t: max(u for a, i, u, j in links if a == t) for t in first}
    # D has a cumulative-permutation dimension only during a constrained segment.
    D = cost[0, None]
    paths = []
    group = None
    assert ts[0] not in first
    for step in range(1, len(diffs)):
        t, u = ts[step : step + 2]
        if t in first:
            assert group is None
            group = t
        v = diffs[step - 1][idx[:, None], inv]
        smooth = np.linalg.norm(v[:, None] - diffs[step][None], axis=3).sum(axis=2)
        full = D[:, :, None] + smooth[None]
        pred = full.argmin(axis=1)
        val = full.min(axis=1) + cost[step]
        if group is None:
            paths.append(pred)
            D = val
            continue
        if t == group:
            D = np.full((P, P), np.inf)
            D[idx, idx] = val[0]
            back = np.broadcast_to(pred, (P, P))
        else:
            D = val[prev, idx]
            back = prev * P + pred[prev, idx]
        for a, i, b, j in links:
            if a == group and b == u:
                D[per[:, i] != j] = np.inf
        if u == last[group]:
            best = D.argmin(axis=0)
            D = D[best, idx][None]
            back = back[best, idx][None]
            group = None
        paths.append(back)
    assert group is None and np.isfinite(D.min())
    k = D.argmin()
    trace = [k % P]
    for p in reversed(paths):
        k = p.flat[k]
        trace.append(k % P)
    states = [np.arange(4)]
    for edge in reversed(trace):
        states.append(states[-1][inv[edge]])
    for t, i, u, j in links:
        assert states[ts.index(t)][i] == states[ts.index(u)][j]
    return {t: "".join("ABCD"[a] for a in row) for t, row in zip(ts, states)}


def unpack(s):
    return np.frombuffer(bytes.fromhex(s), dtype=np.uint8).astype(np.float32)


def register(plane, mark):
    bx, by, pattern = mark
    x = bx * 16
    y = by * 16
    search = plane[y - 24 : y + 37, x - 24 : x + 37]
    probes = np.lib.stride_tricks.sliding_window_view(search, (46, 46))[:, :, ::3, ::3]
    delta = probes - unpack(pattern).reshape(16, 16)
    scores = np.mean(delta**2, axis=(2, 3))
    r, c = np.unravel_index(scores.argmin(), scores.shape)
    return x + c, y + r


def _ends(start, count, size):
    f = start + size * np.arange(count)
    b = f + size - 1
    return np.r_[start - 1, np.stack((b, f), axis=1).ravel(), start + count * size]


def _half(Y, indices):
    _, h, w = Y.shape
    v = Y[indices]
    return v.reshape(len(v), h // 2, 2, w // 2, 2).mean((2, 4), dtype=np.float32)


def _coarse(img):
    """Estimate endpoint translations by partially whitened phase correlation."""
    n, h, w = img.shape
    z = img.reshape(n, h // 2, 2, w // 2, 2).mean((2, 4))
    z -= gaussian_filter(z, (0, 2, 2))
    _, h, w = z.shape
    for axis, size in [(1, h), (2, w)]:
        taper = np.minimum(1.0, np.minimum(np.arange(size), np.arange(size)[::-1]) / 12)
        z *= taper.reshape((1, -1, 1) if axis == 1 else (1, 1, -1))
    s = rfft2(z)
    s /= np.maximum(1.0, np.abs(s)) ** 0.55
    dy = np.arange(-12, 13)
    dx = np.arange(-19, 20)
    shifts = np.zeros((n, n, 2), int)
    for i in range(n - 1):
        a = irfft2(s[i + 1 :] * s[i].conj(), s=(h, w))
        window = a[:, dy[:, None], dx]
        index = np.argmax(window.reshape(len(a), -1), axis=1)
        shifts[i, i + 1 :, 0] = dy[index // len(dx)]
        shifts[i, i + 1 :, 1] = dx[index % len(dx)]
    return 2 * shifts


def _align(img, forecast, shifts):
    n, h, w = img.shape
    C = np.zeros((n, n))
    # Refine to two-pixel steps. Use an interior grid common to all shifts.
    rows = slice(28, h - 28, 4)
    cols = slice(42, w - 42, 4)
    for i in range(n - 1):
        p = img[i, rows, cols]
        q = forecast[i, rows, cols]
        for j in range(i + 1, n):
            y, x = shifts[i, j]
            best = np.inf
            for dy in range(y - 1, y + 2):
                sy = slice(rows.start + dy, rows.stop + dy, 4)
                for dx in range(x - 1, x + 2):
                    sx = slice(cols.start + dx, cols.stop + dx, 4)
                    a = np.abs(img[j, sy, sx] - p).mean()
                    b = np.abs(forecast[j, sy, sx] - q).mean()
                    best = min(best, 0.35 * a + 0.65 * b)
            C[i, j] = C[j, i] = best
    return C


def costs(Y, start, count, size):
    """0 is prefix, 1+2*i forward, 2+2*i reversed, final index suffix."""
    tail = _ends(start, count, size)
    inside = np.r_[-1, np.tile([-1, 1], count), 1]
    current = _half(Y, tail)
    previous = _half(Y, tail + inside * 2)
    forecast = current + 0.25 * (current - previous)
    C = _align(current, forecast, _coarse(current))
    head = np.arange(len(tail))
    head[1:-1] = head[1:-1].reshape(-1, 2)[:, ::-1].ravel()
    return C[:, head]


def recover(cost, exclude=()):
    length = len(cost)
    n = (length - 2) // 2
    flip = np.arange(length)
    flip[1:-1] = flip[1:-1].reshape(-1, 2)[:, ::-1].flatten()
    # A splice joins two of the 2n exposed ends or a boundary. It can be
    # traversed in either direction. A complete path uses every end once.
    i, j = np.triu_indices(length, 1)
    valid = (flip[i] != j) & ((i != 0) | (j != length - 1))
    i, j = i[valid], j[valid]
    tail = np.where(i == 0, 0, flip[i])
    weights = cost[tail, j]
    constraints = [
        (np.arange(length)[:, None] == i).astype(float)
        + (np.arange(length)[:, None] == j)
    ]
    lower = [1.0] * length
    upper = [1.0] * length
    if exclude:
        constraints.append(np.isin(np.arange(len(i)), exclude).astype(float)[None])
        lower.append(-np.inf)
        upper.append(n)
    while True:
        result = milp(
            weights,
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(np.vstack(constraints), lower, upper),
            options={"mip_rel_gap": 0.0},
        )
        assert result.success
        chosen = np.flatnonzero(result.x > 0.5)
        partner = {}
        for a, b in zip(i[chosen], j[chosen]):
            partner[a] = b
            partner[b] = a
        path = []
        node = 0
        while partner[node] != length - 1:
            v = partner[node]
            path.append(int((v + 1) // 2 if v % 2 else -(v // 2)))
            node = flip[v]
        if len(path) == n:
            return path, result.fun, chosen.tolist()
        left = set(range(1, length - 1))
        for v in path:
            left.difference_update({2 * abs(v) - 1, 2 * abs(v)})
        while left:
            node = next(iter(left))
            cycle = set()
            while node not in cycle:
                cycle.update({node, flip[node]})
                node = partner[flip[node]]
            left -= cycle
            mask = np.isin(i, list(cycle)) & np.isin(j, list(cycle))
            constraints.append(mask.astype(float)[None])
            lower.append(-np.inf)
            upper.append(len(cycle) // 2 - 1)


def origin(plane, template):
    """Register the public crop against a sparse pre-encode field of view."""
    y = (
        np.arange(56, 472, 32)[None, None, :, None]
        - np.arange(0, 37, 2)[:, None, None, None]
    )
    x = (
        np.arange(80, 880, 32)[None, None, None, :]
        - np.arange(0, 65, 2)[None, :, None, None]
    )
    err = ((plane[y, x] - unpack(template).reshape(13, 25)) ** 2).mean((2, 3))
    dy, dx = np.unravel_index(err.argmin(), err.shape)
    return int(dx * 2), int(dy * 2)


def chronological(planes, count):
    start = 561 - 9 * count
    cost = costs(planes, start, count, 9)
    path, value, selected = recover(cost)
    _, second, _ = recover(cost, selected)
    assert second > value
    print("splice gap", round(second - value, 5), flush=True)
    sequence = list(range(start))
    for k in path:
        a = start + 9 * (abs(k) - 1)
        block = list(range(a, a + 9))
        sequence.extend(block if k > 0 else reversed(block))
    sequence.extend(range(561, 570))
    assert sorted(sequence) == list(range(570))
    return path, sequence


def track(planes, data, sequence, prefix):
    start, stop = data["start"], data["end"]
    x, y, w, h = data["window"]
    scale = 2 if w == 1280 else 3
    base = stop - 569 + prefix
    clock = [
        start + round(k * (base - 1 - start) / (prefix - 1)) for k in range(prefix)
    ] + list(range(base, stop + 1))
    offsets = [(32, 18)] * 570
    for key, pattern in data["views"].items():
        first = int(key)
        offsets[first : first + 9] = [origin(planes[first], pattern)] * 9
    obs = {}
    for j, marks in data["motion"].items():
        k = sequence[clock.index(int(j))]
        dx, dy = offsets[k]
        plane = np.zeros((540, 960), np.uint8)
        plane[dy : dy + 504, dx : dx + 896] = planes[k]
        points = []
        for mark in marks:
            col, row = register(plane, mark)
            points.append(
                [round((x + col * w / 960) / scale), round((y + row * h / 540) / scale)]
            )
        obs[int(j)] = sorted(points)
    views = planes[:prefix, 12::20, 18::20].reshape(prefix, -1)
    keys = list(data["shows"])
    templates = [
        unpack(data["shows"][k]).reshape(27, 48)[1:26, 2:46].flatten() for k in keys
    ]
    rows, indices = linear_sum_assignment(cdist(templates, views, "sqeuclidean"))
    opening = [keys[r] for _, r in sorted(zip(indices, rows), reverse=data["reverse"])]
    return opening, obs


def run(movie, data):
    with av.open(str(movie)) as video:
        video.streams.video[0].thread_count = 1
        planes = np.stack([f.to_ndarray()[:504].copy() for f in video.decode(video=0)])
    assert planes.shape == (570, 504, 896)
    count = 16 if movie.stem in "ABCDE" else 24
    path, sequence = chronological(planes, count)
    opening, obs = track(planes, data, sequence, 561 - 9 * count)
    states = solve(obs, data["links"], 5 if data["shallow"] else 1)
    return dict(cards=[opening[ord(i) - 65] for i in states[max(states)]], order=path)


def main(folder):
    folder = Path(folder)
    out = {}
    for path in sorted(Path(__file__).with_name("landmarks").glob("*.json")):
        out[path.stem] = run(
            folder / (path.stem + ".mp4"), json.loads(path.read_text())
        )
    assert len(out) == 8
    (folder / "answer.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
