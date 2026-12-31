"""Recover profiles by nonlocal slope bounds, then solve the crossing constraints."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 192


n = N
dist = np.abs(np.subtract.outer(np.arange(n), np.arange(n)))


def encode(z):
    return np.rint(
        np.max(256 * (z[None, :] - z[:, None]) / np.maximum(dist, 1), axis=1)
    ).astype(int)


def check(s):
    # vectorized all possible offsets
    needed = (
        np.rint(np.rint(s[:, None] * np.arange(1, n) / 256) * 256 / np.arange(1, n))
        == s[:, None]
    ).argmax(1) + 1
    x = np.arange(n)
    grid = (x[:, None] - x[None, :]) % n
    yes = np.zeros_like(grid, bool)
    for sign in [1, -1]:
        nearest = np.where(
            s[:, None] > s[None, :], (sign * (x[None, :] - x[:, None])) % n, 999
        ).min(1)
        yes |= (nearest[:, None] >= needed[:, None]) & (
            (n - 1 - grid if sign == 1 else grid) >= needed[:, None]
        )
    return np.flatnonzero(yes.all(0))


def decode(s):
    cost = (s[:, None] * dist + 128) // 256
    a = np.where(s == 0, 0, -100000)
    for _ in range(n):
        z = np.max(a[None, :] - cost, axis=1)
        if np.array_equal(z, a):
            break
        a = z
    if np.array_equal(encode(z), s):
        return z - z[0]


def candidate_profiles(data):
    q = []
    tag = []
    for i, s in enumerate(data):
        for j in check(s):
            z = decode(np.roll(s, -j))
            if z is not None:
                q.extend([z, z[::-1] - z[-1]])
                tag.extend([i, i])
    return np.array(q), np.array(tag)


def boundary(q, tag):
    # if a is north from west and b south from west then west rise w is
    # unknown. Every w+q[b,j]-q[a,j] must occur as an endpoint contrast.
    e = q[:, -1]
    lim = int(np.max(abs(e)))
    D = set(map(int, e))
    valid = sum(1 << (v + lim) for v in D if v > 0)
    members = sum(1 << (v + lim) for v in D)
    # shift mask by an additional bias to avoid negative shifts
    masks = [
        (members << (3 * lim)) >> (int(d) + 3 * lim)
        for d in range(-3 * lim, 3 * lim + 1)
    ]
    order = [-1] + list(
        np.random.default_rng(4).permutation(np.arange(1, q.shape[1] - 1))
    )
    for a in np.flatnonzero(e < 0):
        for b in np.flatnonzero(e < 0):
            if tag[a] == tag[b]:
                continue
            # require SW>SE>NW>NE, so west rise > -e[b].
            m = valid & ~((1 << (lim + 1 - int(e[b]))) - 1)
            diff = q[b] - q[a]
            for j in order:
                d = int(diff[j])
                if abs(d) > 2 * lim:
                    m = 0
                    break
                m &= masks[d + 3 * lim]
                if not m:
                    break
            while m:
                w = (m & -m).bit_length() - 1 - lim
                m &= m - 1
                yield a, b, w, int(w + diff[-1])


def frames(q, tag):
    e = q[:, -1]
    index = {k: np.flatnonzero(e == k) for k in set(e)}
    north_south = 0
    sides = 0
    for a, b, rise, right_rise in boundary(q, tag):
        north_south += 1
        col = q[b] - q[a] + rise
        for l in index[rise]:
            for r in index[right_rise]:
                if len(set(tag[[a, b, l, r]])) != 4:
                    continue
                span = q[r] - q[l] + e[a]
                if not all(x in index for x in span):
                    continue
                sides += 1
                pos = [index[d] for d in span] + [index[d] for d in col]
                for i, k in zip([0, n - 1, n, 2 * n - 1], [a, b, l, r]):
                    pos[i] = np.array([k])
                top, left = q[a], q[l]
                used = set()
                while len(used) < 2 * n:
                    old = len(used)
                    if any(not len(opt) for opt in pos):
                        break
                    for i, opts in enumerate(pos):
                        if i in used or len(opts) != 1:
                            continue
                        used.add(i)
                        t = opts[0]
                        for j, z in enumerate(pos):
                            if j in used:
                                continue
                            z = z[tag[z] != tag[t]]
                            if i < n <= j:
                                z = z[q[z, i] + top[j - n] == q[t, j - n] + left[i]]
                            if j < n <= i:
                                z = z[q[z, i - n] + left[j] == q[t, j] + top[i - n]]
                            pos[j] = z
                    if len(used) == old:
                        break
                if not min(map(len, pos)):
                    continue
                if len(used) != 2 * n:
                    raise ValueError("ambiguous layout")
                ass = np.array(pos).ravel()
                z = q[ass[:n]] + left[:, None]
                assert np.array_equal(z.T, q[ass[n:]] + top[:, None])
                assert len(set(tag[ass])) == 384
                yield z, tag[ass]
    print("Opposite edge candidates", north_south, "four sides", sides, flush=True)


def recover(ws):
    s = []
    for i in range(384):
        a = np.asarray(Image.open(ws / f"line{i:03}.png"), int)
        s.append((256 - a // 255).sum(0))
    q, tag = candidate_profiles(s)
    print("Directed transect hypotheses", len(q), flush=True)
    (result,) = frames(q, tag)
    return result


def obstruction(z):
    # At each integer stage connect the exterior to every low boundary
    # cell. Count how many previously reachable sites lose all escape
    # paths after the removal of each potential articulation vertex.
    n = len(z)
    m = n * n
    nodes = range(m)
    adj = [[] for _ in range(m + 1)]
    for i in nodes:
        y, x = divmod(i, n)
        for j in (
            ([i - n] if y else [])
            + ([i + n] if y < n - 1 else [])
            + ([i - 1] if x else [])
            + ([i + 1] if x < n - 1 else [])
        ):
            adj[i].append(j)
        if y in (0, n - 1) or x in (0, n - 1):
            adj[m].append(i)
            adj[i].append(m)
    h = z.ravel().tolist() + [-1000000]
    gain = [0] * m
    inner = np.arange(m).reshape(n, n)[1:-1, 1:-1].flatten()
    buckets = {}
    for i in inner.tolist():
        for level in range(h[i], h[i] + 15):
            buckets.setdefault(level, []).append(i)
    for level, targets in buckets.items():
        disc = [0] * (m + 1)
        low = [0] * (m + 1)
        sz = [1] * (m + 1)
        disc[m] = low[m] = 1
        timer = 1
        stack = [(m, iter(adj[m]))]
        while stack:
            i, it = stack[-1]
            j = next(it, None)
            if j is None:
                stack.pop()
                if not stack:
                    break
                u = stack[-1][0]
                if low[i] < low[u]:
                    low[u] = low[i]
                if u != m and low[i] >= disc[u] and level < h[u] + 15:
                    gain[u] += sz[i]
                sz[u] += sz[i]
            elif h[j] <= level:
                if not disc[j]:
                    timer += 1
                    low[j] = disc[j] = timer
                    stack.append((j, iter(adj[j])))
                elif disc[j] < low[i]:
                    # Including the parent edge leaves the >= articulation test unchanged.
                    low[i] = disc[j]
        for i in targets:
            if not disc[i]:
                gain[i] -= 1
    best = max(gain[i] for i in inner.tolist())
    pos = [list(divmod(i, n)) for i in inner.tolist() if gain[i] == best]
    return dict(sites=pos, gain=best)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    z, a = recover(folder)
    print("Crossing reconstruction", z.shape, len(a), flush=True)
    answer = obstruction(z)
    (folder / "answer.json").write_text(json.dumps(answer) + "\n")
