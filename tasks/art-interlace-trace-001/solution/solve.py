"""Trace the public woodcut. No answer file or authored landmarks are used."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.sparse.csgraph import shortest_path
from scipy.spatial.distance import cdist
from skimage.morphology import skeletonize


def centerline(mask):
    # Round chips at the tips before thinning. Use the longest geodesic to
    # ignore short spurs left by fine parallel marks on the print.
    rounded = cv.GaussianBlur(mask.astype(np.float32), (11, 11), 2.0) > 0.32
    xy = np.argwhere(skeletonize(rounded))[:, ::-1]
    weights = cdist(xy, xy)
    weights[weights > 1.5] = 0
    d, prev = shortest_path(weights, return_predecessors=True)
    d[~np.isfinite(d)] = 0
    i, j = np.unravel_index(np.argmax(d), d.shape)
    path = [i]
    while path[-1] != j:
        path.append(prev[j, path[-1]])
    return xy[path]


def ridges(gray, threshold):
    n, labels, stats, _ = cv.connectedComponentsWithStats(np.uint8(gray >= threshold))
    height, width = gray.shape
    paths = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < 85 or not x or not y or x + w == width or y + h == height:
            continue
        p = centerline(labels == i)
        if len(p) > 40:
            paths.append(p)
    return paths


def endpoints(paths):
    return np.stack([pt for p in paths for pt in (p[0], p[-1])])


def bridges(paths):
    # Each gap must cross a continuous ridge. The ridge can be part of
    # the very same visible arc, as happens in the little return loops.
    ends = endpoints(paths)
    axes = np.stack([v for p in paths for v in (p[0] - p[10], p[-1] - p[-11])])
    axes = axes / np.linalg.norm(axes, axis=1)[:, None]
    for i, a in enumerate(ends):
        for j in range(i + 1, len(ends)):
            if i // 2 == j // 2:
                continue
            v = ends[j] - a
            length = np.linalg.norm(v)
            if not 5 <= length < 38:
                continue
            u = v / length
            alignment = min(axes[i] @ u, -axes[j] @ u)
            if alignment < 0.3:
                continue
            normal = np.array([-u[1], u[0]])
            for k, p in enumerate(paths):
                along = (p - a) @ u
                across = np.abs((p - a) @ normal)
                hit = (across < 0.8) & (along > 1) & (along < length - 1)
                if not hit.any():
                    continue
                cost = across + 0.03 * abs(along - length / 2)
                idx = np.argmin(np.where(hit, cost, np.inf))
                tangent = p[min(idx + 6, len(p) - 1)] - p[max(0, idx - 6)]
                if abs(tangent @ normal) >= 0.65 * np.linalg.norm(tangent):
                    yield i, j, k, idx, alignment


def covers(rows, n):
    # Require each endpoint once. Do not assume how many times an arc
    # passes over another strand. Enumerate all compatible covers.
    use = [{i, j} for i, j, *_ in rows]
    choices = {a: {r for r, ids in enumerate(use) if a in ids} for a in range(2 * n)}

    def search(todo, available, chosen):
        if not todo:
            yield [rows[r] for r in chosen]
            return
        options = min((choices[a] & available for a in todo), key=len)
        for r in options:
            conflicts = set.union(*(choices[a] for a in use[r]))
            yield from search(todo - use[r], available - conflicts, chosen + [r])

    yield from search(set(choices), set(range(len(rows))), [])


def trace(paths, cover, start=(105, 193), right=True):
    links = {}
    upper = [[] for _ in paths]
    centers = []
    for key, (i, j, k, idx, _) in enumerate(cover):
        links[i] = j, key
        links[j] = i, key
        centers.append(paths[k][idx])
        upper[k].append((idx, key))

    arc, pos = min(
        ((k, i) for k, p in enumerate(paths) for i in range(len(p))),
        key=lambda t: np.linalg.norm(paths[t[0]][t[1]] - start),
    )
    p = paths[arc]
    forward = (p[pos + 4, 0] > p[pos - 4, 0]) == right
    start_entry = 2 * arc + int(not forward)
    entry = start_entry
    seen = set()
    # Record each overpass in arclength order, then the underpass at
    # the gap. Defer the part of the starting arc behind the start.
    visits, deferred = [], []
    while entry // 2 not in seen:
        k = entry // 2
        reverse = bool(entry % 2)
        for idx, key in sorted(upper[k], reverse=reverse):
            if k == arc and ((idx < pos) != reverse):
                deferred.append(key)
            else:
                visits.append(key)
        seen.add(k)
        entry, under = links[entry ^ 1]
        visits.append(under)
    visits.extend(deferred)
    if entry != start_entry or len(seen) != len(paths):
        raise ValueError("No single closed traversal")
    if set(visits[::2]) != set(visits[1::2]) or len(set(visits[::2])) != len(paths):
        raise ValueError("Crossing parity mismatch")
    partners = [2 + 2 * visits[1::2].index(k) for k in visits[::2]]
    return partners, np.array([centers[k] for k in visits])


def solve(gray, threshold=115):
    paths = ridges(gray, threshold)
    if len(paths) != 36:
        raise ValueError("Fragmented or merged ridges")
    (cover,) = covers(list(bridges(paths)), len(paths))
    return trace(paths, cover)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    image = cv.imread(str(work / "detail.png"), cv.IMREAD_GRAYSCALE)
    partners, _ = solve(image)
    (work / "answer.json").write_text(json.dumps({"partners": partners}) + "\n")
