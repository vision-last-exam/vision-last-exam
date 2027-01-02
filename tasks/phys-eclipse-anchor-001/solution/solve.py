import numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
import cv2 as cv
from pathlib import Path
import sys, json


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def basis(c):
    u = unit(np.cross(c, [0, 0, 1]))
    return np.stack([u, np.cross(c, u), c])


def imagepos(p, X):
    # True principal point instead of tangent plane at star centroid
    D = Rot.from_rotvec(p[:3]).as_matrix()
    x = X @ D.T
    x = x[:, :2] / x[:, 2, None]
    x = x * (1 + p[4] * np.sum(x * x, axis=1, keepdims=True))
    return p[3] * (x @ np.array([[1.0, p[5]], [0.0, 1.0 + p[6]]])) + [2784, 1856]


def dirvec(p, q):
    D = Rot.from_rotvec(p[:3]).as_matrix()
    x = (
        (q - [2784, 1856])
        @ np.linalg.inv(np.array([[1.0, p[5]], [0.0, 1.0 + p[6]]]))
        / p[3]
    )
    a = x.copy()
    for i in range(7):
        a = x / (1 + p[4] * np.sum(a * a, axis=1, keepdims=True))
    return unit(np.column_stack([a, np.ones(len(a))]) @ D)


def keys(m, cen, N=50):
    g = cv.cvtColor(m, cv.COLOR_BGR2GRAY)
    h, w = g.shape
    r = cv.resize(g, (w // 3, h // 3), interpolation=cv.INTER_AREA).astype("float32")
    y0 = cv.GaussianBlur(r, (5, 5), 0.75)
    a = y0 - cv.GaussianBlur(r, (15, 15), 3)
    v, u = np.where((a == cv.dilate(a, np.ones((9, 9), "uint8"))) & (a > 1.4))
    js = np.argsort(-a[v, u])
    pts = []
    for j in js:
        x, y = u[j], v[j]
        if min(x, y) < 4 or x + 4 > r.shape[1] or y + 4 > r.shape[0]:
            continue
        b = np.clip(a[y - 3 : y + 4, x - 3 : x + 4], 0, None) ** 1.4
        X, Y = np.meshgrid(np.arange(-3, 4), np.arange(-3, 4))
        du, dv = (b * X).sum() / b.sum(), (b * Y).sum() / b.sum()
        p = np.array(
            [
                (x + du + 0.5) * w / r.shape[1] - 0.5,
                (y + dv + 0.5) * h / r.shape[0] - 0.5,
            ]
        )
        if np.linalg.norm(p - cen) < 180 or b.sum() / b.max() < 2.2:
            continue
        pts.append(p)
        if len(pts) == N:
            break
    return np.array(pts)


def centers(m, cut=45):
    g = m[:, :, 2]
    a = (g > cut).astype("uint8")
    cs = cv.findContours(a, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)[0]
    cnt = max(cs, key=cv.contourArea)
    (u, v), sz, theta = cv.fitEllipse(cnt)
    return np.array([u, v]), np.array(sz) / 2


def first(P, Q):
    a, b = [p[:, 0] + 1j * p[:, 1] for p in (P, Q)]
    i, j = np.triu_indices(len(a), 1)
    k, l = np.triu_indices(len(b), 1)
    k, l = np.r_[k, l], np.r_[l, k]
    dx = a[i] - a[j]
    dy = b[k] - b[l]
    good = abs(dx) > 380
    t = cKDTree(np.c_[Q])
    best = 0
    for sl in range(0, len(dx), 120):
        idx = np.arange(sl, min(len(dx), sl + 120))
        idx = idx[good[idx]]
        z = dy[None, :] / dx[idx, None]
        u, v = np.where((abs(abs(z) - 1.0) < 0.015) & (abs(np.angle(z)) < 0.4))
        if not len(u):
            continue
        jam = z[u, v]
        move = b[k[v]] - jam * a[i[idx[u]]]
        Y = jam[:, None] * a + move[:, None]
        d, r = t.query(np.stack([Y.real, Y.imag], 2), distance_upper_bound=12.0)
        s = np.exp(-0.5 * (d / 4.0) ** 2).sum(1)
        if s.max() > best:
            h = s.argmax()
            best = s[h]
            out = move[h], jam[h], d[h], r[h]
    return out


def sky(P, f=32000, k=3.0):
    a = np.atleast_2d(P) / f
    r = a.copy()
    for _ in range(4):
        r = a / (1 + k * np.sum(r * r, 1)[:, None])
    return unit(np.c_[r, np.ones(len(r))])


def chartfit(info, rays, absolute, mesh=720):
    axes = np.array(info["stars"])
    Z = np.stack([np.array(f["from_inertial"]) for f in info["images"]])
    M = np.stack([m for v, m in rays])
    chart = np.stack([v for v, m in rays])
    uv = chart
    base = basis(absolute)
    trial = (
        Rot.from_rotvec(
            np.arange(mesh)[:, None] * 2 * np.pi / mesh * np.array([0.0, 0.0, 1.0])
        ).as_matrix()
        @ base
    )
    out = []
    for i, v in enumerate(axes):
        # Test a star identity by rotating the sky around its known inertial direction.
        coords = uv @ basis(v).T
        if np.any(
            np.abs(
                np.linalg.norm(coords[:, :2], axis=1)
                - np.linalg.norm(unit(M)[:, None, :] @ Z @ base[:2].T, axis=-1).ravel()
            )
            > 0.019
        ):
            continue
        vec = np.einsum("sjk,jlk->sjl", coords @ trial, Z)
        P = M - vec * (vec * M).sum(-1, keepdims=True)
        radii = np.linalg.norm(P, axis=2)
        X = P + vec * np.sqrt(np.maximum(6371**2 - radii**2, 0))[:, :, None]
        costs = np.linalg.norm(X - X.mean(1, keepdims=True), axis=(1, 2)) + np.maximum(
            0, radii - 6371
        ).sum(1)
        opt = np.flatnonzero(
            (costs < np.roll(costs, -1)) & (costs <= np.roll(costs, 1)) & (costs < 1250)
        )

        def res(y):
            x = y[:3]
            h = coords @ Rot.from_rotvec([0.0, 0.0, y[3]]).as_matrix() @ base
            return np.r_[
                ((unit(M - x) - np.einsum("jk,jlk->jl", h, Z)) * 32000).ravel(),
                (np.linalg.norm(x) - 6371) / 2.0,
            ]

        for j in opt:
            f = least_squares(
                res, np.r_[X[j].mean(0), j * 2 * np.pi / mesh], x_scale="jac"
            )
            if min((M - f.x[:3]) @ f.x[:3]) < 0:
                continue
            out.append((np.linalg.norm(f.fun), i, f.x[:3]))
    return sorted(out, key=lambda v: v[0])


def prepare_images(info, photos, n=70, cut=60):
    pp = []
    m = []
    for f, im in zip(info["images"], photos):
        z, sz = centers(im, cut)
        pp.append(keys(im, z, n) - f["principal"])
        m.append(z - f["principal"])
    return pp, m


def attempt(info, pp, m, ff=32000, kk=3.0, error=3.0, verbose=False):
    X = pp[1]
    A = pp[0]
    t, z, d, idx = first(X, A)
    S = sky(X, ff, kk)
    p = np.r_[-t.imag / ff, t.real / ff, np.angle(z), ff, kk, 0.0, 0.0]
    for limit in (12.0, 8.0, 5.0, error):
        selected = d < limit

        def fun(p):
            return np.r_[
                (imagepos(p, S[selected]) - [2784, 1856] - A[idx[selected]]).ravel(),
                (p[4] - kk),
                p[5:] * 120,
            ]

        p = least_squares(fun, p, loss="soft_l1").x
        d, idx = cKDTree(A).query(imagepos(p, S) - [2784, 1856])
    obs = [dirvec(p, np.array([m[0] + [2784, 1856]]))[0], sky(m[1], ff, kk)[0]]
    data = dict(stars=S[d < error], images=info["images"])
    rays = [
        (ray, np.array(f["moon"]) @ np.array(f["from_inertial"]).T)
        for f, ray in zip(info["images"], obs)
    ]
    if verbose:
        print(
            "stars",
            sum(d < error),
            "residual",
            np.median(d[d < error]),
            "positions",
            X[d < error].round(1).tolist(),
            flush=True,
        )
    return chartfit(data, rays, np.array(info["anchor"]))


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    info = json.loads((folder / "survey.json").read_text())
    imgs = [cv.imread(str(folder / f["filename"])) for f in info["images"]]
    q, m = prepare_images(info, imgs)
    ans = attempt(info, q, m)[0][2].round(4).tolist()
    (folder / "answer.json").write_text(json.dumps(dict(station=ans)))
