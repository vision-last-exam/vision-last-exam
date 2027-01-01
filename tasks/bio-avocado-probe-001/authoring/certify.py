"""Find all exact maximum-length feasible spans on the full reference grid."""
from pathlib import Path
import json

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial.distance import cdist

PITCH = .228093852
RADIUS = 1 / PITCH
STEPS = [j/512 for j in sorted(range(1, 512), key=lambda j: -(j & -j))]


def survivors(field, a, b):
    keep = np.arange(len(a))
    for f in STEPS:
        if not len(keep):
            break
        pos = a[keep] + (b[keep]-a[keep])*f
        z = ndi.map_coordinates(field, pos.T, order=1, output=np.float64)
        keep = keep[z >= RADIUS]
    return keep


def exhaustive(field):
    # Every sample with interpolated clearance >= R has a cell corner
    # with clearance >= R. Its whole cell lies in the R-sqrt(3) mask.
    region, _ = ndi.label(field >= RADIUS-np.sqrt(3.), np.ones((3, 3, 3), bool))
    points = np.argwhere(field >= RADIUS)
    labels = region[tuple(points.T)]
    print("eligible endpoints", len(points))
    best, pairs = 0, set()
    for k in np.argsort(-np.bincount(labels)):
        part = points[labels == k].astype(float)
        if len(part) < 2 or np.sum(np.ptp(part, axis=0)**2) < best:
            continue
        # A quick lower bound, then every unordered pair that can tie or beat it.
        for stride in (3, 1):
            z = part[np.all(part % stride == 0, axis=1)]
            for start in range(0, len(z), 128):
                u, w = z[start:start+128], z[start:]
                bound = np.maximum(abs(u-w.min(0)), abs(u-w.max(0)))
                if np.max(np.sum(bound**2, axis=1)) < best:
                    continue
                dist = cdist(u, w, "sqeuclidean")
                i, j = np.where(dist >= best)
                mask = i < j
                i, j = i[mask], j[mask]
                for lo in range(0, len(i), 100000):
                    a, b = i[lo:lo+100000], j[lo:lo+100000]
                    use = dist[a, b] >= best
                    a, b = a[use], b[use]
                    idx = survivors(field, u[a], w[b])
                    if not len(idx):
                        continue
                    d = dist[a[idx], b[idx]]
                    if d.max() > best:
                        best, pairs = int(d.max()), set()
                    for h in idx[d == best]:
                        pairs.add(tuple(u[a[h]].astype(int).tolist()+w[b[h]].astype(int).tolist()))
    return best, np.array(sorted(pairs)).reshape(-1, 2, 3)


if __name__ == "__main__":
    here = Path(__file__).resolve().parents[1] / "tests"
    with np.load(here / "clearance.npz") as atlas:
        pitch2 = atlas["d2"].astype(float)
        origin = atlas["origin_xyz"]
    optimum, hits = exhaustive(np.sqrt(pitch2))
    pairs = hits[:, :, ::-1]+origin
    print("squared length", optimum, "mm", np.sqrt(optimum)*PITCH, "pairs", pairs)
    gold = json.loads((here / "gt.json").read_text())["probe"]
    assert len(pairs) == 1 and sorted(pairs[0].tolist()) == sorted(gold)
