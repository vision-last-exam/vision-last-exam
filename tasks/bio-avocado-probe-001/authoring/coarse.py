"""Former two-step search for the review control. Sampling phase is (z up, y, x)."""
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial.distance import cdist

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
import solver as native

PITCH = native.PITCH
ANGLES = native.ANGLES
photographs = native.photographs
straight = native.straight
GRID = tuple(np.arange(k, n, 2) for k, n in zip((0, 1, 1), native.SHAPE))


def reconstruct(a, blur=1.65, cone=True):
    return native.reconstruct(a, blur, cone, GRID)


def envelope(v):
    return native.envelope(v, step=2)


def distance(vol, interior, boundary=.005):
    air = interior & (vol < boundary)
    # Each grid step spans two voxels. Allow a half step for the boundary.
    return 2*ndi.distance_transform_edt(air) - 1


def pair_search(field):
    radius = 1/PITCH
    components, _ = ndi.label(field >= radius, np.ones((3, 3, 3), bool))
    size = np.bincount(components.ravel())
    best = 0.
    pair = None
    for k in np.argsort(-size[1:]) + 1:
        if size[k] < 2:
            continue
        points = np.argwhere(components == k).astype(float)
        if np.linalg.norm(np.ptp(points, 0)) <= best:
            continue
        for start in range(0, len(points), 96):
            x, y = points[start:start+96], points[start:]
            d = cdist(x, y)
            i, j = np.where(np.triu(d > best, 1))
            for lo in range(0, len(i), 50000):
                a, b = i[lo:lo+50000], j[lo:lo+50000]
                use = d[a, b] > best
                a, b = a[use], b[use]
                keep = straight(field, x[a], y[b], radius)
                if len(keep):
                    pick = keep[np.argmax(d[a[keep], b[keep]])]
                    best = d[a[pick], b[pick]]
                    pair = np.stack((x[a[pick]], y[b[pick]]))
    if pair is None:
        raise ValueError("No internal segment recovered")
    return from_grid(pair)


def from_grid(pair):
    xyz = (pair[:, ::-1]*2 + [axis[0] for axis in GRID[::-1]]).astype(int)
    xyz[:, 2] = 379 - xyz[:, 2]
    return {"probe": xyz.tolist()}
