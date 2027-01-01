from pathlib import Path
import json, sys, cv2 as cv, numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial.distance import cdist
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.optimize import minimize

src = Path("environment/assets")
P = np.loadtxt(src / "tracers.csv", skiprows=1, delimiter=",")[:, :3]
views = np.stack([cv.imread(str(src / f"view{j:02}.png"), -1) for j in (0, 8)])
ang = 8 * np.pi / 17
AX = np.array([[1, 0, 0], [np.cos(ang), np.sin(ang), 0], [0, 0, 1.0]])
u = np.arange(-28, 29, 2)
pts = np.stack(np.meshgrid(u, u, u), axis=-1).reshape(-1, 3)
pts = pts[np.linalg.norm(pts, axis=1) <= 28]


def prepare(arr, w):
    maps = gaussian_filter(arr.astype(float), (0, 1, 1)) - gaussian_filter(
        arr.astype(float), (0, w, w)
    )
    return maps / np.std(maps[:, :, 28:-28], axis=(1, 2), keepdims=True)


def best(rot, maps, weight):
    q = P @ Rotation.from_quat(rot).as_matrix().T

    def read(v):
        vals = 175.5 + 2 * ((q + v) @ AX.T)
        return np.stack(
            [
                map_coordinates(m, vals[:, [2, k]].T, order=1)
                for k, m in enumerate(maps)
            ],
            axis=1,
        )

    def loss(v):
        return -np.mean(weight @ read(v)) + max(0, np.linalg.norm(v) - 28) * 100

    # For a fixed rotation the two shifts in detector columns share the
    # same vertical shift. Evaluate each unique 2D shift then look it up.
    proj = 175.5 + 2 * q @ AX.T
    loc = (pts @ AX.T) * 2
    vals = 0.0
    for k, m in enumerate(maps):
        x, y = proj[:, k], proj[:, 2]
        # Tabulate projected weighted signal at all detector-pixel shifts.
        table = np.zeros_like(m, np.float32)
        for i in [0, 1]:
            for j in [0, 1]:
                ix = x.astype(int) + i
                iy = y.astype(int) + j
                np.add.at(
                    table, (iy, ix), (1 - abs(x - ix)) * (1 - abs(y - iy)) * weight
                )
        trim = 60
        acc = cv.matchTemplate(
            m.astype("float32"), table[trim:-trim, trim:-trim], cv.TM_CCORR
        )
        vals += map_coordinates(acc, (loc[:, [2, k]] + trim).T, order=1)
    best = min(
        (
            minimize(
                loss,
                v,
                method="Nelder-Mead",
                options={
                    "initial_simplex": np.vstack([v, v + np.eye(3) * 0.4]),
                    "maxiter": 140,
                },
            )
            for v in pts[np.argsort(-vals)[:6]]
        ),
        key=lambda h: h.fun,
    )
    return np.r_[weight @ read(best.x), best.x]


if __name__ == "__main__":
    qs = json.loads(Path("authoring/fits.json").read_text())
    n = (cdist(P, P) < 4).sum(1)
    for k in [8, 10, 12, 14, 16]:
        maps = prepare(views, k)
        for a in [0, 0.5, 0.65, 1]:
            w = n ** (-float(a))
            w /= w.sum()
            print(
                k,
                a,
                {i: best(q, maps, w).round(4).tolist() for i, q in qs.items()},
                flush=True,
            )
