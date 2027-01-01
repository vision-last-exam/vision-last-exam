"""Reconstruct an unordered sequence archive using only public proposals."""

import json
import sys
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, permutations
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.fft import dctn, idctn
from scipy.optimize import linear_sum_assignment
from scipy.signal import correlate


def neutral(path, native, kernels):
    # Use a neutral middle gray for privacy regions before extracting clothing histograms.
    with Image.open(path) as image:
        observed = np.array(image, float)
    w, h = native[path.name]
    kx, ky = kernels[path.name]
    a = (
        inverse(h, observed.shape[0], ky)
        @ observed
        @ inverse(w, observed.shape[1], kx).T
    )
    correction = np.zeros((h, w))
    for x, y, r, b in extract_masks(a):
        correction[y:b, x:r] = 35.25
    delta = (
        basis(h, observed.shape[0], ky) @ correction @ basis(w, observed.shape[1], kx).T
    )
    return Image.fromarray(np.rint(observed + delta).clip(0, 255).astype(np.uint8))


def appearance(path, label, sizes, kernels):
    with neutral(path, sizes, kernels) as image:
        w, h = sizes[path.name]
        pixels = np.asarray(image.convert("L").resize((18, 36)), dtype=float)
        pixels = np.clip((pixels - 30) / (0.75 * 255), 0, 1)
    histograms = []
    for region in np.split(pixels[:, 3:-3], 3):
        bins = np.floor(region * 8).astype(int).clip(0, 7)
        hist = np.bincount(bins.ravel(), minlength=8)
        histograms.append(np.sqrt(hist / hist.sum()))
    return np.r_[np.concatenate(histograms), w / 32, h / 32]


@lru_cache(None)
def basis(n, m, kernel):
    kernel, phase = kernel
    x = phase / 8
    b = np.eye(n, dtype=np.float32)
    return np.asarray(
        Image.fromarray(b).resize(
            (m, n), Image.Resampling[kernel.upper()], box=(x, 0, n - 0.5 + x, n)
        ),
        dtype=np.float64,
    ).T


@lru_cache(None)
def inverse(n, m, kernel):
    return np.linalg.pinv(basis(n, m, kernel))


def identify(im, candidates, steps=3):
    a = np.asarray(im, dtype=float) - 128
    H, W = a.shape
    a = np.pad(a, ((0, -H % 8), (0, -W % 8)), mode="edge")
    P, Q = a.shape

    def freq(a):
        return dctn(a.reshape(P // 8, 8, Q // 8, 8), axes=(1, 3), norm="ortho")

    def image(d):
        return idctn(d, axes=(1, 3), norm="ortho").reshape(P, Q)

    q = np.reshape(im.quantization[0], (1, 8, 1, 8))
    center = np.rint(freq(a) / q) * q

    def loss(w, h, kx, ky):
        x = basis(w, W, kx) @ inverse(w, W, kx)
        y = basis(h, H, ky) @ inverse(h, H, ky)
        b = image(center)
        result = []
        for i in range(steps):
            residual = (
                freq(np.pad(y @ b[:H, :W] @ x, ((0, P - H), (0, Q - W)), mode="edge"))
                - center
            )
            adj = np.clip(residual, -q * 0.5, q * 0.5)
            result.append(np.mean((residual - adj) ** 2))
            b = image(center + adj)
        # Larger grids can fit the quantization noise. Normalize the
        # residual by the remaining fraction of degrees of freedom, add a
        # small noise floor, and penalize the number of native pixels.
        fraction = w * h / (W * H)
        return (result[-1] + 0.0002) * fraction**3 / (1 - fraction)

    return min((loss(*c), c) for c in candidates)


def estimate(path):
    im = Image.open(path)
    # Penalized generalized cross-validation for fitting each resize grid.
    signal = np.asarray(im, float)

    def fit(b, low, high, kernel):
        m = b.shape[1]

        def loss(n):
            residual = b - b @ basis(n, m, kernel) @ inverse(n, m, kernel)
            return np.sum(residual**2) / (m - n) ** 2.5

        ranked = sorted(
            (loss(n) * m**1.35 / b.shape[0], n) for n in range(low, high + 1)
        )
        return ranked[0][0], ranked

    filters = [(k, i) for k in ("bilinear", "bicubic", "lanczos") for i in range(5)]

    def axis(image, low, high):
        return sorted(
            (err, n, k) for k in filters for err, n in fit(image, low, high, k)[1]
        )

    widths = axis(signal, 16, 64)
    heights = axis(signal.T, 32, 72)

    def candidates(top, ratio):
        x = [(n, k) for c, n, k in widths[:top] if c <= ratio * widths[0][0]]
        y = [(n, k) for c, n, k in heights[:top] if c <= ratio * heights[0][0]]
        return [(w, h, k, l) for w, k in x for h, l in y]

    residual, selected = identify(im, candidates(10, 2))
    if residual > 0.00025 or selected[0] == 64 or selected[1] == 72:
        _, selected = identify(im, candidates(20, 4))
    w, h, k, l = selected
    _, selected = identify(
        im,
        [
            (w, h, a, b)
            for a in filters
            for b in filters
            if a[1] == k[1] and b[1] == l[1]
        ],
    )
    im.close()
    return selected


def extract_masks(image, sigma=1.0, threshold=32):
    h, w = image.shape
    weights = np.maximum(-20.0, 2.8 - 0.5 * ((image - 90.0) / sigma) ** 2)
    boxes = []
    mask = np.zeros((h, w), bool)
    tops, bottoms = np.triu_indices(h)
    for _ in range(3):
        cumulative = np.vstack([np.zeros((1, w)), weights.cumsum(axis=0)])
        strips = cumulative[bottoms + 1] - cumulative[tops]
        sums = np.column_stack([np.zeros(len(tops)), strips.cumsum(axis=1)])
        scores = sums - np.minimum.accumulate(sums, axis=1)
        i, r = np.unravel_index(scores.argmax(), scores.shape)
        if scores[i, r] < threshold:
            break
        l = sums[i, :r].argmin()
        mask[tops[i] : bottoms[i] + 1, l:r] = True
        boxes.append([int(l), int(tops[i]), int(r), int(bottoms[i] + 1)])
        weights[mask] = 0
    return boxes


def rebuild(data, folder):
    pool = [
        p
        for f in (data["anchors"] | data["snapshots"]).values()
        for p in f["proposals"]
    ] + data["unplaced"]
    thumbs = [folder / q["crop"] for q in pool]
    dimensions = [estimate(a) for a in thumbs]
    native = {q["crop"]: a[:2] for q, a in zip(pool, dimensions)}
    kernels = {q["crop"]: a[2:] for q, a in zip(pool, dimensions)}
    sizes = {
        q["label"]: a[:2] for q, a in zip(pool, dimensions) if q["location_xy"] is None
    }
    frames = data["anchors"] | data["snapshots"]
    proposals = [p for f in frames.values() for p in f["proposals"]] + data["unplaced"]
    owner = {p["crop"]: k for k, f in frames.items() for p in f["proposals"]}
    origins, offsets = {}, {}
    graph = defaultdict(list)
    from scipy.fft import irfft2, next_fast_len, rfft2

    items = []
    for p in proposals:
        key = p["crop"]
        with Image.open(folder / key) as im:
            pixels = np.asarray(im.convert("RGB"), dtype=np.float32)
        if key in native:
            w, h = native[key]
            H, W = pixels.shape[:2]
            pixels = np.stack(
                [
                    inverse(h, H, kernels[key][1])
                    @ ch
                    @ inverse(w, W, kernels[key][0]).T
                    for ch in pixels.transpose(2, 0, 1)
                ],
                axis=-1,
            )
            pixels = pixels.clip(0, 255).astype(np.float32)
        h, w = pixels.shape[:2]
        offsets[key] = np.array([w / 2, h * 11 / 15])
        if p["location_xy"] is not None:
            origins[key] = np.asarray(p["location_xy"]) - offsets[key]
        items.append((key, pixels))

    # Cross-correlate across all possible overlaps. Each shift compares
    # the energy of the RGB difference to local contrast in the overlap.
    H, W = (next_fast_len(2 * max(p.shape[i] for _, p in items)) for i in (0, 1))
    spectra = []
    for key, image in items:
        h, w = image.shape[:2]

        def spectrum(image):
            rgb = image.transpose(2, 0, 1) - 127
            value = np.concatenate(
                (
                    np.ones((1, h, w), np.float32),
                    rgb,
                    (rgb**2).sum(axis=0, keepdims=True),
                )
            )
            return rfft2(value, s=(H, W))

        base = spectrum(image)
        if key not in origins:
            for flip, spec in enumerate((base, spectrum(image[:, ::-1]))):
                for other, ht, wt, old in spectra:
                    # Translation from the other image to this one.
                    cross = old * spec.conj()
                    coeff = np.stack(
                        [
                            old[4] * spec[0].conj() + old[0] * spec[4].conj(),
                            cross[1] + cross[2] + cross[3],
                            *(
                                old[j] * spec[0].conj() + old[0] * spec[j].conj()
                                for j in (1, 2, 3)
                            ),
                        ]
                    )
                    power, dot, r, g, b = irfft2(coeff, s=(H, W))
                    x = np.arange(-w + 5, wt - 4)
                    y = np.arange(-h + 5, ht - 4)
                    area = (np.minimum(y + h, ht) - np.maximum(y, 0))[:, None] * (
                        np.minimum(x + w, wt) - np.maximum(x, 0)
                    )
                    err = np.maximum(power - 2 * dot, 0)
                    ix = np.ix_(y, x)
                    variance = power[ix] - (r * r + g * g + b * b)[ix] / (2 * area)
                    ratio = variance / (err[ix] + area * 12)
                    score = np.where(area >= 100, ratio * np.sqrt(area), 0)
                    v, u = np.unravel_index(score.argmax(), score.shape)
                    strength = score[v, u]
                    if strength > 3:
                        delta = np.array([x[u], y[v]])
                        graph[other].append((strength, key, delta, flip, False))
                        graph[key].append((strength, other, -delta, flip, True))
        spectra.append((key, h, w, base))
    parity = {k: 0 for k in origins}

    def edge(k, l, delta, flip, reverse):
        # Convert relative reflection and translation into frame coordinates.
        dx, dy = delta
        w1, w2 = native.get(k, (0,))[0], native.get(l, (0,))[0]
        if reverse and flip:
            dx = w1 - w2 - dx
        if parity[k]:
            dx = w1 - w2 - dx
        return origins[k] + [dx, dy], parity[k] ^ flip

    roots = {k: k for k in origins}
    while len(origins) < len(proposals):
        frontier = [
            (count, l, k, d, f, rev)
            for k in origins
            for count, l, d, f, rev in graph[k]
            if l not in origins
        ]
        if not frontier:
            raise ValueError("Disconnected crop")
        _, label, parent, d, f, rev = max(frontier, key=lambda r: r[0])
        origins[label], parity[label] = edge(parent, label, d, f, rev)
        owner[label] = owner[parent]
        roots[label] = roots[parent]
    for p in proposals:
        if p["location_xy"] is None:
            key = p["crop"]
            p["location_xy"] = (origins[key] + offsets[key]).tolist()
            frames[owner[key]]["proposals"].append(p)
    names = {p["crop"]: p["label"] for p in proposals}
    return (
        kernels,
        native,
        sizes,
        {names[k]: p for k, p in parity.items()},
        {
            names[k]: (
                owner[k],
                names[a],
                *np.rint(origins[k] - origins[a]).astype(int).tolist(),
            )
            for k, a in roots.items()
            if a != k
        },
    )


def features(folder, frame, sizes, kernels):
    items = frame["proposals"]
    return (
        [p["label"] for p in items],
        np.array([p["location_xy"] for p in items]),
        np.stack(
            [appearance(folder / p["crop"], p["label"], sizes, kernels) for p in items]
        ),
    )


def distances(a, b):
    return ((a[:, None] - b[None, :]) ** 2).sum(axis=-1)


def register(data, frames, offsets, weight, alpha):
    variants = {}
    for frame, (ids, xy, a) in frames.items():
        for s in [1] if frame.startswith("clip") else [1, 2, 3, 4]:
            pts = xy.copy()
            if s != 1:
                for i, k in enumerate(ids):
                    ref = offsets[k][1] if k in offsets else k
                    if s in (2, 4):
                        pts[i, 0] -= 2 * xy[ids.index(ref), 0]
                    if s in (3, 4):
                        pts[i, 1] -= 2 * xy[ids.index(ref), 1]
            pts[:, 0] -= alpha * pts[:, 0].mean()
            variants[frame, s] = ids, pts, a
    costs = {}
    for (u, i), (_, x, a) in variants.items():
        for (v, j), (_, y, b) in variants.items():
            if u == v or len(x) != len(y) or v.startswith("clip"):
                continue
            cost = distances(x, y) + weight * distances(a, b)
            costs[u, i, v, j] = cost[linear_sum_assignment(cost)].sum()

    @lru_cache(None)
    def path(order):
        if len(order) == 1:
            return {1: (0, ())}
        last = path(order[:-1])
        return {
            j: min(
                (cost + costs[order[-2], i, order[-1], j], signs + (j,))
                for i, (cost, signs) in last.items()
            )
            for j in (1, 2, 3, 4)
        }

    @lru_cache(None)
    def best(anchor, group):
        return min(
            (cost, order, signs)
            for order in permutations(group)
            for cost, signs in path((anchor,) + order).values()
        )

    @lru_cache(None)
    def partition(anchors, pool):
        if not pool:
            return 0, ()
        choices = []
        for group in combinations(pool, 4):
            score, order, signs = best(anchors[0], group)
            cost, rest = partition(
                anchors[1:], tuple(k for k in pool if k not in group)
            )
            choices.append((score + cost, ((order, signs),) + rest))
        return min(choices)

    assignment, reflections = {}, {}
    for n in (9, 10):
        anchors = tuple(k for k in data["anchors"] if len(frames[k][0]) == n)
        pool = tuple(k for k in data["snapshots"] if len(frames[k][0]) == n)
        for k, (order, signs) in zip(anchors, partition(anchors, pool)[1]):
            assignment[k] = order
            frames[k] = variants[k, 1]
            for name, s in zip(order, signs):
                frames[name] = variants[name, s]
                reflections[name] = s - 1
    return assignment, reflections


def ncc(a, b):
    b = b - b.mean()
    b = b / np.linalg.norm(b)
    ones = np.ones(b.shape)
    mean = correlate(a, ones, mode="valid")
    s2 = correlate(a * a, ones, mode="valid") - mean**2 / b.size
    return np.max(correlate(a, b, mode="valid") / np.sqrt(np.maximum(1.0e-7, s2)))


def link_last(folder, data, identities, order, native, kernels, diagnostics=None):
    # Track profiles already use clip_01 labels except in the last excerpt.
    # Register a visible high-contrast jersey number from the third clip
    # against all 50 crops in the last excerpt, in both orientations.
    collections = [{}, {}]
    frames = data["anchors"] | data["snapshots"]
    for clip, seq in sorted(order.items()):
        group = collections[int(clip == "clip_05")]
        for name in [clip, *seq.values()]:
            for p in frames[name]["proposals"]:
                key = identities[name][p["label"]]
                group.setdefault(key, []).append(p["crop"])
    prior, final = collections
    template = "U8fddd92df6.jpg"
    owner = next(key for key, images in prior.items() if template in images)
    patch = np.array(Image.open(folder / template), float)[:20, 35:67]

    def similarity(filename):
        with Image.open(folder / filename) as image:
            return max(
                ncc(np.array(image.resize((w, h)), float)[:36], target)
                for w in (72, 80, 96)
                for h in (78, 96, 112)
                for target in (patch, patch[:, ::-1])
            )

    paired = max(final, key=lambda k: max(map(similarity, final[k])))

    def profile(images):
        out = []
        for name in images[-5:]:
            a = np.array(
                neutral(folder / name, native, kernels).resize((24, 48)), float
            )
            a = np.clip((a - 30) / (0.75 * 255), 0, 1)
            bands = np.split(a[:, 5:-5], 4)
            hist = [
                np.bincount(np.minimum((b * 16).astype(int), 15).ravel(), minlength=16)
                / b.size
                for b in bands
            ]
            out.append(np.sqrt(np.concatenate(hist)))
        return np.mean(out, axis=0)

    if diagnostics is not None:
        left, right = list(prior), list(final)
        cost = distances(
            np.stack([profile(prior[k]) for k in left]),
            np.stack([profile(final[k]) for k in right]),
        )
        rows, cols = linear_sum_assignment(cost)
        diagnostics["profiles"] = {right[j]: left[i] for i, j in zip(rows, cols)}
        for margin in (0, 2, 4):
            patch = np.array(Image.open(folder / template), float)[
                : 20 + margin, 35 - margin : 67 + margin
            ]
            scores = sorted(
                ((float(similarity(f)), f) for k in final for f in final[k]),
                reverse=True,
            )
            diagnostics[margin] = scores[:2]
    early = [k for k in prior if k != owner]
    late = [k for k in final if k != paired]
    costs = distances(
        np.stack([profile(prior[k]) for k in early]),
        np.stack([profile(final[k]) for k in late]),
    )
    rows, cols = linear_sum_assignment(costs)
    result = {late[j]: early[i] for i, j in zip(rows, cols)}
    result[paired] = owner
    return result


def owner_scores(redactions, native, offsets):
    import numpy as np

    a = {}

    def rooted(k):
        if k not in offsets:
            return k, 0, 0
        frame, root, dx, dy = offsets[k]
        return frame + ("_0" if frame.startswith("clip") else "") + "_" + root, dx, dy

    for crop, rects in redactions.items():
        k = crop[:-4]
        root, x, y = rooted(k)
        a[k] = set()
        for left, top, right, bottom in rects:
            if (right - left) * (bottom - top) <= 8:
                continue
            T = np.array([left, top, right, bottom])
            w0, h0 = native[crop]
            candidates = []
            for other, (w, h) in native.items():
                if other == crop:
                    continue
                r, u, v = rooted(other[:-4])
                if root != r:
                    continue
                est = np.clip(
                    [u - x + 0.2 * w, v - y - h / 3, u - x + 0.8 * w, v - y - 0.04 * h],
                    0,
                    [w0, h0, w0, h0],
                )
                candidates.append((np.abs(est - T).max(), other[:-4]))
            err, key = min(candidates, default=(10, None))
            a[k].add(key if err < 2 else "*")
    return a


import base64


def blocks(raw):
    # Grayscale JPEG, single baseline scan, no restarts.
    pos = 2
    table = {}
    while raw[pos : pos + 2] != b"\xff\xda":
        marker = raw[pos + 1]
        n = int.from_bytes(raw[pos + 2 : pos + 4], "big")
        data = raw[pos + 4 : pos + 2 + n]
        pos += n + 2
        if marker == 196:
            code = 0
            t = table[data[0]] = {}
            ix = 17
            for size, cnt in enumerate(data[1:17], 1):
                for _ in range(cnt):
                    t[size, code] = data[ix]
                    code += 1
                    ix += 1
                code *= 2
    pos += 2 + int.from_bytes(raw[pos + 2 : pos + 4], "big")
    bits = "".join(f"{x:08b}" for x in raw[pos:-2].replace(b"\xff\x00", b"\xff"))
    at = 0

    def symbol(t):
        nonlocal at
        code = 0
        for size in range(1, 17):
            code = 2 * code + int(bits[at])
            at += 1
            if (size, code) in t:
                return t[size, code]
        raise ValueError("Huffman code")

    def value(n):
        nonlocal at
        if not n:
            return 0
        v = int(bits[at : at + n], 2)
        at += n
        return v if v >= 1 << (n - 1) else v - (1 << n) + 1

    # tie breaker is vertical position along each diagonal
    zz = sorted(
        range(64),
        key=lambda v: (v // 8 + v % 8, v // 8 if (v // 8 + v % 8) % 2 else -(v // 8)),
    )
    dc = 0
    out = np.zeros((130, 64))
    for row in out:
        dc += value(symbol(table[0]))
        row[0] = dc
        i = 1
        while i < 64:
            v = symbol(table[16])
            if not v:
                break
            if v == 240:
                i += 16
                continue
            i += v >> 4
            row[zz[i]] = value(v & 15)
            i += 1
    return out.reshape(13, 10, 8, 8).transpose(0, 2, 1, 3)


def groups(views):
    out = {}
    for k, (root, x, y, t, z, *_) in views.items():
        out.setdefault(root, []).append(k)
    for keys in out.values():
        if len(keys) < 2:
            continue
        l = min(views[k][1] for k in keys)
        u = min(views[k][2] for k in keys)
        rgt = max(views[k][1] + views[k][3].shape[1] for k in keys)
        bot = max(views[k][2] + views[k][3].shape[0] for k in keys)
        windows = {}
        for k in keys:
            _, x, y, t, z, *_ = views[k]
            windows[k] = np.s_[y - u : y - u + t.shape[0], x - l : x - l + t.shape[1]]
        yield (bot - u, rgt - l), windows


def fuse(views, windows, estimate, coeff, steps=20, reg=0.16):
    S = np.zeros_like(estimate)
    targets = []

    def freq(b):
        return dctn(
            np.pad(b, ((0, 7), (0, 1)), mode="edge").reshape(13, 8, 10, 8),
            axes=(1, 3),
            norm="ortho",
        )

    def spatial(d):
        return idctn(d, axes=(1, 3), norm="ortho").reshape(104, 80)[:97, :79]

    for k, ij in windows.items():
        root, x, y, t, z, Y, X, b, q, inv = views[k]
        obs = coeff[k] * q
        targets.append((ij, z, Y, X, b, q, obs))
        S[ij] += (Y.T @ Y).diagonal()[:, None] * (X.T @ X).diagonal()[None, :] * (~z)
    a = estimate.copy()
    lr = 0.12 / np.maximum(S, 0.25)
    # acceleration
    prev = a
    for i in range(steps):
        grad = 0 * a
        for ij, z, Y, X, b, q, obs in targets:
            pred = Y @ np.where(z, 80, a[ij]) @ X.T
            diff = freq(0.75 * pred - 98) - obs
            residual = diff
            e = spatial(residual * (1 + reg) / (reg + (q * 0.25) ** 2)) / 0.75
            grad[ij] += (Y.T @ e @ X) * (~z)
        new = a - grad * lr
        a = new + 0.5 * (new - prev)
        prev = new
    return prev


# Approximate source luma quantization steps. The original video
# stills have a different block grid from the thumbnail JPEGs.
Q = np.array(
    [
        [8, 4, 4, 5, 6, 6, 7, 8],
        [4, 4, 5, 6, 6, 7, 8, 9],
        [4, 5, 6, 6, 7, 8, 8, 9],
        [5, 5, 6, 6, 7, 8, 9, 10],
        [5, 6, 6, 7, 8, 8, 10, 12],
        [6, 6, 7, 8, 8, 10, 12, 14],
        [6, 6, 7, 8, 9, 11, 14, 17],
        [6, 7, 8, 9, 11, 14, 17, 20],
    ]
)


def grid_score(a, valid):
    tiles = np.lib.stride_tricks.sliding_window_view(a - 128, (8, 8))
    mask = np.lib.stride_tricks.sliding_window_view(valid, (8, 8)).all(axis=(-1, -2))
    f = dctn(tiles, axes=(-1, -2), norm="ortho")
    quality = np.cos(f * 2 * np.pi / Q).mean(axis=(-1, -2))
    quality = np.where(mask, quality, 0)
    i, j = np.indices(mask.shape)
    cnt = np.bincount((i % 8 * 8 + j % 8).ravel(), weights=mask.ravel(), minlength=64)
    scores = np.bincount(
        (i % 8 * 8 + j % 8).ravel(), weights=quality.ravel(), minlength=64
    )
    return scores / (cnt + 0.3)


def smooth(a, valid, gx, gy, frac=0.66):
    out = a.copy()
    for y in range(gy, a.shape[0] - 7, 8):
        for x in range(gx, a.shape[1] - 7, 8):
            if not valid[y : y + 8, x : x + 8].all():
                continue
            t = a[y : y + 8, x : x + 8]
            c = dctn(t - 128, norm="ortho")
            dif = c - np.rint(c / Q) * Q
            out[y : y + 8, x : x + 8] -= frac * idctn(dif, norm="ortho")
    return out


# Combine a rounded-source prior with the estimates obtained from
# independent thumbnail measurements. Keep a broad tail for clipping.
def bayes(z, t, noise=0.55, src=0.03, tail=0.04):
    from scipy.special import ndtr

    a = 0
    s = 0
    for v in range(-5, 6):
        y = t.round() + v
        base = ndtr((y - t + 0.5) / src) - ndtr((y - t - 0.5) / src)
        w = (base + tail * np.exp(-abs(y - t))) * np.exp(-0.5 * ((y - z) / noise) ** 2)
        a += w * y
        s += w
    return np.where(z == t, z, a / s.clip(1e-12))


def radiance(folder, overlaps, positioned_sizes, redactions):
    views = {}
    coefficients = {}
    for p in folder.glob("*.jpg"):
        k = p.stem
        if k in overlaps:
            a = overlaps[k]
            root = (
                a["frame"]
                + ("_0" if a["frame"].startswith("clip") else "")
                + "_"
                + a["root"]
            )
            x, y = a["dx"], a["dy"]
        else:
            root, x, y, a = k, 0, 0, positioned_sizes[p.name]
        w, h = a["width"], a["height"]
        Y = basis(h, 97, (a["kernel_y"], a["phase_y"]))
        X = basis(w, 79, (a["kernel_x"], a["phase_x"]))
        if a.get("mirrored"):
            X = X[:, ::-1].copy()
        coefficients[k] = blocks(p.read_bytes())
        with Image.open(p) as im:
            b = (np.array(im, float) - 30) / 0.75
            q = np.array(im.quantization[0], float).reshape(1, 8, 1, 8)
        inv = np.linalg.pinv(Y) @ b @ np.linalg.pinv(X).T
        z = np.zeros((h, w), bool)
        for l, u, rgt, v in redactions[p.name]:
            z[u:v, l:rgt] = True
        views[k] = (root, x, y, inv, z, Y, X, b, q, inv)
    result = {}
    for shape, windows in groups(views):
        count = np.zeros(shape)
        total = np.zeros(shape)
        for k, ij in windows.items():
            z = views[k][4]
            count[ij] += ~z
            total[ij] += views[k][-1] * (~z)
        initial = total / count.clip(1)
        estimate = fuse(views, windows, initial, coefficients)
        y, x = divmod(int(grid_score(estimate, count > 0).argmax()), 8)
        target = smooth(estimate, count > 0, x, y, frac=1)
        restored = bayes(estimate, target)
        for k, ij in windows.items():
            if k not in overlaps:
                continue
            values = np.rint(256 * restored[ij].clip(0, 255)).astype("<u2")
            result[k] = base64.b64encode(values.tobytes()).decode("ascii")
    return result


def solve(folder, weight=5000, diagnostics=None):
    data = json.loads((folder / "proposals.json").read_text())
    kernels, native, sizes, parity, offsets = rebuild(data, folder)
    frames = {
        k: features(folder, f, native, kernels)
        for k, f in (data["anchors"] | data["snapshots"]).items()
    }
    if diagnostics is not None:
        diagnostics["paths"] = {
            w: register(data, frames.copy(), offsets, w, 1)
            for w in (0, 6000, 8000, 9000, 10000)
        }
    paths, reflections = register(data, frames, offsets, 9000, 1)
    answers = {}
    for clip, order in paths.items():
        labels, previous, initial = frames[clip]
        older, profile = previous, initial
        answers[clip] = {}
        for step, name in enumerate(order, 1):
            ids, xy, desc = frames[name]
            predicted = previous + 0.45 * (previous - older)
            visual = 0.8 * distances(profile, desc) + 0.2 * distances(initial, desc)
            _, cols = linear_sum_assignment(distances(predicted, xy) + weight * visual)
            answers[clip][f"frame_{step}"] = {
                "snapshot": name,
                "players": {k: ids[i] for k, i in zip(labels, cols)},
            }
            older, previous = previous, xy[cols]
            profile = 0.65 * profile + 0.35 * desc[cols]
    # Join the first four excerpts over short gaps by a one-to-one assignment
    # of motion-extrapolated endpoints and mean track appearance.
    roster = {}
    last = None
    for clip in ("clip_01", "clip_02", "clip_03", "clip_04"):
        keys, x, h = frames[clip]
        path, profiles = [x], [h]
        for result in answers[clip].values():
            ids, xy, desc = frames[result["snapshot"]]
            indices = [ids.index(result["players"][k]) for k in keys]
            path.append(xy[indices])
            profiles.append(desc[indices])
        profile = np.mean(profiles, axis=0)
        if last is None:
            labels = list(keys)
        else:
            p, appearance = last
            u = p[-1] + 0.25 * (p[-1] - p[-2])
            v = path[0] - 0.25 * (path[1] - path[0])
            cost = distances(u, v) + weight * distances(appearance, profile)
            i, j = linear_sum_assignment(cost)
            roster[clip] = {keys[y]: labels[x] for x, y in zip(i, j)}
            labels = [roster[clip][k] for k in keys]
        last = path, profile
    order = {}
    identities = {}
    for clip, results in answers.items():
        order[clip] = {k: r["snapshot"] for k, r in results.items()}
        identities[clip] = {k: roster.get(clip, {}).get(k, k) for k in frames[clip][0]}
        for result in results.values():
            identities[result["snapshot"]] = {
                v: identities[clip][k] for k, v in result["players"].items()
            }
    final_lineup = link_last(
        folder, data, identities, order, native, kernels, diagnostics
    )
    for frame in ["clip_05", *order["clip_05"].values()]:
        identities[frame] = {k: final_lineup[v] for k, v in identities[frame].items()}
    overlaps = {}
    for key, (frame, root, dx, dy) in offsets.items():
        overlaps[key] = dict(
            kernel_x=kernels[key + ".jpg"][0][0],
            phase_x=kernels[key + ".jpg"][0][1],
            kernel_y=kernels[key + ".jpg"][1][0],
            phase_y=kernels[key + ".jpg"][1][1],
            mirrored=parity[key],
            frame=frame,
            root=root,
            player=identities[frame][key],
            partner=identities[frame][root],
            dx=dx,
            dy=dy,
            width=sizes[key][0],
            height=sizes[key][1],
        )
    placed = {
        name: {
            "width": w,
            "height": h,
            "kernel_x": kernels[name][0][0],
            "phase_x": kernels[name][0][1],
            "kernel_y": kernels[name][1][0],
            "phase_y": kernels[name][1][1],
        }
        for name, (w, h) in native.items()
        if not name.startswith("U")
    }
    redactions = {}
    for key, (w, h) in native.items():
        with Image.open(folder / key) as im:
            raw = np.asarray(im, float)
        kx, ky = kernels[key]
        pixels = inverse(h, raw.shape[0], ky) @ raw @ inverse(w, raw.shape[1], kx).T
        if parity.get(key[:-4], 0):
            pixels = pixels[:, ::-1]
        redactions[key] = extract_masks(pixels)
    players = {"*": "outside"}
    for k, f in (data["anchors"] | data["snapshots"]).items():
        for item in f["proposals"]:
            players[item["crop"][:-4]] = identities[k][item["label"]]
    links = owner_scores(redactions, native, offsets)
    mask_owners = {
        k + ".jpg": sorted({players[label] for label in values})
        for k, values in links.items()
    }
    intensities = radiance(folder, overlaps, placed, redactions)
    return {
        "radiance": intensities,
        "mask_owners": mask_owners,
        "redactions": redactions,
        "reflections": reflections,
        "order": order,
        "overlaps": overlaps,
        "positioned_sizes": placed,
        "final_lineup": final_lineup,
    }


if __name__ == "__main__":
    result = solve(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2) + "\n")
