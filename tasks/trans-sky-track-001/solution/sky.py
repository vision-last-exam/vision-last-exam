"""Star-field calibration and measurement of visible streaks."""

from datetime import datetime, timezone
from itertools import combinations

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from scipy.spatial import cKDTree


def catalog(path):
    a = np.loadtxt(path / "stars.csv", delimiter=",", skiprows=1)
    a = a[a[:, 1].argsort()]
    ra, dec = np.radians(a[:, 2:]).T
    v = np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)]).T
    return v, a[:, 1], a[:, 0].astype(int)


def spots(seq):
    # Stars persist for successive exposures within a few pixels.
    def sharp(img):
        b = img.astype(np.float32)
        return ndi.gaussian_filter(b, 0.7) - ndi.gaussian_filter(b, 3.2)

    a = sharp(seq[1])
    w = np.minimum(
        a,
        np.minimum(
            ndi.maximum_filter(sharp(seq[0]), 7), ndi.maximum_filter(sharp(seq[2]), 7)
        ),
    )
    peak = (w > 9) & (a == ndi.maximum_filter(a, 7))
    peak[:5] = False
    peak[-70:] = False
    peak[:, :6] = False
    peak[:, -6:] = False
    y, x = np.nonzero(peak)
    q = []
    u, v = np.mgrid[-3:4, -3:4]
    for yy, xx in zip(y, x):
        z = a[yy - 3 : yy + 4, xx - 3 : xx + 4]
        p = np.maximum(0, z - z.max() * 0.13)
        if p.sum() < 1:
            continue
        dx = (p * v).sum() / p.sum()
        dy = (p * u).sum() / p.sum()
        if min(np.sum((v - dx) ** 2 * p), np.sum((u - dy) ** 2 * p)) < 0.4 * p.sum():
            continue
        q.append((w[yy, xx], xx + dx, yy + dy))
    return np.array(sorted(q, reverse=True))


def norm(x):
    return np.linalg.norm(x, axis=-1)


def unit(x):
    return x / np.maximum(norm(x)[..., None], 1e-12)


def rays(xy, par):
    # approximate radial inverse in dimensionless focal units
    f, b, c, x0, y0 = par
    xy = (np.asarray(xy) - [x0, y0]) / f
    r = norm(xy)
    theta = r * (1 + b * r**2 + c * r**4)
    return np.concatenate(
        [unit(xy) * np.sin(theta)[..., None], np.cos(theta)[..., None]], axis=-1
    )


def triangles(v):
    ijk = np.array(list(combinations(range(len(v)), 3)))
    t = v[ijk]
    d = norm(t[:, [1, 2, 0]] - t[:, [2, 0, 1]])
    keep = (d.min(axis=1) > 0.12) & (d.max(axis=1) < 1.65)
    d = d[keep]
    ijk = ijk[keep]
    return np.sort(d, axis=1), np.take_along_axis(ijk, np.argsort(d, axis=1), axis=1)


def rotations(v, w):
    a, _, c = np.linalg.svd(np.swapaxes(v, -2, -1) @ w)
    a[..., :, -1] *= np.sign(np.linalg.det(a @ c))[..., None]
    return a @ c


def seeds(v):
    d, ijk = triangles(v[:112])
    return cKDTree(d), ijk, cKDTree(v[:740])


def guess(xy, v, matcher):
    # No initial orientation. Compare triangle shape over a range of optics.
    tree, ijk, near = matcher
    out = []
    for f in range(540, 1461, 40):
        for b in (0, 0.14, 0.28):
            par = [f, b, 0, 639.5, 343.5]
            u = rays(xy[:18], par)
            dist, q = triangles(u[:9])
            links = tree.query_ball_point(dist, 0.019)
            if not any(len(x) for x in links):
                continue
            p = u[np.repeat(q, [len(x) for x in links], axis=0)]
            w = v[ijk[np.concatenate(links).astype(int)]]
            good = np.linalg.det(p) * np.linalg.det(w) > 0
            if not good.any():
                continue
            rot = rotations(p[good], w[good])
            e = near.query(u @ rot)[0]
            score = np.sum(np.maximum(1 - (e / 0.024) ** 2, 0), axis=1)
            i = score.argmax()
            out.append((float(score[i]), par, rot[i]))
    out.sort(key=lambda r: -r[0])
    other = next((s for s, p, R in out if norm((R - out[0][2]).ravel()) > 0.22), 0)
    print(
        "triangle score",
        round(out[0][0], 2),
        "vs",
        round(other, 2),
        "seed f,b",
        out[0][1][:2],
    )
    return out[0][1:]


def calibrate(seq, cat, matcher):
    from scipy.spatial.transform import Rotation

    v = cat[0]
    pts = spots(seq)[:160, 1:]
    param, R = guess(pts, v, matcher)
    tree = cKDTree(v)
    for i, thresh in enumerate([0.026, 0.017, 0.010, 0.006, 0.004, 0.003, 0.0028]):
        err, ind = tree.query(rays(pts, param) @ R)
        valid = err < thresh
        if valid.sum() < 10:
            raise RuntimeError("insufficient astrometric matches")
        X = pts[valid]
        Y = v[ind[valid]]

        def residual(z, X=X, Y=Y):
            P = z[:5]
            reg = (
                (P - [900, 0.14, 0, 639.5, 343.5]) / [350, 0.25, 0.3, 65, 50] * 0.00065
            )
            return np.r_[
                ((rays(X, P) @ Rotation.from_rotvec(z[5:]).as_matrix()) - Y).ravel(),
                reg,
            ]

        z0 = np.r_[param, Rotation.from_matrix(R).as_rotvec()]
        z = least_squares(residual, z0, loss="soft_l1", f_scale=0.0015, x_scale="jac").x
        param = z[:5]
        R = Rotation.from_rotvec(z[5:]).as_matrix()
    print(
        "stars",
        len(X),
        "of",
        len(pts),
        "median residual deg",
        round(np.median(err[valid]) * 57.3, 4),
        "optics",
        param.round(3),
    )
    return param, R


def lines(seq, contrast=39):
    # Local contrast, reject stationary points and broad cloud patches.
    n = len(seq)
    local = seq.astype(np.float32) - ndi.uniform_filter(
        seq.astype(np.float32), size=(1, 21, 21)
    )
    rows = []
    for t in range(n):
        nbr = local[[a for a in (t - 1, t + 1) if 0 <= a < n]].max(axis=0)
        mask = (local[t] > contrast) & (local[t] > ndi.maximum_filter(nbr, 3) + 17)
        mask[630:] = False
        mask = mask & (ndi.uniform_filter(mask.astype(np.float32), size=3) > 0.24)
        if not np.any(mask):
            continue
        # Connect the dotted lights, then fit principal axis only to the bright pixels.
        y, x = np.where(mask)
        box = np.s_[
            max(y.min() - 11, 0) : y.max() + 12, max(x.min() - 11, 0) : x.max() + 12
        ]
        lab, _ = ndi.label(ndi.maximum_filter(mask[box], 15))
        groups = lab[y - box[0].start, x - box[1].start]
        for index in np.unique(groups):
            pts = np.column_stack([x[groups == index], y[groups == index]])
            if len(pts) < 12:
                continue
            c = pts.mean(axis=0)
            _, s, r = np.linalg.svd(pts - c, full_matrices=False)
            if s[0] < 3.4 * s[1]:
                continue
            along = (pts - c) @ r[0]
            if np.ptp(along) < 12:
                continue
            ends = (c + np.array([along.min(), along.max()])[:, None] * r[0]).clip(
                [0, 0], [1279, 687]
            )
            rows.append((t, ends, len(pts)))
    return rows


SPACING = 10.24


def rotz(a):
    c = np.cos(a)
    s = np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def deg(a, b):
    return np.degrees(2 * np.arcsin(np.minimum(1, norm(a - b) * 0.5)))


def closest(group, cat):
    v, m, hip = cat
    bright = v[m <= 3]
    result = []
    for q in group:
        a = np.linspace(*q["sky"], 81)
        when = q["frame"] * SPACING
        sky = unit(a) @ rotz(-np.radians(when * 360 / 86164.09))
        result.append(deg(sky[:, None], bright).min(axis=0))
    distances = np.min(result, axis=0)
    order = np.argsort(distances)[:4]
    return [
        (
            int(hip[j]),
            float(distances[j]),
            group[np.argmin(np.array(result)[:, j])]["frame"],
        )
        for j in order
    ]


def summary(group):
    result = []
    for f in sorted({q["frame"] for q in group}):
        a = np.concatenate([q["sky"] for q in group if q["frame"] == f])
        i, j = np.unravel_index(np.argmin(a @ a.T), (len(a), len(a)))
        result.append((f, unit(a[i] + a[j])))
    return np.array([a[0] for a in result]), np.array([a[1] for a in result])


def hhmm(sec):
    return f"{int(sec) // 3600:02d}:{int(sec) // 60 % 60:02d}"


def precess():
    # Epoch of the observations. The difference over the search range
    # is negligible for the stellar precession matrix.
    jd = datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp() / 86400 + 2440587.5
    T = (jd - 2451545.0) / 36525
    a, b, c = np.radians(
        np.array(
            [
                2306.2181 * T + 0.30188 * T * T + 0.017998 * T**3,
                2306.2181 * T + 1.09468 * T * T + 0.018203 * T**3,
                2004.3109 * T - 0.42665 * T * T - 0.041833 * T**3,
            ]
        )
        / 3600.0
    )
    turn = np.array([[np.cos(c), 0, -np.sin(c)], [0, 1, 0], [np.sin(c), 0, np.cos(c)]])
    return rotz(b) @ turn @ rotz(a), (
        280.46061837
        + 360.98564736629 * (jd - 2451545)
        + 0.000387933 * T * T
        - T**3 / 38710000
    ) % 360
