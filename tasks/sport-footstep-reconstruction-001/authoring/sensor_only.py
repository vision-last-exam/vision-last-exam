"""Sensor-only trajectory audit. The optimizer reads records.json only, never video.
Ground truth and permutation are opened solely by the post-hoc reporting function.
Optional argument: a task directory. Run with NumPy and SciPy.
"""

import json
import sys

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import milp, LinearConstraint, Bounds
from pathlib import Path


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def endpoints(x, k, noise):
    a, b = [], []
    for w in x:
        w = gaussian_filter1d(w, noise, axis=0)
        a.append(w[-k:][::-1])
        b.append(w[:k])
    return np.array(a), np.array(b)


def edge_cost(x, ts, side, k=4, noise=1.25, mode="normalized"):
    # Fit one-sided linear models before and after each possible gap.
    u, v = endpoints(x, k, noise)
    cf = np.linalg.pinv(np.vander(np.arange(k), 2, increasing=True))
    a0, ad = np.einsum("vk,nka->vna", cf, u)
    b0, bd = np.einsum("vk,nka->vna", cf, v)
    h = ts[..., None]
    x0 = a0[:, None]
    x1 = b0[None, :]
    va = -ad[:, None]
    vb = bd[None, :]
    E = (x1 - x0) ** 2
    # Compare observed changes to the integral of the mean slope.
    if mode != "point":
        E = (x1 - x0 - 0.5 * (va + vb) * h) ** 2 + (vb - va) ** 2 * h**2 / 12
    if mode == "normalized":
        E /= 1 + (h / 5) ** 2
    if mode == "standardized":
        scale = np.std(np.concatenate(x, axis=0), axis=0)
        E /= scale**2 * (1 + (h / 5) ** 2)
    C = np.log1p(E.mean(-1))
    return np.where(side[:, None] != side[None, :], C, np.inf)


def solve(cost):
    # Find a minimum-cost path starting at the last known footfall.
    # A free return arc turns it into a tour. Eliminate disconnected
    # subtours until there is a single path through all 48 records.
    n = 49
    X = cost[11:, 11:].copy()
    X[:, 0] = 0.0
    X[0, 0] = np.inf
    ii, jj = np.where(np.isfinite(X))
    A = np.vstack([np.arange(n)[:, None] == ix for ix in (ii, jj)]).astype(float)
    C = [LinearConstraint(A, 1, 1)]
    for t in range(200):
        u = milp(X[ii, jj], integrality=1, bounds=Bounds(0, 1), constraints=C)
        assert u.success
        sel = u.x > 0.5
        arc = dict(zip(ii[sel], jj[sel]))
        cycles = []
        unseen = set(range(n))
        while unseen:
            cur = min(unseen)
            seq = []
            while cur in unseen:
                seq.append(cur)
                unseen.remove(cur)
                cur = arc[cur]
            cycles.append(seq)
        if len(cycles) == 1:
            return np.array(cycles[0][1:]) + 11
        for cycle in cycles:
            mask = np.isin(ii, cycle) & np.isin(jj, cycle)
            C.append(LinearConstraint(mask.astype(float), -np.inf, len(cycle) - 1))
    raise ValueError("TSP timeout")


path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
data = json.load(open(path / "environment/assets/records.json"))
recs = data["calibration"] + data["packets"]
S = np.array([r["stance"] for r in recs])
N = np.array([len(r["L"]) for r in recs])
F = np.array([r["frame_gap"] for r in recs])


def rates(q, side):
    q = np.asarray(q)
    up = q[:, 1]
    horizontal = q[:, 0] * (1 if side == "L" else -1)
    z = unit(np.cross(horizontal, up))
    R = np.stack([np.cross(-up, z), -up, z], -1)
    return Rotation.from_matrix(R[:-1].swapaxes(1, 2) @ R[1:]).as_rotvec() * 100


def sole(r):
    s = r["stance"]
    o = "L" if s == "R" else "R"
    a, b = np.array(r["soles"][o])
    c, d = np.array(r["soles"][s])
    f = unit(b - a)
    p = np.cross(f, [0, 1, 0])
    delta = c - a
    return (delta @ f + 1j * (delta @ p)), np.arctan2((d - c) @ p, (d - c) @ f)


def pred(order):
    d, w = map(np.array, zip(*(sole(r) for r in recs)))
    angle = np.cumsum(np.r_[0, w[order[:-1]]])
    p = np.cumsum(d[order] * np.exp(1j * angle))
    return np.c_[p.real, p.imag]


def report(order, name):
    mapping = path / "authoring/permutation.json"
    p = np.argsort(json.load(open(mapping))) + 12
    gt = np.array(json.load(open(path / "tests/gt.json"))["heels_mm"])
    e = np.linalg.norm(pred(order) - gt, axis=1)
    u = np.r_[11, p]
    v = np.r_[11, order]
    print(
        name,
        "hits",
        sum(order == p),
        "linked",
        len(set(zip(u[:-1], u[1:])) & set(zip(v[:-1], v[1:]))),
        "RMS/max",
        np.sqrt(np.mean(e**2)).round(2),
        np.max(e).round(2),
        flush=True,
    )


def work():
    # Convert the frame interval to nominal 100 Hz ticks and subtract
    # the half-widths of the exposed angular-rate windows.
    ts = F[None, :] * 100 / 30 - (N[None, :] + N[:, None]) / 2 + 2
    print("gap length", ts[11:, 12:].min(), ts[11:, 12:].max())
    # The scalar skew is a rotation-invariant proxy for joint geometry.
    w = [np.column_stack([rates(r[s], s) for s in "LR"]) for r in recs]
    skew = [
        np.column_stack(
            [(np.array(r[s])[:, 0] * np.array(r[s])[:, 1]).sum(-1) for s in "LR"]
        )
        * 100
        for r in recs
    ]
    candidates = []
    for k, noise in [(3, 0.7), (5, 1.5), (7, 2.5)]:
        for mode in ["point", "velocity", "normalized", "standardized"]:
            C = edge_cost(w, ts, S, k, noise, mode)
            order = solve(C)
            candidates.append((order, "ang " + str((k, noise, mode))))
            D = edge_cost(skew, ts, S, k, noise, mode)
            candidates.append((solve(D), "skew " + str((k, noise, mode))))
            std = lambda c: c / np.std(c[np.isfinite(c)])
            candidates.append((solve(std(C) + std(D)), "both " + str((k, noise, mode))))
    # No truth or permutation is accessed until all 36 orders are fixed.
    for order, name in candidates:
        report(order, name)


if __name__ == "__main__":
    work()
