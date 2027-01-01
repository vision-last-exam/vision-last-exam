"""Rasterise actual tool surface triangles. Coordinates and unscaled heights in mm."""

from pathlib import Path
import zipfile, numpy as np, re, sys, json, random
from PIL import Image


def mesh(z, fn):
    with z.open(fn) as f:
        h = b""
        while not h.endswith(b"end_header\n"):
            line = f.readline()
            if not line or len(h) > 4096:
                raise ValueError(fn)
            h += line
        assert b"format binary_little_endian" in h
        assert b"property float x\nproperty float y\nproperty float z\n" in h
        n, m = (
            int(re.search(b"element " + q + b" (\\d+)", h)[1])
            for q in [b"vertex", b"face"]
        )
        verts = np.frombuffer(f.read(n * 12), dtype="<f4").reshape(-1, 3)
        stride = 17 if b"property uchar alpha" in h else 13
        dt = np.dtype(
            dict(
                names=["n", "ix"],
                formats=["u1", ("<i4", (3,))],
                offsets=[0, 1],
                itemsize=stride,
            )
        )

        def triangles():
            for j in range(0, m, 250000):
                b = np.frombuffer(f.read(min(m - j, 250000) * stride), dtype=dt)
                assert np.all(b["n"] == 3)
                yield b["ix"]

        yield verts, triangles()


def frame(v):
    # Width increases towards the edge. Local frames can be rolled by 180 degrees.
    sub = v[:: max(1, len(v) // 600000)].astype(float)
    center = sub.mean(0)
    _, base = np.linalg.eigh(np.cov(sub.T))
    base = base[:, [1, 0, 2]]
    x, y, z = ((sub - center) @ base).T
    if np.std(x[z > z.max() - 15]) < np.std(x[z < z.min() + 15]):
        base[:, 2] *= -1
    if np.linalg.det(base) < 0:
        base[:, 1] *= -1
    p = ((v - center) @ base).astype("f")
    p[:, 2] -= p[:, 2].max()
    p[:, 0] -= np.percentile(p[p[:, 2] > -24, 0], [0.05, 99.95]).mean()
    p[:, 1] -= np.percentile(
        p[(p[:, 2] > -28) & (p[:, 2] < -26), 1], [0.1, 99.9]
    ).mean()
    # From both bevel faces over the central section. The cutting edge sits closer to the flat side.
    s = p[(abs(p[:, 0]) < 8) & (p[:, 2] > -16)]
    gap = []
    for j in [4, 8, 12, 16]:
        q = s[(s[:, 2] > -j) & (s[:, 2] < 1 - j)]
        gap.append(np.percentile(q[:, 1], [2, 98]).mean())
    print("midline", np.round(gap, 2), "gap", round(gap[0] - gap[-1], 2), flush=True)
    if gap[0] < gap[-1]:
        p[:, :2] *= -1
    return p


def raster(p, triangles, scale=10, span=60, height=43, half=0):
    # Orthographic rays across the two faces. No vertex-density or triangle fields exported.
    w = span * scale
    h = height * scale
    x = p[:, 0].astype(float) * scale + w / 2 - half
    z = -p[:, 2].astype(float) * scale + scale - half
    y = p[:, 1].astype(float)
    lo = np.full((h, w), np.inf)
    hi = np.full((h, w), -np.inf)
    for b in triangles:
        k = b[np.min(z[b], axis=1) < h]
        if not len(k):
            continue
        X = x[k]
        Z = z[k]
        Y = y[k]
        x0 = np.maximum(np.ceil(X.min(1)).astype(int), 0)
        xe = np.minimum(np.floor(X.max(1)).astype(int), w - 1)
        z0 = np.maximum(np.ceil(Z.min(1)).astype(int), 0)
        ze = np.minimum(np.floor(Z.max(1)).astype(int), h - 1)
        a = np.maximum(0, xe - x0 + 1)
        d = np.maximum(0, ze - z0 + 1)
        count = a * d
        ix = np.repeat(np.arange(len(k)), count)
        place = np.arange(len(ix)) - np.repeat(np.cumsum(count) - count, count)
        i = x0[ix] + place % a[ix]
        j = z0[ix] + place // a[ix]
        u, v = X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]
        r, t = Z[:, 1] - Z[:, 0], Z[:, 2] - Z[:, 0]
        f = i - X[ix, 0]
        g = j - Z[ix, 0]
        det = (u * t - v * r)[ix]
        with np.errstate(divide="ignore", invalid="ignore"):
            A = (t[ix] * f - v[ix] * g) / det
            B = (u[ix] * g - r[ix] * f) / det
            ok = (A >= -1e-7) & (B >= -1e-7) & (A + B <= 1 + 1e-7)
        ix = ix[ok]
        i = i[ok]
        j = j[ok]
        A = A[ok]
        B = B[ok]
        val = (1 - A - B) * Y[ix, 0] + A * Y[ix, 1] + B * Y[ix, 2]
        np.minimum.at(lo, (j, i), val)
        np.maximum.at(hi, (j, i), val)
    image = np.hstack((lo, hi))
    return np.where(np.isfinite(image), image, np.nan)


def icp(a, t, b, nrm, epochs=19):
    Rm = np.eye(3)
    tr = np.zeros(3)
    for j in range(epochs):
        v = a @ Rm + tr
        ds, idx = t.query(v)
        w = b[idx]
        u = nrm[idx]
        delta = np.sum((w - v) * u, axis=1)
        weights = 1 / (1 + (delta / max(0.04, 0.8 * 0.75**j)) ** 2)
        G = np.c_[np.cross(v, u), u]
        M = G.T * weights
        val = np.linalg.solve(M @ G, M @ delta)
        A = R.from_rotvec(val[:3]).as_matrix().T
        Rm = Rm @ A
        tr = tr @ A + val[3:]
        if np.linalg.norm(val) < 0.0001:
            break
    return Rm, tr, np.percentile(abs(delta), [25, 50, 80, 98])


def normals(a):
    t = cKDTree(a)
    n = []
    for chunk in np.array_split(a, 1 + len(a) // 10000):
        g = a[t.query(chunk, k=18)[1]]
        g = g - g.mean(1, keepdims=True)
        n.append(np.linalg.eigh(np.swapaxes(g, 1, 2) @ g)[1][:, :, 0])
    return t, np.vstack(n)


from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R


def core(p):
    q = p[:: max(1, len(p) // 350000)].copy()
    v = q[np.r_[True, np.any(np.diff(np.rint(q / 0.28), axis=0) != 0, axis=1)]]
    return v[(v[:, 2] < -37) & (v[:, 2] > -137)]


def align(a, t, b, u):
    h = a[:: max(len(a) // 2700, 1)]
    candidates = []
    for s in [1, -1]:
        inv = [s, s, 1]
        off = min(
            ([0, 0, z] for z in np.arange(-9.0, 2.0, 1.25)),
            key=lambda z: np.median(t.query(h * inv + z)[0]),
        )
        r, x, e = icp(h * inv + off, t, b, u, epochs=16)
        candidates.append((e[1], r, np.array(off) @ r + x, s))
    _, r, x, s = min(candidates, key=lambda m: m[0])
    inv = np.array([s, s, 1])
    h = a[:: max(len(a) // 18000, 1)]
    r2, t2, errs = icp((h * inv) @ r + x, t, b, u, epochs=12)
    return inv[:, None] * (r @ r2), x @ r2 + t2, errs


def material(a, scale):
    lo, hi = np.hsplit(a, 2)
    thick = np.nan_to_num(hi - lo)
    return np.array([h.sum() / scale**2 for h in np.hsplit(thick, 2)])


def build(source, out):
    archive = zipfile.ZipFile(next(source.glob("*.zip")))
    entries = {
        int(re.search(r"WS(\d+)", f)[1]): f
        for f in archive.namelist()
        if f.endswith(".ply")
    }
    steps = sorted(entries)
    assert steps == [0, 1, 2, 3, 4, 6, 7, 8, 9, 10]
    ids = list("ABCDEFGHI")
    random.Random(811597).shuffle(ids)
    mapping = dict(zip(steps, ["start"] + ids))
    d = out / "assets"
    d.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in steps:
        print(k, flush=True)
        for v, t in mesh(archive, entries[k]):
            p = frame(v)
            if k == 0:
                b = p[:: max(1, len(p) // 400000)]
                b = b[(b[:, 2] < -24) & (b[:, 2] > -150)]
                tree, n = normals(b)
                r, x, e = np.eye(3), np.zeros(3), np.zeros(4)
            else:
                r, x, e = align(core(p), tree, b, n)
            surface = raster(p, t)
            assert np.nanmin(surface) > -20 and np.nanmax(surface) < 20
            coded = np.nan_to_num(np.round(surface * 500) + 16000).astype(np.uint16)
            Image.fromarray(coded).save(d / (mapping[k] + ".png"))
            print("pose", x.round(4), "error", e.round(4), flush=True)
            pt = p @ r + x
            del p, surface, coded
            vls = []
            for v, t in mesh(archive, entries[k]):
                section = raster(pt, t, scale=32, span=44, height=11, half=0.5)
                vol = material(section, 32)
                vol2 = material(section[::2, ::2], 16)
                print("volume", vol.round(3), vol2.round(3), flush=True)
                rows.append(
                    dict(
                        stage=k,
                        asset=mapping[k],
                        original=entries[k],
                        r=r.tolist(),
                        x=x.tolist(),
                        err=e.tolist(),
                        v32=vol.tolist(),
                        v16=vol2.tolist(),
                    )
                )
            del pt
    (out / "measure.json").write_text(json.dumps(rows, indent=1) + "\n")
    volume = np.array([j["v32"] for j in rows])
    loss = -np.diff(np.vstack([volume[:5], np.median(volume[5:], axis=0)]), axis=0)
    print("loss", loss.round(4), flush=True)
    (out / "gt.json").write_text(
        json.dumps(dict(order="".join(ids[:4]), loss=loss.round(5).tolist()), indent=1)
        + "\n"
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
