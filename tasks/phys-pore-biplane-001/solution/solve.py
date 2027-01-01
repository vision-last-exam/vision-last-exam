import numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import minimize


def coarse(P, V, angles=34, spacing=8, trans=4, offset=0):
    # estimate the rough flow axis. The offset from bulk transport is not known
    vm = V.mean(0)
    vm = vm / np.linalg.norm(vm)
    static = Rot.align_vectors(np.array([0.0, 0.0, -1.0]), vm)[0]
    # specified directions are in local coordinates
    rings = []
    for theta in np.arange(0, angles + spacing * 0.5, spacing):
        n = max(
            1,
            int(np.ceil(2 * np.pi * np.sin(np.radians(theta)) * 180 / np.pi / spacing)),
        )
        a = np.arange(n) * 360 / n + 13 * offset
        rings.extend(
            [
                [theta * np.cos(np.radians(t)), theta * np.sin(np.radians(t)), 0]
                for t in a
            ]
        )
    b = Rot.from_rotvec(rings, degrees=True).as_matrix()
    r = Rot.from_euler(
        "z", (np.arange(0, 360, spacing) + offset)[:, None], degrees=True
    ).as_matrix()
    r = (r[:, None] @ b[None, :] @ static.as_matrix()).reshape(-1, 3, 3)
    u = np.arange(-np.ceil(27.5 / trans), np.ceil(27.5 / trans) + 1) * trans + offset
    T = np.stack(np.meshgrid(u, u, u), -1).reshape(-1, 3)
    T = T[np.linalg.norm(T, axis=1) <= 28.5] + 87.5
    return r, T


def weighted(P):
    # reduce multiple counts due to slow tracer movement
    from scipy.spatial.distance import cdist

    n = (cdist(P, P) < 4).sum(0)
    return (n**-0.65).astype("float32")


def bins(field, P, V, angles=34, spacing=8, trans=4, offset=0, sigma=2):
    r, T = coarse(P, V, angles, spacing, trans, offset)
    data = gaussian_filter(field.astype("float32"), sigma)
    dim = len(data)
    strides = np.array([1, dim, dim * dim], dtype=np.int32)
    base = np.floor(T).astype("int32") @ strides
    flat = data.ravel()
    w = weighted(P)
    top = []
    for n in range(0, len(r), 32):
        offsets = (
            np.floor(r[n : n + 32] @ P.T + 1).astype("int32").transpose(0, 2, 1)
            @ strides
        )
        # scan all translations with vectorized gathers
        scores = []
        for k in range(0, len(T), 128):
            q = flat[offsets[:, None, :] + base[None, k : k + 128, None]]
            scores.append(np.einsum("ijk,k->ij", q, w))
        cost = np.concatenate(scores, axis=1)
        inds = np.argpartition(-cost.ravel(), 15)[:15]
        top.extend(
            (float(cost[i, j]), int(i + n), int(j))
            for i, j in zip(*np.unravel_index(inds, cost.shape))
        )
    return sorted(top, reverse=True), r, T


def refine(field, P, guesses, r, T, num=12):
    w = weighted(P)
    w /= w.sum()
    pts = []
    res = []
    low = gaussian_filter(field.astype("float32"), 1.7)
    hi = gaussian_filter(field.astype("float32"), 0.65)
    for raw, i, j in guesses:
        if any(
            np.linalg.norm(T[j] - T[j0]) < 5 and np.linalg.norm(r[i] - r[i0]) < 0.3
            for i0, j0 in pts
        ):
            continue
        pts.append((i, j))

        def loss(x):
            a = Rot.from_rotvec(x[:3] / 40).as_matrix() @ r[i]
            y = P @ a.T + x[3:] + T[j]
            return -float(
                map_coordinates(data, y[:, ::-1].T, order=1, output=np.float64) @ w
            )

        x = np.zeros(6)
        for data in (low, hi):
            x = minimize(
                loss,
                x,
                method="BFGS",
                options={"maxiter": 35, "eps": 0.001, "gtol": 0.0001},
            ).x
        res.append(
            (
                loss(x),
                i,
                j,
                x[3:] + T[j],
                Rot.from_rotvec(x[:3] / 40).as_matrix() @ r[i],
            )
        )
        if len(pts) >= num:
            break
    return sorted(res, key=lambda v: v[0])


def invert(arr, first=0, step=1, width=10, sigma=1, lift=0):
    u = np.arange(-175, 176, 2)
    X, Y = np.meshgrid(u, u)
    accum = np.zeros([176, 176, 176], np.float32)
    for i in range(first, len(arr), step):
        v = arr[i].astype("float32")
        v = gaussian_filter(v, sigma) - gaussian_filter(v, width)
        v = v.reshape(176, 2, 352).mean(1)
        a = (0, 8)[i] * np.pi / 17
        x = (175.5 + np.cos(a) * X + np.sin(a) * Y + lift).round().astype(int)
        accum += v[:, x.clip(0, 351)]
    return accum / len(range(first, len(arr), step))


def bright(a):
    q = a[:, 14:-14, 14:-14]
    v = np.std(q)
    return ((a / v) + 1.3).clip(0, 3) / 3


from pathlib import Path
import sys, json
import cv2 as cv

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    views = np.stack([cv.imread(str(folder / f"view{j:02}.png"), -1) for j in (0, 8)])
    obs = np.loadtxt(folder / "tracers.csv", skiprows=1, delimiter=",")
    P, V = obs[:, :3], obs[:, 3:]
    # Rank particle alignments by the excess transmission behind the observed positions.
    field = bright(invert(views))
    guesses, r, T = bins(field, P, V, angles=32, spacing=8, trans=5)
    # A local sample of winding paths need not average exactly to the
    # bulk flow. Reject fits that owe their apparent contrast to a large
    # tilt away from the known flow direction.
    fits = refine(field, P, guesses, r, T, num=30)
    avg = V.mean(0)
    avg = avg / np.linalg.norm(avg)
    best = next(
        q
        for q in fits
        if (q[4] @ avg)[2] < -np.cos(np.pi / 6) and np.linalg.norm(q[3] - 87.5) <= 28
    )
    result = {"rotation": Rot.from_matrix(best[4]).as_quat().tolist()}
    (folder / "answer.json").write_text(json.dumps(result) + "\n")
