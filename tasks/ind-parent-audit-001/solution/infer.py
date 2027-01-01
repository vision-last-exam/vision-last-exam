"""Recover likely hot parents using the sparse measurements and the boundaries in the two images."""

import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import dijkstra
from scipy.sparse import coo_matrix
from scipy.ndimage import gaussian_filter, label
from PIL import Image
import itertools, sys


def read(f):
    a = np.stack(np.hsplit(np.array(Image.open(f), float), 3), axis=2)
    return R.from_euler(
        "ZXZ", np.maximum(a.reshape(-1, 3) - 1, 0) / 100, degrees=True
    ), a[..., 0] > 0


def ors(hot, parent):
    pairs = hot.inv() * parent
    table = R.create_group("O")
    twins = R.from_rotvec(
        np.array(list(itertools.product([1, -1], repeat=3))) * 60 / np.sqrt(3),
        degrees=True,
    )
    q = np.vstack([(t * table).as_quat() for t in twins])
    tree = cKDTree(np.vstack([q, -q]))
    d = tree.query(pairs.as_quat())[0]
    return np.rad2deg(4 * np.arcsin(np.clip(d / 2, 0, 1)))


def symmetry_features(q):
    # Dot product gives the sum of fourth powers in the relative orientation matrix.
    from math import sqrt

    mats = q.as_matrix()
    extra = []
    for a, b, c, d in itertools.combinations_with_replacement(range(3), 4):
        mult = len(set(itertools.permutations((a, b, c, d))))
        extra.append(
            (mats[:, a] * mats[:, b] * mats[:, c] * mats[:, d]).sum(1) * sqrt(mult)
        )
    return np.asarray(extra).T


def register(pred, valid, line, known, scale=38.0, verbose=False):
    """Fit a small in-plane affine warp by local votes for the same crystal frame."""
    from scipy.optimize import least_squares

    y, x = np.nonzero(known)
    k = (x >= 15) & (x <= 334) & (y >= 15) & (y <= 334)
    x = x[k]
    y = y[k]
    obs = line[y * 349 + x]
    ref = symmetry_features(obs)
    offsets = []
    quality = []
    for dy in range(-14, 15):
        for dx in range(-14, 15):
            u, v = np.rint((np.array([x, y]) + np.array([[dx], [dy]])) / 0.3).astype(
                int
            )
            offsets.append([dx, dy])
            quality.append((v * valid.shape[1] + u).astype(np.int32))
    ij = np.asarray(quality)
    want, remap = np.unique(ij.ravel(), return_inverse=True)
    cand = symmetry_features(pred[want])
    cand[~valid.flatten()[want]] = 0
    values = np.empty(ij.shape, dtype="f")
    for k, idx in enumerate(remap.reshape(ij.shape)):
        # Nearly 3 for the same orientation, substantially smaller for twins.
        values[k] = np.clip((np.sum(ref * cand[idx], axis=1) - 2.7) / 0.3, 0, 1)
    grid = np.array(offsets)
    windows = []
    for cx, cy in itertools.product(np.linspace(25, 323, 7), repeat=2):
        w = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * scale**2))
        scores = values @ w
        prob = np.exp((scores - scores.max()) * 0.55)
        windows.append([cx, cy, 1, *(prob @ grid / prob.sum())])
    w = np.array(windows)
    m = least_squares(
        lambda p: (w[:, :3] @ p.reshape(3, 2) - w[:, 3:]).ravel(),
        np.zeros(6),
        loss="soft_l1",
        f_scale=0.6,
    ).x.reshape(3, 2) + np.eye(3, 2)
    yy, xx = np.mgrid[:349, :349]
    i, j = (
        np.rint(np.c_[xx.ravel(), yy.ravel(), np.ones(xx.size)] @ m / 0.3).astype(int).T
    )
    mask = (i >= 0) & (j >= 0) & (i < valid.shape[1]) & (j < valid.shape[0])
    index = j.clip(0, valid.shape[0] - 1) * valid.shape[1] + i.clip(
        0, valid.shape[1] - 1
    )
    mask &= valid.flatten()[index]
    warp = pred[index]
    good = mask & known.flatten()
    rel = line[good].inv() * warp[good]
    cubic = R.create_group("O")
    reduced, _, right = rel.reduce(right=cubic, return_indices=True)
    keep = reduced.magnitude() < np.deg2rad(6)
    # Common stage rotation was applied from the left.
    stages = line[good][keep] * (warp[good][keep] * cubic[right[keep]]).inv()
    q = stages.mean()
    if verbose:
        print(
            "affine",
            m.round(5).tolist(),
            "residual common stage, degrees",
            np.round(q.as_rotvec(degrees=True), 4).tolist(),
            "agreeing",
            int(keep.sum()),
            flush=True,
        )
    return q * warp, mask.reshape(349, 349)


def load(path, scale=38, verbose=False):
    pred, mask = read(path / "reconstruction.png")
    line, known = read(path / "survey.png")
    a = np.array(Image.open(path / "quality.png"), float)
    b = np.array(Image.open(path / "relief.png").resize((349, 349)), float)
    u = gaussian_filter(a, 3) - a
    edge = np.clip(u / (3 + gaussian_filter(abs(u), 12)) / 4, 0, 1)
    v = b - gaussian_filter(b, 2)
    other = np.clip(abs(v) / (3 + gaussian_filter(abs(v), 8)) / 3, 0, 1)
    if scale:
        pred, mask = register(pred, mask, line, known, scale, verbose)
    else:
        y, x = np.rint(np.mgrid[:349, :349] / 0.3).astype(int)
        pred = pred[(y * mask.shape[1] + x).ravel()]
        mask = mask[y, x]
    return pred, mask, line, known, edge, other


def field(cost, w=200):
    ix = np.arange(cost.size).reshape(cost.shape)
    k = np.r_[ix[:-1].ravel(), ix[:, :-1].ravel()]
    l = np.r_[ix[1:].ravel(), ix[:, 1:].ravel()]
    z = np.maximum(cost.ravel()[k], cost.ravel()[l])
    w = 1 + w * z * z
    return coo_matrix(
        (np.r_[w, w], (np.r_[k, l], np.r_[l, k])), shape=(ix.size,) * 2
    ).tocsr()


def signature(mask):
    sub, n = label(mask[55:294, 55:294])
    result = []
    for ix in np.argsort(-np.bincount(sub.ravel())[1:])[:5] + 1:
        y, x = np.where(sub == ix)
        result.append(
            dict(
                area=int(len(x)),
                center=[round(float(x.mean()) + 55, 3), round(float(y.mean()) + 55, 3)],
            )
        )
    return result


def predict(data, w=200, relief=0.08):
    pred, mask, line, known, edge, other = data
    cost = edge + relief * other
    dist, prev, source = dijkstra(
        field(cost, w),
        indices=np.flatnonzero(known),
        min_only=True,
        return_predecessors=True,
    )
    patch = ors(line[source], pred).reshape(mask.shape)
    return (patch <= 5) & mask


def as_mask(mask):
    return ["".join("1" if q else "0" for q in row) for row in mask[55:294, 55:294]]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    mask = predict(load(folder))
    print("predicted sites", mask[55:294, 55:294].sum())
    if "--write" in sys.argv:
        (folder / "answer.json").write_text(json.dumps({"mask": as_mask(mask)}) + "\n")
