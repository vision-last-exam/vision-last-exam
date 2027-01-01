"""Reference using the expert's local annotations, without process IDs."""

import json
import os
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import label
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent


def profiles():
    # Number disconnected interiors independently on each plane.
    offset = 0
    for z in range(41):
        mask = cv2.imread(str(HERE / "interiors" / f"m{z:02}.png"), 0)
        local, count = label(mask)
        local[local > 0] += offset
        offset += count
        dist = cv2.distanceTransform(mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        yield local, dist >= 5


def overlaps(left, right):
    a, interior_a = left
    b, interior_b = right
    shared = interior_a & interior_b
    stride = int(b.max()) + 1
    pairs = np.unique(a[shared].astype(np.int64) * stride + b[shared])
    return set(zip((pairs // stride).tolist(), (pairs % stride).tolist()))


def trace(probes, barriers):
    endpoints = defaultdict(list)
    for i, (x, y, z) in enumerate(probes, 1):
        endpoints[z].append((x, y, i))
    blocked = defaultdict(list)
    for x, y, z in barriers:
        blocked[z + 1].append((x, y))

    nodes = {}
    edges = []
    previous = None
    for z, plane in enumerate(profiles()):
        ids, core = plane
        for x, y, i in endpoints[z]:
            if not core[y, x]:
                raise ValueError("probe outside an interior")
            nodes[i] = ids[y, x]
        if previous is not None:
            links = overlaps(previous, plane)
            # Projected overlap can also occur between different processes
            # on opposite sides of a tilted membrane.
            for x, y in blocked[z]:
                links.remove((previous[0][y, x], ids[y, x]))
            edges.extend(links)
        previous = plane

    size = int(ids.max()) + 1
    graph = coo_matrix((np.ones(len(edges)), tuple(zip(*edges))), shape=(size, size))
    _, components = connected_components(graph, directed=False)
    grouped = defaultdict(list)
    for probe, node in nodes.items():
        grouped[components[node]].append(probe)
    return sorted(sorted(group) for group in grouped.values())


def main():
    cv2.setNumThreads(1)
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    probes = json.loads((workspace / "probes.json").read_text())
    barriers = json.loads((HERE / "barriers.json").read_text())
    groups = trace(probes, barriers)
    (workspace / "answer.json").write_text(json.dumps({"groups": groups}) + "\n")


if __name__ == "__main__":
    main()
