"""Record overlapping section profiles along a spanning route for each group."""

import argparse
from collections import defaultdict, deque
from pathlib import Path
import json
import cv2
import numpy as np
from scipy import ndimage as ndi
from rebuild import read_volume, clearance, interior


def route(labels, d2, probes, group):
    # Only one expert ID is kept. Every node is a connected planar core.
    boxes = ndi.find_objects(labels)
    out = {}
    for members in group:
        tips = [tuple(reversed(probes[i - 1])) for i in members]
        cell = int(labels[tips[0]])
        region = boxes[cell - 1]
        dz, dy, dx = [s.start for s in region]
        volume = labels[region] == cell
        assert all(labels[pt] == cell for pt in tips)
        ends = [(z - dz, y - dy, x - dx) for z, y, x in tips]
        depths = d2[region]
        max_radius = 5
        for r in range(5, 10):
            connected, _ = ndi.label(volume & (depths >= r * r))
            ids = {connected[pt] for pt in ends}
            if 0 in ids or len(ids) > 1:
                break
            max_radius = r
        profiles = []
        for plane in volume & (depths >= 25):
            a, _ = ndi.label(plane)
            profiles.append(a)
        adj = defaultdict(dict)
        for z, (p, q) in enumerate(zip(profiles, profiles[1:])):
            valid = (p > 0) & (q > 0)
            if not valid.any():
                continue
            iy, ix = np.nonzero(valid)
            score = np.minimum(depths[z][valid], depths[z + 1][valid])
            codes = p[valid].astype("int64") * (int(q.max()) + 1) + q[valid]
            for k in np.unique(codes):
                t = np.argmax(np.where(codes == k, score, -1))
                y, x = int(iy[t]), int(ix[t])
                a, b = (z, p[y, x]), (z + 1, q[y, x])
                assert a[1] > 0 and b[1] > 0 and score[t] >= 25
                adj[a][b] = adj[b][a] = (x + dx, y + dy, z + dz)
        nodes = [(z, profiles[z][y, x]) for z, y, x in ends]
        origin = nodes[0]
        todo = deque([origin])
        prev = {origin: None}
        while todo:
            node = todo.popleft()
            for near in adj[node]:
                if near not in prev:
                    prev[near] = node
                    todo.append(near)
        path = set()
        for node in nodes:
            assert node in prev
            while node != origin:
                path.add(adj[node][prev[node]])
                node = prev[node]
        out[min(members)] = {
            "members": sorted(members),
            "radius": max_radius,
            "crossings": sorted(path, key=lambda x: x[::-1]),
        }
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("archive", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    labels = list(read_volume(args.archive))[1]
    cv2.setNumThreads(1)
    d2 = np.stack([clearance(interior(plane)) for plane in labels])
    p = json.loads((root / "environment/assets/probes.json").read_text())
    groups = json.loads((root / "tests/gt.json").read_text())["groups"]
    result = route(labels, d2, p, groups)
    print("group counts in order for radii 5, 6, 7, 8 and 9")
    print([sum(v["radius"] >= r for v in result.values()) for r in range(5, 10)])
    print("crossings", sum(len(v["crossings"]) for v in result.values()))
    args.output.write_text(json.dumps(result, indent=None) + "\n")
