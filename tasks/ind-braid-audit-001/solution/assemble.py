"""Register the local field photographs by independently voting on overlaps."""

from collections import Counter

import cv2
import numpy as np

ROT = np.array(
    [[[1, 0], [0, 1]], [[0, 1], [-1, 0]], [[-1, 0], [0, -1]], [[0, -1], [1, 0]]]
)


def candidates(gray):
    sift = cv2.SIFT_create(nfeatures=670)
    data, descriptors = [], []
    for i, image in enumerate(gray):
        points, desc = sift.detectAndCompute(image, None)
        data.extend((i, *p.pt, p.angle) for p in points)
        descriptors.append(desc)
    desc = np.vstack(descriptors)
    index = cv2.flann_Index(desc, {"algorithm": 1, "trees": 4})
    nn, dist = index.knnSearch(desc, 3, params={"checks": 36})
    good = dist[:, 1] < 0.66 * dist[:, 2]
    data = np.array(data)
    a, b = data[good], data[nn[good, 1]]
    k = np.rint((b[:, 3] - a[:, 3]) / 90).astype(int) % 4
    center = (gray[0].shape[0] - 1) / 2
    shift = a[:, 1:3] - center - np.einsum("nij,nj->ni", ROT[k], b[:, 1:3] - center)
    buckets = {}
    for i, j, orientation, t in zip(a[:, 0].astype(int), b[:, 0].astype(int), k, shift):
        if i == j:
            continue
        if i > j:
            i, j, orientation = j, i, -orientation % 4
            t = -ROT[orientation] @ t
        buckets.setdefault((i, j, orientation), []).append(t)
    for key, offsets in buckets.items():
        if len(offsets) < 10:
            continue
        offsets = np.array(offsets)
        guess = Counter(map(tuple, np.rint(offsets).astype(int))).most_common(1)[0][0]
        votes = (np.max(np.abs(offsets - guess), axis=1) < 2).sum()
        if votes >= 10:
            yield *key, np.array(guess)


def refine(a, b, t):
    # Check the entire common field, allowing for the subpixel SIFT origins.
    h, w = a.shape
    best = (float("inf"), None)
    for x in range(t[0] - 2, t[0] + 3):
        for y in range(t[1] - 2, t[1] + 3):
            top, left = max(0, y), max(0, x)
            bottom, right = min(h, h + y), min(w, w + x)
            if bottom - top < 90 or right - left < 90:
                continue
            u = a[top:bottom:3, left:right:3]
            v = b[top - y : bottom - y : 3, left - x : right - x : 3]
            valid = (u > 17) & (v > 17)
            error = cv2.absdiff(u, v)[valid].mean()
            if error < best[0]:
                best = error, np.array([x, y])
    return best


def assemble(paths):
    cv2.setRNGSeed(1)
    photos = [cv2.imread(str(p)) for p in paths]
    gray = [img[:, :, 2] for img in photos]
    adj = [[] for _ in photos]
    residuals = []
    for i, j, k, guess in candidates(gray):
        err, t = refine(gray[i], np.rot90(gray[j], k), guess)
        if err < 8:
            adj[i].append((j, k, t))
            adj[j].append((i, -k % 4, -ROT[-k % 4] @ t))
            residuals.append(err)
    print("links", len(residuals), "worst mean residual", max(residuals))
    left = set(range(len(photos)))
    mosaics = []
    while left:
        seed = min(left)
        poses = {seed: (0, np.zeros(2, dtype=int))}
        stack = [seed]
        while stack:
            i = stack.pop()
            k, offset = poses[i]
            for j, r, delta in adj[i]:
                z, d = (k + r) % 4, offset + ROT[k] @ delta
                if j in poses:
                    assert poses[j][0] == z and np.array_equal(poses[j][1], d)
                else:
                    poses[j] = z, d
                    stack.append(j)
        assert len(poses) == 6, list(poses)
        left -= poses.keys()
        corners = np.array([d for k, d in poses.values()])
        low = corners.min(axis=0)
        n = gray[seed].shape[0]
        w, h = corners.max(axis=0) - low + n
        mosaic = np.zeros((h, w, 3), np.uint8)
        for i, (k, d) in poses.items():
            x, y = d - low
            old = mosaic[y : y + n, x : x + n]
            # Dark field stops and fixtures never cover all overlapping copies.
            np.maximum(old, np.rot90(photos[i], k), out=old)
        if h > w:
            mosaic = np.rot90(mosaic)
        mosaics.append(np.ascontiguousarray(mosaic))
    assert len(mosaics) == 27
    return mosaics
