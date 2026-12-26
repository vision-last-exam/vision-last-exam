"""Pixel-only reconstruction of interleaved bearing-only observation records."""

import itertools
import json
import sys
from pathlib import Path

import cv2
import numpy as np

NAMES = "PABC"
C = np.array([448.0, 466.0])


def components(image, pink=False):
    if pink:
        mask = cv2.inRange(image, (85, 20, 180), (210, 140, 255))
    else:
        mask = cv2.inRange(image, (125, 161, 0), (245, 255, 129))
    cs = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    return [c for c in cs if cv2.contourArea(c) > 160]


def center(cnt):
    m = cv2.moments(cnt)
    return np.array([m["m10"], m["m01"]]) / m["m00"]


def get_posts(tile):
    result = [None] * 3
    for c in components(tile):
        vertices = cv2.approxPolyDP(c, 4, True)[:, 0]
        k = 0 if len(vertices) == 3 else (1 if cv2.boundingRect(c)[2] < 58 else 2)
        dx, dy = center(c) - C
        pole = round(np.arctan2(dx, -dy) * 12 / np.pi) % 24
        assert result[k] is None
        result[k] = pole
    assert all(x is not None for x in result), result
    return np.asarray(result)


def read_tile(frame, start):
    tiles = [frame[i : i + 896, j : j + 896] for i in [0, 896] for j in [0, 896]]
    posts = get_posts(tiles[0])
    bearings = []
    for im in tiles[1:]:
        contours = components(im, True) if start else []
        assert len(contours) == int(start)
        contours += components(im)
        dx, dy = (np.stack(list(map(center, contours))) - C).T
        bearings.append(np.arctan2(dx, -dy) / 3)
    return posts, np.stack(bearings)


def decode(path, offset=0):
    cap = cv2.VideoCapture(str(path))
    out = []
    for k in range(352):
        ok, frame = cap.read()
        assert ok
        if k % 4 == offset:
            out.append(read_tile(frame, len(out) % 11 == 0))
    cap.release()
    return out


def reconstruct(observation, start, report=None):
    posts, theta = observation
    phi = posts * np.pi / 12
    sites = 740 * np.column_stack([np.sin(phi), -np.cos(phi)])
    directions = phi[:, None] + np.pi + theta
    # Unit normal representation of each anonymous line of bearing
    normals = np.stack([np.cos(directions), np.sin(directions)], axis=2)
    shifts = (normals * sites[:, None]).sum(2)
    n = theta.shape[1]
    xs = np.zeros((n, n, n, 2))
    err = np.zeros((n, n, n))
    for key in itertools.product(range(n), repeat=3):
        H = normals[np.arange(3), key]
        b = shifts[np.arange(3), key]
        x = np.linalg.lstsq(H, b, rcond=None)[0]
        xs[key] = x
        err[key] = np.linalg.norm(H @ x - b)
    options = []
    for p, q in itertools.product(itertools.permutations(range(n)), repeat=2):
        if start and (p[0] or q[0]):
            continue
        score = (err[np.arange(n), p, q] ** 2).sum()
        options.append((score, p, q))
    options.sort()
    val, p, q = options[0]
    chosen = np.zeros_like(err, dtype=bool)
    chosen[np.arange(n), p, q] = True
    if report is not None:
        report.append(
            (
                err[chosen].max(),
                err[~chosen].min(),
                np.sqrt(options[1][0]) - np.sqrt(val),
            )
        )
    pts = xs[np.arange(n), p, q]
    if start:
        return np.vstack([pts[0], pts[1:][pts[1:, 0].argsort()]])
    return pts[pts[:, 0].argsort()]


def normalize(frames, mode="full"):
    return [reconstruct(frame, k == 0) for k, frame in enumerate(frames)]


"""Global order, registration and tracking, with a proof by nonnegative prefix bound."""
from itertools import permutations

import numpy as np

N = 11
W = 16


def views(uv):
    x, y = uv.T
    return np.stack((uv, np.column_stack((-y, x)), -uv, np.column_stack((y, -x))))


ORD = {m: list(permutations(range(4), m)) for m in (2, 3, 4)}


def bank(uv):
    k = len(uv)
    ar = np.zeros((4, len(ORD[k]), 4, 2))
    seen = np.zeros((len(ORD[k]), 4), bool)
    for i, ids in enumerate(ORD[k]):
        ar[:, i, list(ids)] = views(uv)
        seen[i, list(ids)] = True
    return ar.reshape(-1, 4, 2), np.tile(seen, (4, 1))


def score(X):
    E = 0
    for a in range(4):
        t = np.flatnonzero(np.isfinite(X[:, a, 0]))
        dt = np.diff(t)
        vel = np.diff(X[t, a], axis=0) / dt[:, None]
        E += ((vel**2) * dt[:, None]).sum() + W * (np.diff(vel, axis=0) ** 2).sum()
    return E


def assemble(obs, ceiling, greedy=False, stats=None, limit=20000):
    pos, vis = map(np.vstack, zip(*(bank(u) for u in obs[1:])))
    ix = np.repeat(np.arange(1, N), [4 * len(ORD[len(x)]) for x in obs[1:]])
    bits = 1 << (ix - 1)
    flag = vis.astype("int32") @ np.array([1, 2, 4, 8])
    choices = {}

    def pool(mask, prev):
        if (mask, prev) not in choices:
            keep = (mask & bits) != 0
            if mask & (mask - 1) == 0:
                keep &= flag == 15
            keep &= (flag | prev) == 15
            choices[mask, prev] = np.flatnonzero(keep)
        return choices[mask, prev]

    bound = ceiling
    paths = []
    nodes = 0

    def recurse(mask, cost, path, last, vel, prev, history):
        nonlocal bound, paths, nodes
        nodes += 1
        if nodes > limit:
            raise OverflowError(nodes)
        if not mask:
            paths.append((cost, tuple(path)))
            if counts > 0 and len(paths) >= counts:
                bound = sorted(paths)[counts - 1][0]
            return
        rows = pool(mask, prev)
        if not len(rows):
            return
        dt = 2 - history.astype("int32")
        speed = (pos[rows] - last) / dt[:, None]
        val = (speed**2) * dt[:, None]
        if path:
            val += W * np.nan_to_num((speed - vel) ** 2)
        inc = ((val.sum(axis=2)) * vis[rows]).sum(axis=1)
        legal = np.flatnonzero(inc <= bound - cost + 1e-6)
        if not len(legal):
            return
        ii = legal[inc[legal].argsort()]
        for j in ii[:1] if greedy else ii:
            if cost + inc[j] > bound + 1e-6:
                break
            r = rows[j]
            use = vis[r, :, None]
            recurse(
                mask ^ int(bits[r]),
                cost + inc[j],
                path + [r],
                np.where(use, pos[r], last),
                np.where(use, speed[j], vel),
                int(flag[r]),
                vis[r],
            )

    counts = 1 if stats is None else 2
    recurse(
        (1 << (N - 1)) - 1,
        0,
        [],
        obs[0],
        np.full((4, 2), np.nan),
        15,
        np.ones(4, dtype=bool),
    )
    if stats is not None:
        stats.update(
            nodes=nodes, found=len(paths), best=[round(v) for v, _ in sorted(paths)[:2]]
        )
    if not paths:
        return None
    E, keys = min(paths)
    ids = list(keys)
    return (
        E,
        [0] + ix[ids].tolist(),
        np.stack([obs[0], *np.where(vis[ids, :, None], pos[ids], np.nan)]),
        ORD[4][keys[-1] % 24],
    )


def metrics(solution):
    energy, order, pts, exit_indices = solution
    d = np.linalg.norm(pts[:, None, None, 0, :] - pts[None, :, 1:, :], axis=3)
    q = np.nanmin(d, axis=(0, 1)).argmin()
    sync = np.nanmin(np.diagonal(d, axis1=0, axis2=1), axis=1)
    i, j = np.unravel_index(np.nanargmin(d[:, :, q]), (N, N))
    first = "P" if i < j else NAMES[q + 1] if i > j else "tie"
    outage = []
    for k in range(4):
        seen = np.flatnonzero(np.isfinite(pts[:, k, 0]))
        ds = np.linalg.norm(np.diff(pts[seen, k], axis=0), axis=1)
        outage.append(max(ds[np.diff(seen) > 1], default=0))
    return [
        "-".join("%02d" % (j + 1) for j in order),
        NAMES[q + 1],
        NAMES[1 + sync.argmin()],
        first,
        "".join(NAMES[k] for k in exit_indices),
        NAMES[np.argmax(outage)],
    ]


def solve_scene(frames, mode="full"):
    obs = normalize(frames, mode)
    # Monotone prefix energy allows pruning. Exhaust all admissible children below a valid incumbent.
    cap = 32000
    while cap <= 10**7:
        best = assemble(obs, cap)
        if best:
            return best
        cap *= 2
    raise RuntimeError("No association")


def run(frames, mode="full"):
    return {
        f"S{i + 1:02}": metrics(solve_scene(frames[N * i : N * i + N], mode))
        for i in range(8)
    }


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/workspace")
    print(json.dumps(run(decode(root / "traffic.mp4"))))
