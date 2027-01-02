import sys, json, itertools
from pathlib import Path
from scipy.spatial import cKDTree
import cv2 as cv, numpy as np


def load(f):
    cams = json.loads((f / "cameras.json").read_text())
    for k, a in cams.items():
        for n in ("peak", "frame", "mean"):
            a[n] = cv.imread(str(f / (k + "_" + n + ".png")), cv.IMREAD_GRAYSCALE)
    return list(cams.values())


def bearing(c, cam):
    p = cam["lens"]
    a = (c - p[:2]) / 900.0
    a[:, 0] += p[2] * a[:, 1]
    a[:, 1] *= p[3]
    r = (a * a).sum(1)
    v = np.c_[a * np.polyval(p[4:][::-1], r)[:, None], np.ones(len(a))]
    return (v / np.linalg.norm(v, axis=1)[:, None]) @ np.array(
        cam.get("rotation", np.eye(3))
    ).T


def stars(cam, cut=4):
    u = cam["mean"].astype(float)
    f = u - cv.GaussianBlur(u, (17, 17), 4)
    g = cv.GaussianBlur(u, (5, 5), 0.85) - cv.GaussianBlur(u, (17, 17), 4)
    y, x = np.where((g > 1.5) & (g == cv.dilate(g, np.ones((9, 9), np.uint8))))
    ix = np.argsort(-g[y, x])
    out = []
    for j in ix[:950]:
        a, b = x[j], y[j]
        if min(a, b, 1279 - a, 719 - b) < 4:
            continue
        Z = np.clip(g[b - 3 : b + 4, a - 3 : a + 4], 0, None) ** 1.5
        off = np.arange(-3, 4)
        v = f[b - 2 : b + 3, a - 2 : a + 3]
        n = np.sum(v > v.max() * 0.25)
        if 3 <= n <= 20 and v.max() > cut:
            out.append([a + Z.sum(0) @ off / Z.sum(), b + Z.sum(1) @ off / Z.sum()])
    return bearing(np.array(out), cam)


def tri(P):
    T = np.array(list(itertools.combinations(np.arange(len(P)), 3)))
    a = np.linalg.norm(P[T[:, [1, 2, 0]]] - P[T[:, [2, 0, 1]]], axis=2)
    order = np.argsort(a, axis=1)
    return np.take_along_axis(T, order, axis=1), np.sort(a, axis=1)


def align(B, C, take=36):
    T, x = tri(B[:take])
    U, y = tri(C[:take])
    d, i = cKDTree(x).query(y)
    top = np.argsort(d)[:150]
    src = C[U[top]]
    dst = B[T[i[top]]]
    q, _, r = np.linalg.svd(src.transpose(0, 2, 1) @ dst)
    g = q @ r
    g = g[np.linalg.det(g) > 0]
    distance = cKDTree(B[:120]).query(C[:100] @ g)[0]
    H = g[np.argmax((distance < 0.003).sum(1))]
    for eps in [0.004, 0.0025, 0.0018, 0.0013]:
        err, ix = cKDTree(B).query(C @ H)
        ok = err < eps
        q, _, r = np.linalg.svd(C[ok].T @ B[ix[ok]])
        H = q @ r
    assert np.linalg.det(H) > 0.99
    return H.T, int(ok.sum())


def track(cam, level=190, q=0.8):
    # Saturation spreads the signal behind the moving head of the trail.
    m = cam["peak"].astype(float)
    y, x = np.where(m > level)
    j = cam["frame"][y, x]
    T = []
    pos = []
    for k in np.unique(j):
        xy = np.c_[x[j == k], y[j == k]]
        med = np.median(xy, 0)
        xy = xy[np.linalg.norm(xy - med, axis=1) < 60]
        if len(xy) >= 3:
            T.append(k / 25.0 + cam["start"])
            pos.append(xy)
    T = np.array(T)
    mid = np.array([np.median(x, 0) for x in pos])
    sign = np.sign((T - T.mean()) @ mid)
    inside = (T >= 6.9) & (T < 12)
    u = np.array(
        [
            [np.quantile(o[:, i], q if sign[i] > 0 else 1 - q) for i in range(2)]
            for o in pos
        ]
    )
    return T[inside], bearing(u[inside], cam)


def position(cams, tracks, lo=7.0, hi=11.9):
    def interp(track):
        t, v = track
        u = np.array([np.interp(np.arange(lo, hi, 0.04), t, y) for y in v.T]).T
        return u / np.linalg.norm(u, axis=1)[:, None]

    U, V, W = map(interp, tracks)
    a, b = [np.array(x["origin"]) for x in cams[:2]]
    H = np.stack([U, -V], axis=-1)
    L = np.linalg.pinv(H) @ (b - a)
    x = a + U * L[:, 0, None]
    y = b + V * L[:, 1, None]
    P = (x + y) / 2
    M = np.eye(3)[None, :, :] - W[:, :, None] * W[:, None, :]
    return np.linalg.lstsq(
        M.reshape(-1, 3), np.einsum("ijk,ik->ij", M, P).ravel(), rcond=None
    )[0]


def pair_basis(Z, p):
    a, b = Z[p].transpose(1, 0, 2)
    u = a + b
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = a - b
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return np.stack([u, v, np.cross(u, v)], axis=2)


def proposals(A, C, count, tol):
    pairs = np.array(list(itertools.combinations(range(count), 2)))

    def lengths(P):
        return np.linalg.norm(P[pairs[:, 0]] - P[pairs[:, 1]], axis=1)

    d, e = lengths(A), lengths(C)
    pairs = pairs[np.argsort(d)]
    d = np.sort(d)
    lo, hi = [np.searchsorted(d, e + x) for x in [-tol, tol]]
    sizes = hi - lo
    j = np.repeat(np.arange(len(e)), sizes)
    i = np.repeat(lo - np.cumsum(sizes) + sizes, sizes) + np.arange(len(j))
    X = pair_basis(A, pairs[i])
    Y = pair_basis(C, np.array(list(itertools.combinations(range(count), 2)))[j])
    return np.concatenate(
        [X @ Y.transpose(0, 2, 1), (X * [1, -1, -1]) @ Y.transpose(0, 2, 1)]
    )


def unit(Z):
    return Z / np.linalg.norm(Z, axis=-1, keepdims=True)


def direction(cam, focus):
    t, v = track(cam)
    return unit(np.stack([np.interp(focus, t, b) for b in v.T], axis=1))


def findpose(cams, top=52, tol=0.0018, eps=0.0021):
    A, B, C = map(stars, cams)
    R, _ = align(B, C)
    guess = proposals(A, C, top, tol)
    base = np.array(cams[1]["origin"]) - cams[0]["origin"]
    focus = np.linspace(7.3, 11.6, 15)
    U = direction(cams[0], focus)
    V = direction(cams[1], focus) @ R
    W = V @ guess.transpose(0, 2, 1)
    normal = unit(np.cross(U, base))
    miss = np.abs(np.sum(normal * W, axis=-1))
    err = np.median(miss, axis=1)
    tri = np.cross(U, W)
    valid = (np.sum(tri * np.cross(U, base), axis=-1) < 0) & (
        np.sum(tri * np.cross(W, base), axis=-1) < 0
    )
    err += 1.0 - valid.mean(1)
    ix = np.argsort(err)[:200]

    G = guess[ix[0]]
    tree = cKDTree(A)
    for e in [eps + 0.0005, eps, 0.0018]:
        d, k = tree.query(C @ G.T)
        good = d < e
        a, _, b = np.linalg.svd(A[k[good]].T @ C[good])
        G = a @ b
    assert np.linalg.det(G) > 0
    cams[1]["rotation"] = G @ R.T
    cams[2]["rotation"] = G
    return int(good.sum())


def solve(f):
    cams = load(f)
    findpose(cams)
    return {"position": position(cams, [track(cam) for cam in cams]).tolist()}


if __name__ == "__main__":
    f = Path(sys.argv[1])
    (f / "answer.json").write_text(json.dumps(solve(f)))
