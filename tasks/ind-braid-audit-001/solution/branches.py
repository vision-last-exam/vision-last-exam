"""Register the two monochrome branches in detector coordinates."""

from heapq import heappop, heappush

import numpy as np
from bundles import inverse, tile_view


def active():
    tiles = np.zeros((92, 128), bool)
    tiles[10:-6, 6:-6] = True
    return np.flatnonzero(tiles)


def summary(frames, channel):
    # Every 12 x 12 core survives the two stages. Retain 4 x 4 local averages.
    a = np.asarray(frames)[:, :, :, channel]
    b = (
        a.reshape(27, 92, 4, 3, 128, 4, 3)
        .mean((3, 6), dtype=np.float32)
        .transpose(1, 3, 0, 2, 4)
    )
    b = b.reshape(-1, 27, 4, 4)[active()]
    b -= b.mean((2, 3), keepdims=True)
    v = b.reshape(-1, 16)
    eigen, axes = np.linalg.eigh(v.T @ v / len(v))
    b = (v @ (axes / np.sqrt(eigen + 10) @ axes.T)).reshape(b.shape)
    return b / np.linalg.norm(b.reshape(len(b), -1), axis=1)[:, None, None, None]


def votes(ref, candidate):
    ids = active()
    flat = -ref.reshape(len(ids), -1)
    best = np.full(len(flat), -np.inf)
    hit = np.zeros(len(flat), int)
    for s in range(8):
        z = np.ascontiguousarray(inverse(candidate, s)).reshape(flat.shape)
        for start in range(0, len(z), 768):
            sl = slice(start, start + 768)
            c = flat[sl] @ z.T
            k = c.argmax(1)
            vals = c[np.arange(len(k)), k]
            hit[sl] = np.where(vals > best[sl], 8 * ids[k] + s, hit[sl])
            np.maximum(best[sl], vals, out=best[sl])
    return hit, best


def rectify(a, hit):
    out = np.empty_like(a)
    for s in range(8):
        keep = hit % 8 == s
        loc = np.searchsorted(active(), hit[keep] // 8)
        out[keep] = inverse(a[loc], s)
    return out


def pair(red, green, blue):
    # Seek a triple whose intensity sum is nearly constant. Start with
    # each colour in turn, then find the missing component of the pair.
    g, rg = votes(red, green)
    b, rb = votes(red, blue)
    green_first = rectify(green, g)
    blue_first = rectify(blue, b)
    gb, rgb = votes(red + green_first, blue)
    bg, rbg = votes(red + blue_first, green)
    confidence = np.maximum(rg + rgb, rb + rbg)
    prefer = rg + rgb > rb + rbg
    return (np.where(prefer, g, bg), np.where(prefer, gb, b)), confidence


def symmetry():
    core = np.arange(4).reshape(2, 2)
    turn = [tuple(inverse(core, s).ravel()) for s in range(8)]
    # compose[a][b] describes a followed by b
    compose = [[turn.index(tuple(q[i] for i in p)) for q in turn] for p in turn]
    rev = [line.index(0) for line in compose]
    return turn, compose, rev


def parent(p, stage):
    y, x = divmod(p, 128)
    i, v = divmod(y - stage, 2)
    j, u = divmod(x - stage, 2)
    return i * (64 - stage) + j, v * 2 + u


def addr(d, stage, t):
    i, j = divmod(d, 64 - stage)
    return (i * 2 + stage + t // 2) * 128 + j * 2 + stage + t % 2


def rail(d, stage):
    i, j = divmod(d, 64 - stage)
    return i < 5 or j < 3 or i >= 43 - stage or j >= 61 - stage


def factor(hit, conf):
    # Embed the source grid of the first guide and destination grid of
    # the second in their shared middle plane. They meet on 12 px cores.
    turn, compose, rev = symmetry()
    sizes = (46 * 64, 45 * 63)
    code = [np.full(n, -1, int) for n in sizes]
    used = [np.zeros(n, bool) for n in sizes]
    neighbors = [[[] for _ in range(n)] for n in sizes]
    for p, v, weight in zip(
        active().tolist(), hit.tolist(), conf.tolist(), strict=True
    ):
        q, s = divmod(v, 8)
        a, u = parent(p, 0)
        b, t = parent(q, 1)
        neighbors[0][a].append((u, b, t, s, weight))
        neighbors[1][b].append((t, a, u, rev[s], weight))
    queue = []
    for side, n in enumerate(sizes):
        for i in range(n):
            if rail(i, side):
                heappush(queue, (-10.0, side, i, i, 0))
    while queue:
        _, side, i, d, r = heappop(queue)
        if code[side][i] >= 0 or used[side][d]:
            continue
        code[side][i] = 8 * d + r
        used[side][d] = True
        nxt = 1 - side
        for u, j, t, s, w in neighbors[side][i]:
            if code[nxt][j] >= 0:
                continue
            z = addr(d, side, turn[r][u])
            v, quad = parent(z, nxt)
            orient = compose[rev[s]][r]
            if turn[orient][t] == quad:
                heappush(queue, (-w, nxt, j, v, orient))
    print("Unplaced tiles", *[np.count_nonzero(c < 0) for c in code])
    assert all(np.all(c >= 0) for c in code)
    back = code[1]
    order = np.argsort(back // 8)
    second = 8 * order + np.array(rev)[back[order] % 8]
    return [code[0].reshape(46, 64).tolist(), second.reshape(45, 63).tolist()]


def undo(frames, channel, tables):
    for table in tables[::-1]:
        code = np.asarray(table)
        h, w = code.shape
        for frame in frames:
            tiles = tile_view(frame, h, w)[:, :, :, :, channel]
            observed = tiles.reshape(-1, 24, 24).copy()
            for s in range(8):
                mask = code % 8 == s
                tiles[mask] = inverse(observed[code[mask] // 8], s)


def combine(frames):
    planes = [summary(frames, ch) for ch in (2, 1, 0)]
    matches, confidence = pair(*planes)
    all_codes = []
    for ch, mapping in enumerate(matches):
        code = factor(mapping, confidence)
        undo(frames, 1 - ch, code)
        all_codes.extend(code)
    return all_codes
