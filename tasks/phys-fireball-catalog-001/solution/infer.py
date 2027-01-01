from pathlib import Path
import numpy as np, json, sys
import scipy.signal as sig
from scipy.ndimage import map_coordinates
from PIL import Image
import itertools
from functools import lru_cache

root = Path(sys.argv[1])


def setup():
    return json.loads((root / "survey.json").read_text())


def lla(pos, obs):
    a, b, c = np.array(pos) - np.array(obs)
    return np.array([b * np.cos(np.deg2rad(obs[0])) * 111.32, a * 111.1, c])


def arrive(x, s, band=(1.0, 10.0), fs=100, vs=0.35):
    q = sig.sosfiltfilt(sig.butter(3, band, btype="bandpass", fs=fs, output="sos"), x)
    q /= np.maximum(q.std(axis=-1, keepdims=True), 1e-9)
    angles = np.arange(360) * np.pi / 180
    speed = np.arange(vs, 0.58, 0.0025)
    waves = (
        fs
        * (np.column_stack((np.sin(angles), np.cos(angles))) @ s.T)[:, None, :]
        / speed[None, :, None]
    )
    total = np.zeros(waves.shape[:2])
    for i, j in itertools.combinations(range(4), 2):
        z = sig.correlate(q[j], q[i], mode="full", method="fft") / q.shape[1]
        total += (
            np.interp(
                waves[:, :, i] - waves[:, :, j], np.arange(len(z)) - q.shape[1] + 1, z
            )
            / 6
        )
    k = np.argmax(total, axis=1)
    return total.max(1), speed[k]


def estimate(label, survey):
    m = np.loadtxt(root / (label + ".csv"), delimiter=",").T
    sites = survey["array"]
    s = np.stack([lla(v, sites[0])[:2] for v in sites])
    pool = []
    for band in (
        (0.5, 4.0),
        (1.0, 8.0),
        (2.0, 12.0),
    ):
        val, speed = arrive(m.astype(float), s, band)
        a = int(val.argmax())
        pool.append((a, round(float(speed[a]), 3), round(float(val[a]), 3)))
    # Keep the most coherent airwave peak across the three scales.
    return max(pool, key=lambda v: v[2])


@lru_cache(maxsize=32)
def calibration(label):
    return np.loadtxt(root / (label + ".csv"), delimiter=",").reshape(16, 21, 3)


def imagepoint(label, p):
    grid = calibration(label)
    x, y = np.clip(p, [0, 0], [639, 479])
    ray = np.array(
        [
            map_coordinates(g, [[y / 32], [x / 32]], order=1)[0]
            for g in grid.transpose(2, 0, 1)
        ]
    )
    return ray / np.linalg.norm(ray)


def horizontal(a):
    return np.arctan2(a[..., 0], a[..., 1]) * 180 / np.pi % 360


def candidates():
    # Approximate point near a flare or on a luminous streak (pixels from image origin).
    pts = [
        [532, 234],
        [398, 474],
        [499, 244],
        [98, 119],
        [208, 416],
        [541, 240],
        [486, 368],
        [116, 161],
        [404, 421],
        [283, 379],
        [120, 389],
        [141, 72],
        [436, 436],
        [143, 367],
        [446, 211],
        [216, 392],
        [148, 327],
    ]
    alt = [[145, 357], [145, 453], [276, 315], [442, 204]]
    return np.asarray(pts + alt, float), np.r_[np.arange(len(pts)), [2, 6, 15, 12]]


def groupinfo(survey, pts, idx):
    labels = list(survey["cameras"])
    station = np.array(list(survey["cameras"].values()))[idx]
    st = np.stack([lla(survey["station"][n], survey["array"][0]) for n in station])
    ray = np.stack([imagepoint(labels[k], p) for k, p in zip(idx, pts)])
    dirs = np.eye(3)[None, :, :] - ray[:, :, None] * ray[:, None, :]
    groups = []
    for ids in itertools.product(
        *[[None] + list(np.flatnonzero(station == n)) for n in sorted(set(station))]
    ):
        which = [i for i in ids if i is not None]
        if len(which) < 2:
            continue
        groups.append(which)
    M = np.zeros((len(groups), len(pts)))
    for j, g in enumerate(groups):
        M[j, g] = 1
    left = (M @ dirs.reshape(len(pts), 9)).reshape(-1, 3, 3)
    b = (dirs @ st[:, :, None]).squeeze(-1)
    rhs = M @ b
    squared = M @ np.sum(st * b, 1)
    return groups, left, rhs, squared, M


def hypotheses(survey, waves, pts, idx, azerr=7, spread=0.10, locerr=4, celerity=0.31):
    choices = []
    groups, left, b, y, M = groupinfo(survey, pts, idx)
    # Linearized orthogonal distance to each camera ray, azimuth plane and slant sphere.
    for e, (k, dt) in enumerate(survey["delay_seconds"].items()):
        r = dt * celerity
        az = np.deg2rad(waves[k][0])
        h = np.array([np.sin(az), np.cos(az), 0])
        t = np.array([np.cos(az), -np.sin(az), 0])
        u = np.array([0.0, 0.0, 1.0])
        z0 = np.minimum(84.0, 0.82 * r)
        # Initial vector to a typical meteor height.
        m0 = z0 * u + np.sqrt(r * r - z0 * z0) * h
        est = np.broadcast_to(m0, left.shape[:2])
        for _ in range(5):
            v = est / np.linalg.norm(est, axis=1, keepdims=True).clip(10)
            hor = np.linalg.norm(est[:, :2], axis=1).clip(30)
            regular = (
                (v[:, :, None] * v[:, None, :]) / (spread * r) ** 2
                + np.outer(t, t)[None, :, :]
                / (hor * np.deg2rad(azerr))[:, None, None] ** 2
                + np.outer(u, u) / 22**2
            )
            a = left / (locerr**2) + regular
            f = b / (locerr**2) + v / (spread**2 * r) + 84 * u / 22**2
            est = np.linalg.solve(a, f[:, :, None]).squeeze(-1)
        dist = np.linalg.norm(est, axis=1)
        fromimage = (
            np.sum(est * (left @ est[:, :, None]).squeeze(-1), axis=1)
            - 2 * np.sum(b * est, axis=1)
            + y
        )
        delta = (horizontal(est) - waves[k][0] + 180) % 360 - 180
        losses = (
            fromimage / locerr**2
            + (delta / azerr) ** 2
            + ((dist - r) / (r * spread)) ** 2
            + ((est[:, 2] - 84) / 22) ** 2
        )
        # One best candidate per set of sky IDs.
        book = {}
        for j in np.flatnonzero(losses < 160):
            group = tuple(sorted(int(i) for i in idx[groups[j]]))
            if group not in book or losses[j] < book[group][0]:
                book[group] = (
                    float(losses[j]),
                    e,
                    group,
                    tuple(int(i) for i in groups[j]),
                    est[j],
                    fromimage[j],
                )
        choices.extend(book.values())
    return choices


def assignment(choices, forbid=None):
    if not choices:
        return None, None, None
    from scipy.optimize import Bounds, LinearConstraint, milp

    mat = np.zeros((23, len(choices)))
    for j, (_, e, group, *_) in enumerate(choices):
        mat[e, j] = 1
        mat[[6 + i for i in group], j] = 1
    constraint = [LinearConstraint(mat, 1, 1)]
    if forbid is not None:
        mask = np.zeros(len(choices))
        mask[forbid] = 1
        constraint.append(LinearConstraint(mask, 0, 5))
    res = milp(
        [c[0] for c in choices],
        integrality=1,
        bounds=Bounds(0, 1),
        constraints=constraint,
        options={"mip_rel_gap": 0.0},
    )
    if not res.success:
        return None, None, None
    keep = list(np.flatnonzero(res.x > 0.5))
    ans = ["-"] * 17
    for j in keep:
        for i in choices[j][2]:
            ans[i] = "ABCDEF"[choices[j][1]]
    return "".join(ans), res.fun, keep


def blocks():
    from scipy.cluster.hierarchy import linkage, cut_tree

    labels = [f"S{i:02d}" for i in range(1, 18)]
    data = np.stack([calibration(s).ravel() for s in labels])
    t = linkage(data, method="complete")
    groups = cut_tree(t, n_clusters=6).ravel()
    print("Calibration distances", np.round(t[:, 2], 3))
    print("Epochs", groups + 1, flush=True)
    return groups


def partitions(groups):
    # Enumerate five sites for six calibration epochs with one repeated site.
    for a, b in itertools.combinations(range(6), 2):
        x = groups.copy()
        x[x == b] = a
        x[x > b] -= 1
        for pi in itertools.permutations("12345"):
            yield "".join(pi[i] for i in x)


def with_sites(public, sites):
    return dict(public, cameras={f"S{i + 1:02d}": s for i, s in enumerate(sites)})


def rank(public, waves, pts, idx, groups):
    records = []
    best = float("inf")
    second = float("inf")
    for j, sites in enumerate(partitions(groups)):
        survey = with_sites(public, sites)
        q = hypotheses(survey, waves, pts, idx)
        # Sum of best event-wise fits ignoring coverage is a lower bound.
        costs = [float("inf")] * 6
        for v, e, *_ in q:
            costs[e] = min(costs[e], v)
        if sum(costs) > second:
            continue
        ans, x, b = assignment(q)
        if b is None:
            continue
        records.append((x, sites, ans))
        best, second = sorted([best, second, x])[:2]
        if x == best:
            print("incumbent", j + 1, round(x, 6), sites, ans, flush=True)
    return sorted(records)


if __name__ == "__main__":
    original = setup()
    waves = {k: estimate(k, original) for k in original["delay_seconds"]}
    print(waves, flush=True)
    pts, idx = candidates()
    records = rank(original, waves, pts, idx, blocks())
    print("Best fit and alternative site map", records[:2])
    _, sites, ans = records[0]
    survey = with_sites(original, sites)
    choices = hypotheses(survey, waves, pts, idx)
    ans, cost, selected = assignment(choices)
    for j in selected:
        score, e, group, points, x, loss = choices[j]
        print(
            e,
            [i + 1 for i in group],
            points,
            round(score, 2),
            np.round(x, 2),
            np.round(horizontal(x), 1),
            np.round(np.linalg.norm(x), 1),
        )
    print("Next event partition for these sites", assignment(choices, selected)[:2])
    if "--write" in sys.argv:
        (root / "answer.json").write_text(
            json.dumps({"association": ans, "sites": sites}) + "\n"
        )
