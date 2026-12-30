"""Infer the scan from pixels and the three public window tags."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.optimize import LinearConstraint, milp
from scipy.spatial.distance import squareform

cv2.setNumThreads(1)


def relative(x, spread):
    v = np.stack([z - cv2.GaussianBlur(z, (0, 0), 2) for z in x])
    norm = np.sqrt((v * v).mean((1, 2)))
    v = np.clip(v / norm[:, None, None], -3, 3)
    # cross-correlate same detector rows across all possible relative crops
    shift = np.arange(-2 * spread, 2 * spread + 1) * 16
    cc = []
    for dx in shift:
        a = v[:, :, max(0, dx) : v.shape[2] + min(0, dx)].reshape(len(x), -1)
        b = v[:, :, max(0, -dx) : v.shape[2] + min(0, -dx)].reshape(len(x), -1)
        a = a / np.linalg.norm(a, axis=1)[:, None]
        b = b / np.linalg.norm(b, axis=1)[:, None]
        cc.append((a @ b.T) * np.sqrt(a.shape[1]))
    cc = np.stack(cc)
    return cc.max(0), shift[cc.argmax(0)]


def align(images, sp):
    q, disp = relative(images, sp)
    delta = q.max() - q
    np.fill_diagonal(delta, 0.0)
    lab = fcluster(
        linkage(squareform(delta, checks=False), method="average"),
        3,
        criterion="maxclust",
    )
    order = sorted(np.unique(lab), key=lambda j: images[lab == j].mean())
    c = np.array([order.index(v) for v in lab])
    out = np.zeros(len(c), int)
    for j in range(3):
        members = np.where(c == j)[0]
        d = disp[members[:, None], members]
        # median through two-edge paths solves translations even when pairwise matches are wrong
        reld = np.median(d[:, None, :] - d[None, :, :], axis=2)
        offsets = reld[0]
        out[members] = offsets - (offsets.max() + offsets.min()) // 2
    return c, out


def corrected(images, c, offsets):
    x = np.empty_like(images)
    w = images.shape[2]
    for j in range(3):
        ix = np.where(c == j)[0]
        o = offsets[ix] - offsets[ix].min()
        timeline = np.full((len(ix), 128, w + o.max()), np.nan, dtype="f")
        for i, y in enumerate(o):
            timeline[i, :, y : y + w] = images[ix[i]]
        median = np.nanmedian(timeline, axis=0)
        for i, y in enumerate(o):
            u = images[ix[i]] - median[:, y : y + w]
            a = cv2.GaussianBlur(u, (0, 0), 1.3)
            h = a - cv2.GaussianBlur(a, (0, 0), 7)
            x[ix[i]] = h / np.sqrt(cv2.GaussianBlur(h * h, (0, 0), 9) + 0.3)
    return x


def links(c, r, o):
    side = np.zeros((len(c), len(c)))
    prev = np.zeros_like(side)
    for i in range(len(c)):
        for j in range(len(c)):
            d = c[j] - c[i]
            if d <= 0:
                continue
            dx = o[j] - o[i]
            q = r[i, :, max(0, dx) : r.shape[2] + min(0, dx)]
            z = r[j, :, max(0, -dx) : r.shape[2] + min(0, -dx)]
            side[i, j] = side[j, i] = score(q, z, -35 * d)
            prev[i, j] = score(q, z, 120 - 35 * d)
    return side, prev


def score(x, y, s):
    tol = 12
    t = tol + max(0, -s)
    b = x.shape[0] - tol - max(0, s)
    return float(
        cv2.matchTemplate(
            y[t + s - tol : b + s + tol], x[t:b, 16:-16], cv2.TM_CCOEFF_NORMED
        ).max()
    )


def pairing(side):
    n = len(side)
    a, b = np.where(np.triu(side) > 0)
    M = (np.arange(n)[:, None] == a).astype(float) + (np.arange(n)[:, None] == b)
    fit = milp(-side[a, b], integrality=1, constraints=LinearConstraint(M, 1, 1))
    return np.stack([a[fit.x > 0.5], b[fit.x > 0.5]], axis=1)


def path(k, pp, w):
    z = np.maximum(0, k - w)
    v = z[pp[:, None, :, None], pp[None, :, None, :]].sum((2, 3))
    np.fill_diagonal(v, -1)
    v = np.pad(v, ((0, 1), (0, 1)))
    v[-1, -1] = -1
    return v


def spanning_path(weight, pairs, colours):
    """Branch on disconnected cycles until the relaxation spans all groups."""
    from scipy.sparse import csr_matrix

    n = len(weight)
    allowed = ~np.eye(n, dtype=bool)
    for i, p in enumerate(pairs):
        for j, q in enumerate(pairs):
            # A current group without blue cannot follow one lacking red.
            if 0 not in colours[p] and 2 not in colours[q]:
                allowed[i, j] = False
    rows, cols = np.where(allowed)
    arange = np.arange(len(rows))
    assign = csr_matrix(
        (np.ones(len(rows) * 2), (np.r_[rows, n + cols], np.r_[arange, arange])),
        shape=(2 * n, len(rows)),
    )
    terms = [LinearConstraint(assign, 1, 1)]
    solutions = []
    for _ in range(150):
        result = milp(
            -weight[rows, cols],
            integrality=1,
            constraints=terms,
            options={"mip_rel_gap": 0.0},
        )
        if result.status == 2:
            break
        if not result.success:
            raise ValueError("No optimal path certificate")
        chosen = result.x > 0.5
        nxt = cols[chosen]
        unvisited = set(range(n))
        partitions = []
        while unvisited:
            group = []
            v = min(unvisited)
            while v in unvisited:
                unvisited.remove(v)
                group.append(v)
                v = nxt[v]
            partitions.append(group)
        if len(partitions) == 1:
            solutions.append((-result.fun, nxt))
            if len(solutions) == 2:
                break
            terms.append(LinearConstraint(chosen.astype(float), 0, n - 1))
        else:
            for group in partitions:
                cut = np.isin(rows, group) & np.isin(cols, group)
                terms.append(LinearConstraint(cut.astype(float), 0, len(group) - 1))
    if len(solutions) < 2:
        raise ValueError("Could not certify second best path")
    gap = solutions[0][0] - solutions[1][0]
    print("Best path separation", gap)
    if gap <= 1e-6:
        raise ValueError("Nonunique")
    return solutions[0][1]


ANCHORS = {1: -176, 2: 80, 6: 16}


def solve(x, w=0.075, anchors=ANCHORS):
    c, o = align(x, 12)
    for group in range(3):
        ids = np.flatnonzero(c == group)
        (pivot,) = [i for i in ids if i + 1 in anchors]
        o[ids] += anchors[pivot + 1] - o[pivot]
    r = corrected(x, c, o)
    side, k = links(c, r, o)
    pp = pairing(side)
    v = path(k, pp, w)
    take = spanning_path(v, pp, c)
    slots = []
    pos = take[-1]
    while pos < len(pp):
        assert len(slots) < len(pp)
        entry = [0] * 3
        for j in pp[pos]:
            entry[c[j]] = int(j + 1)
        slots.append(entry)
        pos = take[pos]
    assert len(slots) == 20
    return dict(slots=slots[::-1], offsets=o.tolist())


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    images = np.stack(
        [cv2.imread(str(folder / f"p{i:02}.png"), 0) for i in range(1, 41)]
    ).astype("f")
    (folder / "answer.json").write_text(json.dumps(solve(images)) + "\n")
