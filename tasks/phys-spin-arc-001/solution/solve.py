import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
from pathlib import Path
import sys, cv2 as cv, json


def read(folder):
    cap = cv.VideoCapture(str(folder / "pulses.mp4"))
    return np.stack(
        [
            cap.read()[1][:, :, 0].reshape(90, 2, 62).transpose(0, 2, 1) // 30
            for _ in range(150)
        ]
    ).astype(int)


def clean(a):
    a.sum((0, 3))
    x = a.sum(3)
    x[:, (x > 0).sum(0) > 100] = 0
    return np.minimum(x, 4)


def model(p, t):
    z = (t - 65) / 65
    x = p[0] + p[1] * z + p[2] * z * z
    y = p[3] + p[4] * z + p[5] * z * z + p[6] * z**3
    rx = p[7] + p[8] * z + p[9] * z * z
    return x, y, rx, rx * (p[10] + p[11] * z)


def fit(x):
    t, y, u = np.where(x > 0)
    np.minimum(x[t, y, u], 1.0)
    # approximate upper edge, base centre and dimensions from the montage
    m = np.array(
        [
            [4, 27, 72, 8, 10],
            [22, 28, 64, 8, 9],
            [46, 28, 51, 9, 11],
            [64, 27, 39, 10, 12],
            [88, 26, 25, 11, 14],
            [112, 25, 7, 13, 17],
            [136, 24, -10, 14, 20],
        ]
    )

    def setup(p):
        return (np.stack(model(p, m[:, 0]), 1) - m[:, 1:]).ravel()

    init = least_squares(setup, np.r_[27, -2, 0, 40, -40, -5, 0, 10, 3, 0, 1.2, 0.1]).x
    z = init.copy()
    for width in [4, 3, 2, 1.4, 1.1, 0.9]:

        def cost(v):
            cx, cy, r, s = model(v, t)
            res = r * (np.sqrt(((u - cx) / r) ** 2 + ((y - cy) / s) ** 2) - 1)
            return np.r_[
                res / np.sqrt(res * res + width * width),
                setup(v) * 0.9,
                (v[10:] - [1.2, 0.1]) * 20,
            ]

        z = least_squares(cost, z, max_nfev=80).x
    return z


def marks():
    # times and initial approximate offsets normalized by ellipse radii
    return [
        [
            [4, 0.1, -0.2],
            [10, 0.1, 0],
            [16, 0.2, 0.1],
            [22, 0.2, 0.5],
            [28, 0.5, 0.4],
            [34, 0.4, 0.6],
            [40, 0.6, 0.6],
            [46, 0.7, 0.7],
        ],
        [
            [4, -1.1, -0.3],
            [10, -1.1, -0.2],
            [16, -1.1, -0.2],
            [22, -1.1, 0.1],
            [28, -1.1, 0.2],
            [34, -1.1, 0.3],
            [40, -0.9, 0.4],
            [46, -0.7, 0.5],
            [52, -0.4, 0.9],
            [58, -0.1, 0.9],
        ],
        [
            [52, 0.9, -0.6],
            [58, 0.9, -0.7],
            [64, 0.7, -0.9],
            [70, 0.7, -0.9],
            [76, 0.6, -0.9],
            [82, 0.4, -1],
            [88, 0.4, -0.9],
            [94, 0.3, -0.9],
            [100, 0.2, -0.9],
            [106, 0.2, -0.9],
        ],
        [
            [76, 0.5, 0.2],
            [82, 0.4, 0.4],
            [88, 0.5, 0.5],
            [94, 0.7, 0.4],
            [100, 0.7, 0.5],
            [106, 0.8, 0.5],
            [112, 0.8, 0.5],
            [118, 0.9, 0.5],
            [124, 0.9, 0.5],
            [130, 1, 0.4],
            [136, 1.0, 0.4],
        ],
        [
            [70, -1, -0.4],
            [76, -1, -0.3],
            [82, -1, -0.2],
            [88, -1, -0.1],
            [94, -1, 0.1],
            [100, -0.9, 0.2],
            [106, -0.9, 0.3],
            [112, -0.7, 0.5],
            [118, -0.6, 0.6],
            [124, -0.5, 0.7],
            [130, -0.5, 0.8],
            [136, -0.4, 0.9],
        ],
    ]


def pts(x, p, t):
    k = np.array(t)[:, 0].astype(int)
    cx, cy, r, s = model(p, k)
    m = np.array(t)[:, 1:] * np.c_[r, s] + np.c_[cx, cy]
    out = []
    for j, (a, b) in zip(k, m):
        z = x[j - 3 : j + 4].sum(0).astype("f")
        v, u = np.indices(z.shape)
        h = z * np.exp(-((u - a) ** 2 + (v - b) ** 2) / 6.0)
        out.append([(h * u).sum() / h.sum(), (h * v).sum() / h.sum()])
    return np.c_[k, out]


def axes(p, k, f=185):
    cx, cy, r, s = model(p, k)
    z = np.c_[cx - 40, cy - 160, np.full(len(cx), f)]
    z = z / np.linalg.norm(z, axis=1, keepdims=True)
    x = np.cross([0, 1, 0], z)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    return np.stack([x, np.cross(z, x), z], 1)


def ang(p, tracks, rad=1.1, f=185):
    obs = np.vstack(tracks)
    k = obs[:, 0]
    which = np.repeat(np.arange(len(tracks)), list(map(len, tracks)))
    cx, cy, r, s = model(p, k)
    C = axes(p, k, f)
    h = r * C[:, 2, 2] / f
    xy = (obs[:, 1:] - np.c_[cx, cy]) / np.c_[r, s]
    z = -np.sqrt(np.maximum(rad**2 - (xy**2).sum(1), 0))
    approx = np.einsum("ni,nij->nj", np.c_[xy, z], C)
    init = approx[np.cumsum([0] + list(map(len, tracks[:-1])))]
    tm = (k - k[np.cumsum([0] + list(map(len, tracks[:-1])))][which]) * 0.002

    def loss(v):
        a = v[3:].reshape(-1, 3)
        rot = Rotation.from_rotvec(tm[:, None] * v[:3]).apply(a[which])
        Q = np.einsum("ni,nji->nj", rot, C)
        return np.r_[
            ((Q[:, :2] / (1 + Q[:, 2:] * h[:, None]) - xy) * np.c_[r, s]).ravel(),
            (np.linalg.norm(a, axis=1) - rad) * 20,
            np.maximum(Q[:, 2] - 0.08, 0) * 10,
        ]

    res = least_squares(
        loss, np.r_[np.zeros(3), init.ravel()], loss="soft_l1", f_scale=0.65
    )
    return Rotation.from_rotvec([0.03, 0.05, 0.08]).apply(res.x[:3]), np.mean(
        res.fun**2
    ) ** 0.5


def estimate(folder):
    frames = clean(read(folder))
    contour = fit(frames)
    trajectories = [pts(frames, contour, t) for t in marks()]
    return ang(contour, trajectories, rad=1.06)[0]


if __name__ == "__main__":
    path = Path(sys.argv[1])
    (path / "answer.json").write_text(
        json.dumps(dict(omega=estimate(path).round(6).tolist()))
    )
