"""Test fixed rotation estimates against withheld extensions of observed tracks."""

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares


def norm(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def solve(data, w, focus=185, orientation=(0.03, 0.05, 0.08), fixed=True):
    omega = Rotation.from_rotvec(orientation).inv().apply(w)
    # Quadratic translation of the centre in units of the orbit radius
    p = np.array([[-1.39, -9.56, 20.6], [0.53, 0.82, -8.1], [0.0, 0.0, 0.0]])

    def positions(x, tt):
        return np.c_[np.ones(len(tt)), tt / 100.0, (tt / 100.0) ** 2] @ x[:9].reshape(
            3, 3
        )

    def predict(x, points):
        t = points[:, 1]
        v = norm(x[9:-3].reshape(-1, 3))[points[:, 0].astype(int)]
        rot = Rotation.from_rotvec(t[:, None] * (omega if fixed else x[-3:]) * 0.002)
        y = positions(x, t) + rot.apply(v)
        return y[:, :2] / y[:, 2, None] * focus + [40, 160]

    t = data[:, 1]
    C = positions(p.ravel(), t)
    u = norm(np.c_[(data[:, 2:] - [40, 160]) / focus, np.ones(len(data))])
    d = (u * C).sum(1)
    r = u * (d - np.sqrt(np.maximum(0.0, 1.0 + d * d - (C * C).sum(1))))[:, None] - C
    a = Rotation.from_rotvec(-t[:, None] * omega * 0.002).apply(r)
    v = norm(np.stack([a[data[:, 0] == i].mean(0) for i in np.unique(data[:, 0])]))

    def residual(x):
        return np.r_[
            (predict(x, data) - data[:, 2:]).ravel(),
            np.linalg.norm(x[9:-3].reshape(-1, 3), axis=1) - 1,
        ]

    init = np.r_[p.ravel(), v.ravel(), omega]
    out = least_squares(residual, init, loss="soft_l1", f_scale=0.4, max_nfev=100)

    def error(points):
        return float(np.sqrt(np.mean((predict(out.x, points) - points[:, 2:]) ** 2)))

    return error, Rotation.from_rotvec(orientation).apply(out.x[-3:])


if __name__ == "__main__":
    a, c = [np.loadtxt("authoring/tracks_" + k + ".csv", delimiter=",") for k in "ac"]
    long = a[(a[:, 0] == 6) & (a[:, 1] >= 88)]
    side = a[(a[:, 0] == 1) & (a[:, 1] >= 43)]
    long[:, 0] = 1
    side[:, 0] = 2
    more = np.vstack([long, side])
    for label, s in [("short", c), ("extended", np.vstack([c, more])), ("other", a)]:
        print(label, len(s))
        for w in (
            [11.2, 0.6, -6.8],
            [11.9, 0.1, -8.1],
            [12.8, 0.3, -8.3],
            [12.0, -0.04, -8.3],
            [11.980275, -0.098962, -8.164715],
        ):
            err, u = solve(s, w)
            print(
                np.round(w, 3),
                "fit",
                round(err(s), 4),
                "extra",
                np.round([err(long), err(side)], 4) if label != "other" else None,
            )
        for focus in (170, 185, 200):
            err, u = solve(s, [12.0, 0.0, -8.0], focus=focus, fixed=False)
            print(
                "free",
                focus,
                u.round(3),
                round(err(s), 4),
                np.round([err(long), err(side)], 4) if label != "other" else None,
            )
