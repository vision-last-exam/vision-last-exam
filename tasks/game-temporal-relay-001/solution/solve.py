"""Estimate camera attitudes from image tracks, position measurements and four rotations.
The optimizer receives no depth or reference event labels.
"""
from pathlib import Path
from collections import Counter
import itertools as it
import json, sys
import cv2 as cv
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from scipy.sparse import coo_matrix, diags, bsr_matrix
from scipy.sparse.linalg import spsolve

cv.setNumThreads(2)


def track(work, log, win=21):
    video = cv.VideoCapture(str(work / "scan.avi"))
    special = {k["frame"] for k in log["survey"] + log["pulses"]}
    # Include bridge keyframes in long intervals; track at native video rate.
    frames = np.array(sorted(special | set(range(5, 635, 7))))
    ids = []
    xy = []
    index = []
    p = np.empty((0, 2), "f")
    active = np.empty(0, int)
    issued = 0
    j = 0
    for i in range(frames[-1] + 1):
        ok, img = video.read()
        assert ok
        im = cv.cvtColor(img, cv.COLOR_BGR2GRAY)
        if len(p):
            q, m, _ = cv.calcOpticalFlowPyrLK(
                prev, im, p, None, winSize=(win, win), maxLevel=3
            )
            h, s, _ = cv.calcOpticalFlowPyrLK(
                im, prev, q, None, winSize=(win, win), maxLevel=3
            )
            keep = (
                (m[:, 0] > 0)
                & (s[:, 0] > 0)
                & (np.linalg.norm(h - p, axis=1) < 0.7)
                & (q[:, 0] > 6)
                & (q[:, 0] < 634)
                & (q[:, 1] > 6)
                & (q[:, 1] < 474)
            )
            p = q[keep]
            active = active[keep]
        prev = im
        if i != frames[j]:
            continue
        if len(p) < 420:
            mask = np.ones(im.shape, np.uint8)
            for c in np.rint(p).astype(int):
                cv.circle(mask, c, 9, 0, -1)
            pts = cv.goodFeaturesToTrack(im, 520 - len(p), 0.006, 9, mask=mask)
            if pts is not None:
                p = np.vstack([p, pts[:, 0]])
                active = np.r_[active, np.arange(issued, issued + len(pts))]
                issued += len(pts)
        ids.extend(active)
        xy.extend(p)
        index.extend([j] * len(p))
        j += 1
    video.release()
    ids = np.array(ids)
    valid = np.bincount(ids)[ids] >= 4
    u = cv.undistortPoints(
        np.double(xy)[valid, None, :], np.array(log["K"]), np.array(log["D"])
    )[:, 0]
    return (
        frames,
        np.array(index)[valid],
        np.unique(ids[valid], return_inverse=True)[1],
        u,
    )


def align(pred, ref):
    a = pred - pred.mean(0)
    b = ref - ref.mean(0)
    u, d, v = np.linalg.svd(b.T @ a)
    s = np.sign(np.linalg.det(u @ v))
    M = u @ np.diag([1, 1, s]) @ v
    r = (d @ [1, 1, s]) / (a * a).sum()
    return r, M, ref.mean(0) - r * M @ pred.mean(0)


def initialize(frames, fi, pi, uv, known, X):
    # Estimate relative poses between spaced keyframes with the calibrated five-point algorithm.
    lookup = [np.flatnonzero(fi == i) for i in range(len(frames))]
    indices = [0]
    while frames[indices[-1]] < frames[-1]:
        nxt = np.searchsorted(frames, frames[indices[-1]] + 10)
        nxt = min(nxt, len(frames) - 1)
        while (
            nxt > indices[-1] + 1
            and len(np.intersect1d(pi[lookup[indices[-1]]], pi[lookup[nxt]])) < 35
        ):
            nxt -= 1
        indices.append(nxt)
    R = [np.eye(3)]
    C = [np.zeros(3)]
    for i, j in zip(indices, indices[1:]):
        _, x, y = np.intersect1d(pi[lookup[i]], pi[lookup[j]], return_indices=True)
        a, b = uv[lookup[i][x]], uv[lookup[j][y]]
        cv.setRNGSeed(int(i + 5))
        e, m = cv.findEssentialMat(
            a, b, np.eye(3), method=cv.RANSAC, prob=0.999, threshold=0.0018
        )
        n = 0
        if e is not None and e.shape == (3, 3):
            n, r, t, ms = cv.recoverPose(e, a, b, np.eye(3), mask=m)
        if n < 15 or np.trace(r) < 2.4:
            U, _, V = np.linalg.svd(
                np.c_[b, np.ones(len(b))].T @ np.c_[a, np.ones(len(a))]
            )
            r = U @ V
            t = np.zeros((3, 1))
        R.append(R[-1] @ r.T)
        C.append(C[-1] - R[-1] @ t.ravel())
    R = Slerp(frames[indices], Rotation.from_matrix(R))(frames).as_matrix()
    C = np.array([np.interp(frames, frames[indices], z) for z in np.array(C).T]).T
    scale, M, h = align(C[known], X)
    return M @ R, C @ M.T * scale + h


def points(R, C, fi, pi, uv):
    # Positive initial depth from the widest time separation of each feature.
    _, first = np.unique(pi, return_index=True)
    last = len(pi) - 1 - np.unique(pi[::-1], return_index=True)[1]
    d = np.einsum("nij,nj->ni", R[fi], np.c_[uv, np.ones(len(uv))])
    u, v = d[first], d[last]
    x, y = C[fi[first]], C[fi[last]]
    a = np.cross(u, v)
    b = np.cross(y - x, v)
    depth = (a * b).sum(1) / ((a * a).sum(1) + 1e-10)
    depth = np.where((depth > 0.25) & (depth < 4), depth, 1.2)
    return x + depth[:, None] * u


def correction(f, R, inds, rots):
    t = f[inds]
    if len(t) == 1:
        return (rots[0] @ R[inds[0]].T) @ R
    rot = Rotation.from_matrix(rots @ R[inds].transpose(0, 2, 1))
    return Slerp(t, rot)(np.clip(f, t.min(), t.max())).as_matrix() @ R


def skew(x):
    a, b, c = x.T
    o = np.zeros(len(x))
    return np.stack([o, -c, b, c, o, -a, -b, a, o], 1).reshape(-1, 3, 3)


def fit(f, i, j, u, R, C, P, inds, X, ir, Q, steps=32, verbose=False):
    """Robust bearing adjustment. i and j map observations to cameras and static points.
    R is camera to world. A small world-frame rotation gives d(R.T @ (P-C)) =
    R.T @ skew(P-C) @ delta. Reweight angular errors and anchor the metric gauge.
    """
    size = 6 * len(R) + 3 * len(P)
    A = np.c_[6 * i[:, None] + np.arange(6), 6 * len(R) + 3 * j[:, None] + np.arange(3)]
    rr = np.repeat(np.arange(2 * len(i)), 9)
    cc = np.repeat(A, 2, axis=0).ravel()
    for it in range(steps):
        d = P[j] - C[i]
        y = np.einsum("nji,nj->ni", R[i], d)
        z = np.maximum(0.25, y[:, 2])
        v = (y[:, :2] - u * y[:, 2:]) / z[:, None]
        err = np.sqrt((v * v).sum(1))
        if verbose and (it % 5 == 0 or it == steps - 1):
            print(
                "it",
                it,
                "pix",
                np.percentile(err * 520, [50, 90, 95]).round(2),
                "back",
                (y[:, 2] < 0.1).sum(),
                flush=True,
            )
        robust = max(0.003, 0.035 * (0.83**it))
        weight = np.minimum(1.0, robust / np.maximum(err, 1e-9)) ** 0.5
        if it > 8:
            weight[(err > 0.05) | (y[:, 2] < 0.15)] = 0
        M = (R[i, :, :2].transpose(0, 2, 1) - u[:, :, None] * R[i, None, :, 2]) * (
            weight / z
        )[:, None, None]
        Jac = np.concatenate([M @ skew(d), -M, M], axis=2)
        J = coo_matrix((Jac.ravel(), (rr, cc)), shape=(2 * len(i), size)).tocsr()
        H = J.T @ J
        b = J.T @ (-v * weight[:, None]).ravel()
        damp = max(0.00003, 0.05 * (0.65**it))
        prior = np.full(size, damp)
        for k, x in zip(inds, X):
            prior[6 * k + 3 : 6 * k + 6] += 3000
            b[6 * k + 3 : 6 * k + 6] += 3000 * (x - C[k])
        for k, rot in zip(ir, Q):
            prior[6 * k : 6 * k + 3] += 3000
            b[6 * k : 6 * k + 3] += (
                3000 * Rotation.from_matrix(rot @ R[k].T).as_rotvec()
            )
        H = (H + diags(prior)).tocsr()
        split = 6 * len(R)
        # Eliminate independent 3-D feature blocks first, solve only for cameras.
        idx = np.arange(len(P) * 3).reshape(-1, 3)
        mm = H[split:, split:]
        inv = np.linalg.inv(
            np.asarray(
                mm[
                    np.broadcast_to(idx[:, :, None], (len(P), 3, 3)).ravel(),
                    np.broadcast_to(idx[:, None, :], (len(P), 3, 3)).ravel(),
                ]
            ).reshape(-1, 3, 3)
        )
        inv = bsr_matrix(
            (inv, np.arange(len(P)), np.arange(len(P) + 1)), shape=mm.shape
        )
        A = H[:split, :split]
        B = H[:split, split:]
        Qinv = B @ inv
        cams = spsolve((A - Qinv @ B.T).tocsc(), b[:split] - Qinv @ b[split:])
        update = np.r_[cams, inv @ (b[split:] - B.T @ cams)]
        inc = update[: len(R) * 6].reshape(-1, 6)
        R = Rotation.from_rotvec(inc[:, :3]).as_matrix() @ R
        C = C + inc[:, 3:]
        dp = update[6 * len(R) :].reshape(-1, 3)
        P = P + dp / np.maximum(1, np.linalg.norm(dp, axis=1, keepdims=True) / 0.7)
    return R, C, P


def links(log, poses):
    xyz = np.array(log["caches"])
    rows = []
    for pulse in log["pulses"]:
        R, C = poses[pulse["frame"]][:2]
        points = np.array(pulse["tips"]) @ R.T + C
        rows.append(
            tuple(
                sorted(
                    map(int, np.linalg.norm(points[:, None] - xyz, axis=2).argmin(1))
                )
            )
        )
    return rows


def replay(edges, n, skip=()):
    states = [1 << i for i in range(n)]
    for i, (u, v) in enumerate(edges, 1):
        if i not in skip:
            states[u] = states[v] = states[u] | states[v]
    return states


def optimize(edges, n):
    freq = Counter(edges)
    full = replay(edges, n)
    safe = [
        i
        for i, e in enumerate(edges, 1)
        if freq[e] > 1 and replay(edges, n, (i,)) == full
    ]
    best = -1
    answer = None
    ties = 0
    for a, b in it.combinations(safe, 2):
        if len(set(edges[a - 1] + edges[b - 1])) < 4:
            continue
        damaged = replay(edges, n, (a, b))
        delta = [x & ~y for x, y in zip(full, damaged)]
        lost = sum(v.bit_count() for v in delta)
        if lost > best:
            best = lost
            ties = 1
            answer = dict(
                counts=[v.bit_count() for v in full],
                pair=[a, b],
                missing=[
                    [i, j] for i, v in enumerate(delta) for j in range(n) if v >> j & 1
                ],
            )
        elif lost == best:
            ties += 1
    return answer, ties


def recover(work, win=21, pre=None):
    log = json.loads((work / "log.json").read_text())
    f, i, j, u = pre if pre is not None else track(work, log, win)
    X = np.array(log["centres_m"])[f]
    ir = np.searchsorted(f, [o["frame"] for o in log["survey"]])
    Q = np.array([o["R"] for o in log["survey"]])
    R, _ = initialize(f, i, j, u, ir, X[ir])
    R = correction(f, R, ir, Q)
    P = points(R, X, i, j, u)
    R, C, P = fit(f, i, j, u, R, X.copy(), P, np.arange(len(f)), X, ir, Q, steps=32)
    poses = {int(x): (r, c) for x, r, c in zip(f, R, X)}
    edges = links(log, poses)
    ans, ties = optimize(edges, len(log["caches"]))
    return ans, ties, edges, poses


def solve(work):
    ans, ties, _, _ = recover(work)
    if ties != 1:
        raise RuntimeError("Unresolved outage pair")
    return ans


if __name__ == "__main__":
    work = Path(sys.argv[1])
    (work / "answer.json").write_text(json.dumps(solve(work)) + "\n")
