"""Extract each contact graph from the published, corrected tracking masks.

No model output, solver output, or intensity data is used in this step.
Indices are zero-based. Pixel coordinates are (column, row).
"""
from __future__ import annotations

import itertools
from collections import defaultdict

import numpy as np
from PIL import Image
from scipy.spatial import Delaunay


WHITE = 0xFFFFFF


def pair(a, b):
    return (a, b) if a < b else (b, a)


def read_mask(path):
    with Image.open(path) as image:
        if image.mode != "RGB":
            raise ValueError(f"Expected an RGB tracked mask, got {image.mode}")
        rgb = np.asarray(image, dtype=np.int64)
    return rgb @ np.array([65536, 256, 1], dtype=np.int64)


def process(path):
    labels = read_mask(path)
    height, width = labels.shape
    unique, inv, counts = np.unique(labels, return_inverse=True, return_counts=True)
    bg = int(unique[counts.argmax()])
    if bg == WHITE or counts.max() < labels.size // 5:
        raise ValueError(f"Unexpected background in {path.name}")
    row, col = np.indices(labels.shape)
    inv = inv.ravel()
    means = np.stack([np.bincount(inv, weights=v.ravel()) / counts
                      for v in (col, row)], axis=1)
    valid = (unique != WHITE) & (unique != bg)
    names = unique[valid].tolist()
    xy = dict(zip(names, means[valid]))
    areas = dict(zip(names, counts[valid].tolist()))
    seeds = {}
    # A centroid can fall on a wall in a strongly deformed cell.
    for k, v in xy.items():
        x, y = np.rint(v).astype(int)
        if labels[y, x] != k:
            ys, xs = np.nonzero(labels == k)
            j = np.argmin((xs - v[0]) ** 2 + (ys - v[1]) ** 2)
            x, y = xs[j], ys[j]
        seeds[k] = (int(x), int(y))

    # A contact requires a *separating* pixel between two distinct, non-wall
    # interiors in a row or column. Count a pixel only once per cell pair.
    supporting = defaultdict(set)
    pixel_index = row * width + col
    for z, idx in ((labels, pixel_index), (labels.T, pixel_index.T)):
        left, wall, right = z[:, :-2], z[:, 1:-1], z[:, 2:]
        hit = ((wall == WHITE) & (left != WHITE) & (right != WHITE)
               & (left != right) & (left != bg) & (right != bg))
        for a, b, u in zip(left[hit].tolist(), right[hit].tolist(),
                           idx[:, 1:-1][hit].tolist()):
            supporting[pair(a, b)].add(u)
    graph = {k: len(v) for k, v in supporting.items()}
    links = defaultdict(set)
    for a, b in graph:
        links[a].add(b)
        links[b].add(a)

    # Reject a cell if any interior pixel lies within two pixels of the
    # untracked background or of the frame boundary, including diagonals.
    from scipy.ndimage import maximum_filter
    fringe = maximum_filter(labels == bg, size=5, mode="constant", cval=1)
    boundary = set(np.unique(labels[fringe]).tolist())
    triangles = Delaunay(means[valid]).simplices.tolist()
    triangulation = {pair(names[a], names[b]) for tri in triangles
                     for a, b in itertools.combinations(tri, 2)}
    return xy, seeds, areas, graph, links, boundary, triangulation
