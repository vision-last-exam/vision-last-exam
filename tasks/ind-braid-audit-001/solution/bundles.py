"""Untangle both coherent fibre guides from the 27 unlabelled mosaics."""

from heapq import heappop, heappush

import numpy as np


def envelope(im):
    r, g, b = np.moveaxis(im.astype(np.float32), -1, 0)
    return np.sqrt((r - g) ** 2 + (g - b) ** 2 + (b - r) ** 2)


def orient(frame):
    # The outer D4 carrier has a wider fixed rail along its top.
    def rough(a):
        m = envelope(a[84:132])
        x = 12 + np.arange(4, 60) * 24
        return np.mean((m[:, x] - m[:, x - 1]) ** 2)

    return frame if rough(frame) < rough(frame[::-1, ::-1]) else frame[::-1, ::-1]


def inverse(observed, s):
    original = np.rot90(observed, -(s % 4), axes=(-2, -1))
    return original[..., ::-1] if s >= 4 else original


def edges(a):
    """Clockwise, starting along the top."""
    return np.stack(
        (a[..., 0, :], a[..., :, -1], a[..., -1, ::-1], a[..., ::-1, 0]), -2
    )


def orientations():
    tile = np.arange(24**2).reshape(24, 24)
    lookup = {tuple(e): (k, 1) for k, e in enumerate(edges(tile))}
    lookup.update({tuple(e[::-1]): (k, -1) for k, e in enumerate(edges(tile))})
    pose = {
        (s, k): lookup[tuple(e)]
        for s in range(8)
        for k, e in enumerate(edges(inverse(tile, s)))
    }
    undo = {(k, *value): s for (s, k), value in pose.items()}
    return pose, undo


def tile_view(frame, h, w):
    b = 12 * (46 - h)
    return (
        frame[b : b + h * 24, b : b + w * 24]
        .reshape(h, 24, w, 24, 3)
        .transpose(0, 2, 1, 3, 4)
    )


def links(images, h, w, ids):
    z = np.stack(
        [edges(envelope(tile_view(im, h, w))).reshape(-1, 24)[ids] for im in images], 1
    )
    z -= z.mean(axis=-1, keepdims=True)
    z /= np.linalg.norm(z.reshape(len(z), -1), axis=1)[:, None, None]
    a = z.reshape(len(z), -1)
    best = np.full(len(a), -np.inf)
    match = {}
    for d in (1, -1):
        b = np.ascontiguousarray(z[:, :, ::d]).reshape(a.shape)
        for start in range(0, len(a), 768):
            sel = np.s_[start : start + 768]
            scores = a[sel] @ b.T
            scores[ids[sel, None] // 4 == ids[None, :] // 4] = -np.inf
            winners = scores.argmax(axis=1)
            value = scores[np.arange(len(winners)), winners]
            for j in np.flatnonzero(value > best[sel]):
                match[ids[start + j]] = value[j], ids[winners[j]], d
            np.maximum(best[sel], value, out=best[sel])
    print(
        "grid",
        h,
        w,
        "edges",
        len(match),
        "mutual",
        sum(match[j][1] == i for i, (_, j, d) in match.items()),
        "minimum similarity",
        min(best),
    )
    return match


def solve_layer(images, h, w):
    # A known rectangular rail anchors the pose and the absolute addresses.
    pos = np.arange(h * w).reshape(h, w)
    free = np.zeros_like(pos, bool)
    free[5:-3, 3:-3] = True
    dy, dx = (-1, 0, 1, 0), (0, 1, 0, -1)
    rail = []
    for k in range(4):
        inside = np.roll(free, (-dy[k], -dx[k]), axis=(0, 1))
        rail.extend((4 * pos[inside & ~free] + k).tolist())
    ids = np.r_[rail, (4 * pos[free, None] + np.arange(4)).ravel()]
    match = links(images, h, w, ids)
    pose, undo = orientations()
    code = 8 * pos
    code[free] = -1
    used = (~free).ravel().copy()
    queue = []

    def add(i, j, k):
        dest, s = divmod(code[i, j], 8)
        y, x = i + dy[k], j + dx[k]
        if code[y, x] != -1:
            return
        side, sign = pose[s, k]
        score, other, d = match[4 * dest + side]
        t = undo[(k + 2) % 4, other % 4, -sign * d]
        heappush(queue, (-score, y, x, other // 4, t))

    for edge in rail:
        add(*divmod(edge // 4, w), edge % 4)
    while queue:
        _, i, j, dest, s = heappop(queue)
        if code[i, j] != -1 or used[dest]:
            continue
        code[i, j] = 8 * dest + s
        used[dest] = True
        for k in range(4):
            add(i, j, k)
    assert used.all(), np.sum(~used)
    for im in images:
        tiles = tile_view(im, h, w)
        observed = tiles.reshape(-1, 24, 24, 3).copy()
        for s in range(8):
            idx = code % 8 == s
            data = observed[code[idx] // 8].transpose(0, 3, 1, 2)
            tiles[idx] = inverse(data, s).transpose(0, 2, 3, 1)
    return code.tolist()


def unbundle(images):
    images = [np.ascontiguousarray(orient(frame)) for frame in images]
    from branches import combine

    branches = combine(images)
    second = solve_layer(images, 45, 63)
    first = solve_layer(images, 46, 64)
    return images, [first, second, *branches]
