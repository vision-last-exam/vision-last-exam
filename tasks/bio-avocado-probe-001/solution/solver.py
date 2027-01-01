"""Recover an internal straight probe span directly from the 24 radiographs."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial.distance import cdist

PITCH = .228093852
ANGLES = range(0, 360, 15)
SHAPE = (380, 478, 478)
GRID = tuple(np.arange(n) for n in SHAPE)  # z up, y and x in detector order
RADIUS = 1 / PITCH
UNCERTAINTY = .60 / PITCH


def photographs(root):
    a = np.stack([cv.imread(str(root / f"xray_{k:03}.png"), -1) for k in ANGLES])
    return a.astype("f") / 40000 - .1


def reconstruct(a, blur=1.65, cone=True, grid=GRID):
    """Band-limited ramp and circular cone-beam backprojection, in native voxel units."""
    f = 3669.786
    freq = np.fft.rfftfreq(1024)
    filt = freq * np.exp(-.5 * (2*np.pi*blur*freq)**2)
    rows = np.fft.irfft(np.fft.rfft(a, 1024, axis=-1)*filt, 1024, axis=-1)
    rows = rows[:, :, :a.shape[2]].astype("f")
    z, y, x = grid
    xy = np.stack(np.meshgrid(x - 238.5, y - 238.5), 0).reshape(2, -1).astype("f")
    v = np.zeros((len(z), len(y), len(x)), "f")
    for image, theta in zip(rows, np.deg2rad(list(ANGLES))):
        c, s = np.cos(theta), np.sin(theta)
        transform = np.array([[c, s], [-s, c]], "f")
        u, w = (transform @ xy).reshape(2, len(y), len(x))
        m = f / (f + w) if cone else np.ones_like(w)
        col = np.tile((u*m + 238.).astype("f"), (24, 1))
        for i in range(0, len(z), 24):
            slab = z[i:i+24]
            yn = np.float32(189.5 - slab)[:, None, None]
            row = (yn*m + 189.5).reshape(-1, len(x)).astype("f")
            back = cv.remap(image, col[:len(row)], row, cv.INTER_LINEAR,
                            borderMode=cv.BORDER_REPLICATE)
            v[i:i+24] += back.reshape(len(slab), *u.shape) * m*m
    return v*np.pi/len(rows)


def envelope(v, step=1):
    """Use the curved rind to discard exterior air and the holder."""
    vol = ndi.gaussian_filter(v, np.array([1.30, 1.28, 1.28]) / step)
    solid = ndi.binary_closing(vol > .0038, iterations=4//step)
    hull = np.zeros_like(solid, dtype=np.uint8)
    for section, mask in zip(solid, hull):
        contours, _ = cv.findContours(section.astype("u1"), cv.RETR_EXTERNAL,
                                      cv.CHAIN_APPROX_SIMPLE)
        if contours:
            rim = max(contours, key=cv.contourArea)
            if cv.contourArea(rim) > 400/step**2:
                cv.fillConvexPoly(mask, cv.convexHull(rim), 1)
    width = 1 + 12//step
    kernel = np.ones((width, width), "u1")
    inside = np.stack([cv.erode(s, kernel) for s in hull])
    return vol, inside.astype(bool)


def centre_distances(vol, inside, boundary=.005):
    """Work component by component to bound EDT memory on the native lattice."""
    air = inside & (vol < boundary)
    lab, _ = ndi.label(air, np.ones((3, 3, 3), bool))
    result = np.zeros(air.shape, "f")
    for k, box in enumerate(ndi.find_objects(lab), 1):
        # Even a single valid centre requires >=9 samples along each axis.
        if min(s.stop - s.start for s in box) < 9:
            continue
        part = lab[box] == k
        edt = ndi.distance_transform_edt(np.pad(part, 1))[1:-1, 1:-1, 1:-1]
        result[box][part] = edt[part]
    return result


def straight(field, a, b, radius):
    """Early exit on bent pockets. Test dyadic midpoints before their neighbours."""
    keep = np.arange(len(a))
    for k in sorted(range(1, 512), key=lambda j: -(j & -j)):
        if not len(keep):
            break
        p = a[keep] + (b[keep]-a[keep]) * (k/512)
        clearance = ndi.map_coordinates(field, p.T, order=1)
        keep = keep[clearance >= radius]
    return keep


def groups(field, phase=None):
    # Reserve half a sample between an interior voxel and its first solid neighbour.
    valid = field >= RADIUS + .5
    lab, _ = ndi.label(valid, np.ones((3, 3, 3), bool))
    points = np.argwhere(valid).astype(int)
    if phase is not None:
        points = points[np.all(points % 2 == phase, axis=1)]
    ids = lab[tuple(points.T)]
    for k in np.argsort(-np.bincount(ids)):
        p = points[ids == k].astype(float)
        if len(p) > 1:
            # Establish a long feasible lower bound early.
            yield p[np.argsort(-np.sum((p - p.mean(0))**2, 1))]


def search(field, regions, minimum=None):
    """First pass finds a lower bound. Second pass collects the near-longest lines."""
    first = minimum is None
    best = 0. if first else minimum**2
    lines = []
    for points in regions:
        if np.sum(np.ptp(points, axis=0)**2) < best:
            continue
        low, high = points.min(0), points.max(0)
        for p in ((points[::21], points) if first else (points,)):
            bound = np.maximum(p-low, high-p)
            p = p[np.sum(bound**2, axis=1) >= best]
            for j in range(0, len(p), 96):
                x, y = p[j:j+96], p[j:]
                far = np.maximum(abs(x-y.max(0)), abs(x-y.min(0)))
                if np.sum(far**2, axis=1).max() < best:
                    continue
                d = cdist(x, y, "sqeuclidean")
                i, h = np.where(np.triu(d >= best, 1))
                for t in range(0, len(i), 50000):
                    u, w = i[t:t+50000], h[t:t+50000]
                    if first:
                        ok = d[u, w] > best
                        u, w = u[ok], w[ok]
                    if not len(u):
                        continue
                    keep = straight(field, x[u], y[w], RADIUS + .5)
                    if len(keep) and first:
                        best = d[u[keep], w[keep]].max()
                    elif len(keep):
                        lines.append(np.stack((x[u[keep]], y[w[keep]]), axis=1))
    if first:
        return np.sqrt(best)
    if not lines:
        raise ValueError("No internal line found")
    return np.concatenate(lines).astype(int)


def as_xyz(pair):
    xyz = pair[:, ::-1].copy()
    xyz[:, 2] = SHAPE[0] - 1 - xyz[:, 2]
    return xyz.tolist()


def fit(field, phase=None):
    # All endpoints are available in the submitted solution. Phase is for diagnostics.
    regions = list(groups(field, phase))
    longest = search(field, regions)
    if longest <= UNCERTAINTY:
        raise ValueError("No resolved probe span")
    pool = search(field, regions, longest - UNCERTAINTY)
    # Favour deep interior support when small edge shifts could reorder lengths.
    support = []
    for j in range(0, len(pool), 4096):
        block = pool[j:j+4096]
        axes = np.linspace(block[:, 0], block[:, 1], 513)
        d = ndi.map_coordinates(field, axes.T, order=1)
        support.extend(d.astype(float).mean(axis=1))
    lengths = np.linalg.norm(pool[:, 1] - pool[:, 0], axis=1)
    order = np.lexsort((*pool.reshape(len(pool), 6).T, lengths, support))
    choice = order[-1]
    return as_xyz(pool[choice]), {"near_longest": len(pool),
                                  "longest_mm": float(longest * PITCH),
                                  "mean_depth_mm": float((support[choice] - .5)*PITCH)}


def solve(root):
    cv.setNumThreads(1)
    vol, inside = envelope(reconstruct(photographs(root)))
    field = centre_distances(vol, inside)
    line, _ = fit(field)
    return {"probe": line}


if __name__ == "__main__":
    path = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (path / "answer.json").write_text(json.dumps(solve(path)) + "\n", encoding="utf-8")
