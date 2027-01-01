"""Fit registration on the outside ring, without the target square."""

import itertools
from math import sqrt

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R


def ori(m):
    return R.from_euler("ZXZ", m[..., 5:8].reshape(-1, 3), degrees=True)


def basis(n, u):
    a = np.float64(n)
    b = np.float64(u)
    a /= np.linalg.norm(a)
    b /= np.linalg.norm(b)
    return np.column_stack([b, np.cross(a, b), a])


def ks():
    return R.from_matrix(basis([1, 1, 0], [1, -1, 1]) @ basis([1, 1, 1], [1, -1, 0]).T)


def histo(v):
    # Cubic harmonic via fourth moment with multiplicity weights
    x = v.as_matrix()
    f = []
    for a, b, c, d in itertools.combinations_with_replacement(range(3), 4):
        t = len(set(itertools.permutations((a, b, c, d))))
        f.append((x[:, a] * x[:, b] * x[:, c] * x[:, d]).sum(1) * sqrt(t))
    return np.array(f).T


def calibration(ch, gt):
    # Fit offset by maximizing residual-compatible rotation density on the external ring only.
    tip = R.create_group("O")
    dirs = tip * ks()
    y, x = np.mgrid[6:343:5, 6:343:5].reshape(2, -1)
    good = ((x < 55) | (x > 293) | (y < 55) | (y > 293)) & (gt[y, x, 0] == 1)
    y, x = y[good], x[good]

    hot = ori(gt[y, x])
    p = np.rint(x / 0.3).astype(int)
    q = np.rint(y / 0.3).astype(int)
    # characterize each of the four strips by voting on a small grid of translation offsets
    tree = cKDTree(histo(dirs.inv()))
    # If hot = cold * S1 * KS * S2, hot^-1 * cold = S2^-1 * KS^-1 * S1^-1
    offsets = []
    kval = []
    for dy in range(-5, 12):
        for dx in range(-3, 8):
            u = np.minimum(p + round(dx / 0.3), 1165)
            v = np.minimum(q + round(dy / 0.3), 1165)
            z = ch[v, u]
            d = hot.inv() * ori(z)
            dist, _ = tree.query(histo(d))
            val = (z[:, 0] == 2) * np.exp(-0.5 * (dist / 0.18) ** 2)
            offsets.append([dx, dy])
            kval.append(val)
    grid = np.array(offsets)
    kval = np.array(kval)
    strips = []
    for cx, cy in itertools.product([28, 98, 174, 250, 320], repeat=2):
        if min(cx, cy) > 50 and max(cx, cy) < 290:
            continue
        w = np.exp(-((cx - x) ** 2 + (cy - y) ** 2) / 2 / 33**2)
        h = kval @ w
        mid = grid[h.argmax()]
        fit = np.exp((h - h.max()) * 2.0)
        cen = fit @ grid / fit.sum()
        strips.append([cx, cy, 1, *cen])
    v = np.array(strips)
    fit = least_squares(
        lambda y: (v[:, :3] @ y.reshape(3, 2) - v[:, 3:]).ravel(),
        np.zeros(6),
        loss="soft_l1",
        f_scale=0.7,
    )
    T = fit.x.reshape(3, 2) + np.eye(3, 2)

    return T


def refine(ch, gt, T):
    # estimate OR of parent/child, and shared stage rotation
    y, x = np.mgrid[8:341:3, 8:341:3].reshape(2, -1)
    j, i = np.rint(np.c_[x, y, np.ones(len(y))] @ T / 0.3).astype(int).T
    ok = (
        ((x < 55) | (x > 293) | (y < 55) | (y > 293))
        & (gt[y, x, 0] == 1)
        & (ch[i, j, 0] == 2)
    )
    hot = ori(gt[y[ok], x[ok]])
    cold = ori(ch[i[ok], j[ok]])
    group = R.create_group("O")
    base = ks()
    stage = R.identity()
    for it in range(5):
        # hot.inv()*stage*cold = S1 * base.inv() * S2
        delta = hot.inv() * stage * cold
        pred = group * base.inv()
        ip, ii = cKDTree(histo(pred)).query(histo(delta))
        ok = ip < 0.275
        # S1^-1 delta = base.inv() * S2
        tmp = group[ii[ok]].inv() * delta[ok]
        other = (base * tmp).reduce(right=group, return_indices=True)[-1]
        known = group[other]
        # tmp*known=base.inv()
        base = (tmp * known).mean().inv()
        stage = (
            hot[ok] * group[ii[ok]] * base.inv() * known.inv() * cold[ok].inv()
        ).mean()

    return base, stage
