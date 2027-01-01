"""Track the visible backpack markers and remove the unknown fixed back point by centering."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation, Slerp


def projlocal(X, cams):
    return np.stack([((X - c["P"]) @ c["U"].T) for c in cams])


def repro(X, cams):
    return np.stack(
        [
            z[:, :2] / z[:, 2:] * c["f"] + c["o"]
            for z, c in zip(projlocal(X, cams), cams)
        ]
    )


def observe(img, pts, delta=7):
    XY = []
    for f, p in zip(img, pts):
        y, x = np.mgrid[-delta : delta + 1, -delta : delta + 1]
        x = p[:, 0, None, None].round().astype(int) + x
        y = p[:, 1, None, None].round().astype(int) + y
        score = (
            f[y.clip(0, f.shape[0] - 1), x.clip(0, f.shape[1] - 1)]
            - ((x - p[:, 0, None, None]) ** 2 + (y - p[:, 1, None, None]) ** 2) * 0.39
        )
        w = np.exp((score - score.max((1, 2), keepdims=True)) / 2)
        v = np.stack([(w * z).sum((1, 2)) / w.sum((1, 2)) for z in [x, y]], 1)
        XY.append(np.c_[v, np.clip((score.max((1, 2)) - 4) / 15, 0, 1)])
    return np.stack(XY)


def fast(img):
    x = img[:, :, :, 1].astype("float32")
    h = gaussian_filter(x, (0, 3, 3))
    f = gaussian_filter(x, (0, 0.95, 0.95))
    return (f - h) - np.maximum(h - 69, 0) * 0.9


def along(cams, shape, B, first, frames, sigma=1.5, acc=0.75):
    state = first.copy()
    z = [state]
    for j in range(1, len(frames)):
        # Damped extrapolation keeps the window on the same spot through fast motion.
        prior = state.copy()
        if j > 1:
            prior += acc * (state - z[-2])
        M = shape @ B[j].T

        def look(a):
            return repro(M + a, cams)

        # The near-side edge obscures the inner two markers in the left camera.
        obs = observe(frames[j], look(prior))
        obs[0, 2:, 2] = 0

        def obj(v):
            return np.r_[
                ((look(v) - obs[:, :, :2]) * obs[:, :, 2:]).ravel(),
                (v - prior) / np.array([6, 6, 5]),
            ]

        state = least_squares(obj, prior, loss="soft_l1", f_scale=sigma, max_nfev=8).x
        z.append(state)
    return np.array(z)


def collapse(B, P, H, T):
    a = B.transpose(0, 2, 1)
    R = a @ H
    t = np.einsum("nij,nj->ni", a, T - P)
    e = (R - R.mean(0)).reshape(-1, 3)
    return np.linalg.lstsq(e, -(t - t.mean(0)).ravel(), rcond=None)[0]


def head_rays(views, floor=122, depth=21):
    # Lower tip cutoff follows the top of the silhouette
    angles = np.radians(np.arange(-80, 81, 5))
    dirs = np.c_[np.sin(angles), -np.cos(angles)]
    rows = []
    for left, right in views:
        v = []
        for img in (left, right):
            y, x = np.where(img[:140, 60:-60, 1] < floor)
            q = y < y.min() + depth
            x = x[q] + 60
            y = y[q]
            v.append((np.c_[x, y] @ dirs.T).max(0))
        rows.append(v)
    return np.stack(rows), dirs


def head3(cams, observed, dirs, shape, angles, pos0, maxangle=40, cal=True):
    use = np.abs(dirs[:, 0]) < np.sin(np.radians(maxangle + 0.1))
    dirs = dirs[use]
    obs = observed[:, :, use]
    off = shape @ angles.transpose(0, 2, 1)

    # A supporting line in the image expands to a plane in space.
    def system(obs):
        rows = []
        v = []
        for i, c in enumerate(cams):
            coeff = (obs[:, i] - dirs @ c["o"]) / c["f"]
            n = dirs @ c["U"][:2] - coeff[:, :, None] * c["U"][2]
            b = n @ c["P"] - (n @ off.transpose(0, 2, 1)).max(2)
            rows.append(n)
            v.append(b)
        return np.concatenate(rows, axis=1), np.concatenate(v, axis=1)

    if cal:
        k = []
        for i, c in enumerate(cams):
            y = (off[0] + pos0 - c["P"]) @ c["U"].T
            m = y[:, :2] / y[:, 2:] * c["f"] + c["o"]
            k.append((m @ dirs.T).max(0) - obs[0, i])
        obs = obs + np.array(k)
    N, v = system(obs)
    return (np.linalg.pinv(N) @ v[:, :, None])[:, :, 0]


def estimate(
    cams, frames, H, shape, keys, positions, limit=60, th=122, band=21, kernel=0.5
):
    obs, dv = head_rays(frames, th, band)
    z = head3(cams, obs, dv, shape, H, positions[0], limit)
    # Projected feathers and bill distort the silhouette differently with head direction.
    diff = np.linalg.norm(H[:, None] - H[keys][None], axis=(2, 3))
    w = np.exp(-(diff**2) / kernel)
    q = z - (w / w.sum(1, keepdims=True)) @ (z[keys] - positions)
    q[keys] = positions
    return q


def solve(path):
    a = json.loads((path / "rig.json").read_text())
    cams = [{k: np.asarray(v) for k, v in c.items()} for c in a["cameras"]]
    head = np.array(a["head"])
    n = len(head)
    cap = cv.VideoCapture(str(path / "stereo.mp4"))
    imgs = np.stack([cap.read()[1] for _ in range(n)])
    frames = np.stack([fast(half) for half in np.split(imgs, 2, axis=2)], 1)
    # Interpolate on SO(3) to carry the marker pattern through the missing samples.
    w = np.array(a["attitudes"])
    B = Slerp(w[:, 0], Rotation.from_quat(w[:, 1:]))(np.arange(n)).as_matrix()
    X = along(cams, np.array(a["markers"]), B, np.array(a["initial_mm"]), frames)
    H = Rotation.from_quat(head[:, :4]).as_matrix()
    fixes = np.array(a["fixes"])
    view = np.stack(np.split(imgs, 2, axis=2), axis=1)
    origins = estimate(
        cams,
        view,
        H,
        np.array(a["head_markers"]),
        fixes[:, 0].astype(int),
        fixes[:, 1:],
    )
    # trace(R_i.T R_j) = 1 + 2 cos(angle). Test both ORIGINAL neighbours.
    jump = np.einsum("nij,nij->n", H[1:], H[:-1]) < 1.0
    ok = ~np.r_[False, jump[:-1] & jump[1:], False]
    return collapse(B[ok], X[ok], H[ok], origins[ok])


if __name__ == "__main__":
    path = Path(sys.argv[1])
    (path / "answer.json").write_text(json.dumps({"mm": solve(path).tolist()}))
