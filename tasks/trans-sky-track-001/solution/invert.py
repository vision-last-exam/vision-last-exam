"""Joint Earth-fixed inverse geometry for an unknown observing site."""

import csv

import numpy as np
from scipy.spatial import cKDTree

import sky as s

R = 6371.0


def records(path):
    # Normalize to the Earth-centered unit sphere. Preserve the original bin times.
    by_id = {}
    with (path / "tracks.csv").open() as file:
        for row in csv.DictReader(file):
            h, m, sec = map(int, row["utc"].split(":"))
            lat, lon = np.radians([float(row["lat_deg"]), float(row["lon_deg"])])
            by_id.setdefault(row["icao24"], []).append(
                (
                    h * 3600 + m * 60 + sec,
                    np.cos(lat) * np.cos(lon),
                    np.cos(lat) * np.sin(lon),
                    np.sin(lat),
                )
            )
    return {k: np.array(v) for k, v in sorted(by_id.items())}


def directions(v, t):
    # All measured rays share the epoch of the reference mid-exposure.
    P, L = s.precess()
    x, y, z = (v @ P.T).T
    theta = np.radians(L + 360.98564736629 * (t[:, None] + s.SPACING / 2) / 86400)
    c, d = np.cos(theta), np.sin(theta)
    return np.stack(
        [x * c + y * d, y * c - x * d, np.broadcast_to(z, (len(t), len(z)))], axis=-1
    )


def queries(data, offset):
    # Use each whole second for which the track spans the observed arc.
    # Treat each position as measured near the middle of its ten-second bin.
    for idx, p in enumerate(data.values()):
        t = np.arange(np.ceil(p[0, 0] - offset[0]), np.floor(p[-1, 0] - offset[-1]) + 1)
        if not len(t):
            continue
        q = t[:, None] + offset
        xyz = s.unit(np.stack([np.interp(q, p[:, 0], c) for c in p[:, 1:].T], axis=-1))
        yield idx, t, xyz


def candidates(data, obs, step, limit):
    frames, v = obs
    offset = frames * s.SPACING + s.SPACING / 2 - 5
    levels = np.arange(30000, 42001, step)
    # First-order model: use reported levels directly, with no station prior.
    r = R + levels * 0.0003048
    delta = r**2 - R**2
    out = []
    for idx, t, p in queries(data, offset):
        u = directions(v, t)
        dot = (u * p).sum(-1)
        # Each aircraft position r*p projects back along -u onto |o|=R.
        # Reject downward or nonintersecting rays. Use the near intersection.
        b = dot[:, None, :] * r[None, :, None]
        det = b * b - delta[None, :, None]
        ok = (b.min(-1) > 0) & (det.min(-1) >= 0)
        D = delta[None, :, None] / np.maximum(b + np.sqrt(np.maximum(det, 0)), 1e-6)
        o = r[None, :, None, None] * p[:, None, :, :] - D[..., None] * u[:, None, :, :]
        center = o.mean(2)
        var = np.square(o - center[:, :, None, :]).sum(-1).mean(-1)
        i, j = np.where(ok & (var <= limit**2))
        if len(i):
            out.append(
                np.column_stack(
                    (t[i], np.full(len(i), idx), levels[j], center[i, j], var[i, j])
                )
            )
    return np.vstack(out)


def join_sets(groups, limit):
    # State layout: time, track number, altitude, site xyz, within-pass variance.
    # Join only different tracks at the same time with mutually consistent sites.
    def points(rows):
        return np.column_stack((rows[:, 0] * (limit + 1), rows[:, 3:6]))

    order = sorted(range(len(groups)), key=lambda i: len(groups[i]))
    current = groups[order[0]][:, None, :]
    for j in order[1:]:
        other = groups[j]
        pairs = cKDTree(points(current[:, 0])).sparse_distance_matrix(
            cKDTree(points(other)), limit, output_type="ndarray"
        )
        x = current[pairs["i"]]
        y = other[pairs["j"]]
        ok = (x[:, :, 1] != y[:, None, 1]).all(1)
        ok &= (np.square(x[:, :, 3:6] - y[:, None, 3:6]).sum(-1) <= limit**2).all(1)
        current = np.concatenate((x[ok], y[ok, None, :]), axis=1)
        if {0, 1, 2} <= set(order[: current.shape[1]]):
            ii = [order.index(k) for k in range(3)]
            current = current[current[:, ii, 2].sum(1) == 114000]
    return current[:, np.argsort(order)]


def score(x):
    center = x[:, :, 3:6].mean(1)
    offset = np.square(x[:, :, 3:6] - center[:, None, :]).sum(-1)
    return np.sqrt((offset + x[:, :, 6]).mean(1))


def solve(data, observations):
    groups = [
        candidates(data, obs, 1000 if i == 3 else 2000, 2.0)
        for i, obs in enumerate(observations)
    ]
    print("Site candidates", list(map(len, groups)))
    ab = join_sets(groups[:3], 4.0)
    print(
        "Without C",
        len(ab),
        "minutes",
        len(np.unique(ab[:, 0, 0] // 60)),
        "lowest RMS in",
        s.hhmm(ab[score(ab).argmin(), 0, 0]),
    )
    x = join_sets(groups, 4.0)
    costs = score(x)
    best = x[costs.argmin()]
    print(
        "Joint hypotheses",
        len(x),
        "range",
        x[:, 0, 0].min(),
        x[:, 0, 0].max(),
        "RMS km",
        costs.min(),
    )
    print("Ordered ID sets", len(np.unique(x[:, :, 1], axis=0)))
    other = (x[:, :3, 2] != best[:3, 2]).any(axis=1)
    within = np.sqrt(x[:, :3, 6].mean(axis=1))
    print(
        "Other heights best RMS",
        costs[other].min(),
        "within-pass RMS for selected vs other levels",
        within[~other].min(),
        within[other].min(),
    )
    print("Best fit (fourth height is an unscored nuisance estimate)", best)
    names = list(data)
    return best[0, 0], [(names[int(row[1])], int(row[2])) for row in best]
