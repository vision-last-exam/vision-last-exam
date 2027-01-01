import numpy as np, cv2
from scipy import ndimage as ndi

cv2.setNumThreads(1)
METHODS = ("dis", "disfast", "farneback", "fine", "wide")


def flow(a, b, method):
    if method in ("dis", "disfast"):
        d = cv2.DISOpticalFlow_create(
            cv2.DISOPTICAL_FLOW_PRESET_MEDIUM
            if method == "dis"
            else cv2.DISOPTICAL_FLOW_PRESET_FAST
        )
        d.setVariationalRefinementIterations(8 if method == "dis" else 5)
        return d.calc(a, b, None)
    if method == "farneback":
        return cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 4, 25, 5, 7, 1.5, 0)
    if method == "fine":
        return cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 5, 15, 6, 7, 1.5, 0)
    if method == "wide":
        return cv2.calcOpticalFlowFarneback(a, b, None, 0.6, 5, 35, 5, 7, 1.6, 0)
    raise ValueError(method)


def flows(raw):
    c = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    r = [c.apply(np.asarray(a, np.uint8)) for a in raw]
    out = {}
    for m in METHODS:
        out[m] = {}
        for i in range(len(r) - 1):
            out[m][(i, i + 1)] = flow(r[i], r[i + 1], m)
            out[m][(i + 1, i)] = flow(r[i + 1], r[i], m)
    return out


def walk(fd, z1, z2, xy):
    xy = np.asarray(xy, float).copy()
    for z in range(z1, z2, 1 if z2 > z1 else -1):
        dz = 1 if z2 > z1 else -1
        f = fd[z, z + dz]
        d = np.array(
            [
                ndi.map_coordinates(f[..., c], xy[:, [1, 0]].T, order=1, mode="nearest")
                for c in range(2)
            ]
        ).T
        xy += d
    return xy


def labels_at(mask, xy):
    x = np.rint(xy[:, 0]).astype(int)
    y = np.rint(xy[:, 1]).astype(int)
    x = np.clip(x, 0, mask.shape[1] - 1)
    y = np.clip(y, 0, mask.shape[0] - 1)
    return mask[y, x]


def predict_votes(fs, raw_masks, z, xy):
    return np.stack(
        [
            [labels_at(mask, walk(fs[m], z, end, xy)) for end, mask in raw_masks]
            for m in METHODS
        ]
    )


def major(a):
    # M×E×N array: majority, and conservative confidence count
    e, n = a.shape[1:]
    r = np.zeros((e, n), np.int64)
    c = np.zeros((e, n), np.int64)
    for j in range(e):
        for i in range(n):
            vals, counts = np.unique(a[:, j, i], return_counts=True)
            k = np.argmax(counts)
            r[j, i] = vals[k]
            c[j, i] = counts[k]
    return r, c
