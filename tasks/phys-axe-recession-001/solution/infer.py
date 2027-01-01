"""Register scan-derived depth layers using only a collar behind the cutting edge."""

from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import map_coordinates
import numpy as np
from pathlib import Path
from PIL import Image
import sys, json, itertools


def cloud(a):
    j, i = np.where(np.isfinite(a))
    return np.array([((i % 600) - 300) / 10, a[j, i], 1 - j / 10]).T


def normals(a):
    t = cKDTree(a)
    n = []
    for chunk in np.array_split(a, 1 + len(a) // 10000):
        g = a[t.query(chunk, k=18)[1]]
        g = g - g.mean(1, keepdims=True)
        n.append(np.linalg.eigh(np.swapaxes(g, 1, 2) @ g)[1][:, :, 0])
    return t, np.vstack(n)


def icp(a, t, b, nrm, epochs=20):
    Rm = np.eye(3)
    tr = np.zeros(3)
    for j in range(epochs):
        v = a @ Rm + tr
        ds, idx = t.query(v)
        w = b[idx]
        u = nrm[idx]
        delta = np.sum((w - v) * u, axis=1)
        weights = 1 / (1 + (delta / max(0.028, 0.6 * 0.68**j)) ** 2)
        G = np.c_[np.cross(v, u), u]
        M = G.T * weights
        val = np.linalg.solve(M @ G, M @ delta)
        A = R.from_rotvec(val[:3]).as_matrix().T
        Rm = Rm @ A
        tr = tr @ A + val[3:]
        if np.linalg.norm(val) < 0.0001:
            break
    return Rm, tr, np.percentile(abs(delta), [25, 50, 80, 98])


def fit(src, ref, rt, back=21, limit=33, n=7200):
    a = src[(src[:, 2] < -back) & (src[:, 2] > -limit)]
    h = a[:: max(1, len(a) // 850)]
    t, u = rt
    best = None
    for s in (1, -1):
        sign = np.array([s, s, 1])
        q = h * sign
        x = min(
            ([0, 0, z] for z in np.arange(-9.0, 2.0, 1.25)),
            key=lambda x: np.median(t.query(q + x)[0]),
        )
        r, tr, e = icp(q + x, t, ref, u, 16)
        if best is None or e[1] < best[0]:
            best = (e[1], sign[:, None] * r, x @ r + tr)
    e, r, x = best
    a = src[(src[:, 2] < -back) & (src[:, 2] + x[2] > -40)]
    a = a[:: max(1, len(a) // n)]
    r2, t2, e = icp(a @ r + x, t, ref, u, 9)
    return r @ r2, x @ r2 + t2, e


from scipy.ndimage import distance_transform_edt


def depth(im):
    a = np.array(Image.open(im), dtype=float)
    a[a == 0] = np.nan
    return (a - 16000) / 500


def thickness(a, r, t, scale=12):
    # Shoot rays in the reference frame through both layers of this exposure.
    j, i = np.mgrid[: 11 * scale, : 44 * scale]
    x = (i.ravel() + 0.5) / scale - 22 - t[0]
    z = 1 - (j.ravel() + 0.5) / scale - t[2]
    h = []
    for field in np.hsplit(a, 2):
        blank = np.isnan(field)
        ymap = field[
            tuple(
                distance_transform_edt(
                    blank, return_distances=False, return_indices=True
                )
            )
        ]
        y = np.zeros_like(x)
        for _ in range(4):
            ii = (x * r[0, 0] + y * r[0, 1] + z * r[0, 2] + 30) * 10
            jj = (1 - x * r[2, 0] - y * r[2, 1] - z * r[2, 2]) * 10
            m = map_coordinates(ymap, [jj, ii], order=1, mode="nearest")
            y = (m - x * r[1, 0] - z * r[1, 2]) / r[1, 1]
        y[map_coordinates(blank, [jj, ii], order=0, cval=True)] = np.nan
        h.append(y)
    remaining = np.nan_to_num(abs(h[1] - h[0])).reshape(j.shape)
    return remaining


def solve(folder, back=21, limit=33, n=7200, scale=12):
    images = {f.stem: depth(f) for f in sorted(folder.glob("*.png"))}
    p = cloud(images["start"])
    ref = p[p[:, 2] < -14]
    tree = normals(ref)
    result = {}
    fields = {}
    for name, a in images.items():
        if name == "start":
            r, x, e = np.eye(3), np.zeros(3), np.zeros(4)
        else:
            r, x, e = fit(cloud(a), ref, tree, back, limit, n)
        h = thickness(a, r, x, scale)
        fields[name] = h
        v = np.array([f.sum() / scale**2 for f in np.hsplit(h, 2)])
        print(
            name,
            "height",
            round(x[2], 3),
            "fit error",
            round(e[1], 4),
            "remaining",
            v.round(3),
            flush=True,
        )
        result[name] = v
    return fields, result


def sequence(fields, threshold=0.35):
    # Count cells that have substantially more material than in another exposure.
    rank = {
        a: sum(np.count_nonzero(v - w > threshold) for b, w in fields.items() if b != a)
        for a, v in fields.items()
        if a != "start"
    }
    return "".join(sorted(rank, key=rank.get, reverse=True))


def response(seq, res, initial):
    late = np.median([res[k] for k in seq[4:]], axis=0)
    volume = np.array([initial] + [res[k] for k in seq[:4]] + [late])
    return dict(order=seq[:4], loss=(-np.diff(volume, axis=0)).round(4).tolist())


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    fields, res = solve(folder)
    initial = fields["start"]
    out = response(
        sequence(fields),
        res,
        np.array([v.sum() / 12**2 for v in np.hsplit(initial, 2)]),
    )
    print(out)
    if "--write" in sys.argv:
        (folder / "answer.json").write_text(json.dumps(out) + "\n")
