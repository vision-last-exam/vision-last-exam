import numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
import cv2 as cv
from pathlib import Path
import sys, json
import erfa, csv, datetime
from PIL import Image

base = Path(sys.argv[1])
catalogue = Path(sys.argv[2])
idxs = (50, 76)
sq = [(1360, 760), (1730, 280)]
crops = [(x, y, x + 2650, y + 2650) for x, y in sq]
names = {50: "DSC_6635.JPG", 75: "DSC_6665.JPG", 76: "DSC_6667.JPG"}


def getj(i):
    return base / names[i]


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def geo(i, lag=0):
    ex = Image.open(getj(i)).getexif().get_ifd(34665)
    tm = datetime.datetime.strptime(
        ex[36867], "%Y:%m:%d %H:%M:%S"
    ) + datetime.timedelta(seconds=float(ex[33434]) * 0.5 - 7200 + lag)
    et = erfa.dtf2d("UTC", *tm.timetuple()[:5], tm.second + tm.microsecond / 1e6)
    tt = (et[0], et[1] + 69.184 / 86400)
    m = erfa.moon98(*tt)["p"] * 149597870.7
    r = erfa.c2t06a(*tt, *et, 0, 0)
    return m, r, tm


def cent(i):
    img = cv.imread(str(getj(i)))
    g = img[:, :, 2]
    r = g[800:3000, 1500:4100]
    q = cv.GaussianBlur(
        cv.resize(r, None, fx=0.1, fy=0.1, interpolation=3), (17, 17), 5
    )
    y, x = np.unravel_index(q.argmax(), q.shape)
    y = y * 10 + 800
    x = x * 10 + 1500
    sub = g[y - 350 : y + 350, x - 350 : x + 350]
    mask = (sub > min(90, np.percentile(sub, 98) * 0.35)).astype("uint8")
    cs = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)[0]
    cnt = max(cs, key=cv.contourArea)
    (u, v), sz, theta = cv.fitEllipse(cnt)
    return np.array([x - 350 + u, y - 350 + v]), np.array(sz) / 2


def basis(c):
    u = unit(np.cross(c, [0, 0, 1]))
    return np.stack([u, np.cross(c, u), c])


def detect(i, N=130):
    if True:
        im = cv.imread(str(getj(i)), 0)
        # block-average 3 pixels
        x = cv.resize(im, (1856, 1237), interpolation=3).astype("f")
        bg = cv.GaussianBlur(x, (15, 15), 3)
        a = cv.GaussianBlur(x, (5, 5), 0.75) - bg
        y, u = np.where(
            (a == cv.dilate(a, np.ones((7, 7), "uint8"))) & (a > 1) & (bg < 90)
        )
        js = np.argsort(-a[y, u])[:4500]
        pts = []
        for j in js:
            r, t = u[j], y[j]
            g = a[t - 3 : t + 4, r - 3 : r + 4]
            if g.shape != (7, 7):
                continue
            v = np.clip(g, 0, None) ** 1.4
            if v.sum() / v.max() < 2.2:
                continue
            X, Y = np.meshgrid(np.arange(-3, 4), np.arange(-3, 4))
            dx, dy = np.sum(X * v) / v.sum(), np.sum(Y * v) / v.sum()
            pts.append(
                [
                    (r + dx + 0.5) * 3 - 0.5,
                    (t + dy + 0.5) * 3712 / 1237 - 0.5,
                    float(a[t, r]),
                ]
            )
    z = np.array(pts)
    cen = cent(i)[0]
    return z[np.linalg.norm(z[:, :2] - cen, axis=1) > 180][:N]


def cat():
    if True:
        with open(catalogue) as f:
            rows = csv.reader(f)
            next(rows)
            next(rows)
            sky = np.array(
                [
                    [float(row[t] or 0) for t in [7, 8, 13, 10, 11]]
                    for row in rows
                    if float(row[13]) <= 10
                    and 18 < float(row[7]) < 23
                    and -35 < float(row[8]) < 0
                ]
            )
    ra, dec, mag, ua, ud = sky.T
    X = erfa.s2c(
        np.deg2rad(15 * ra + 18.57 * ua / 3600000 / np.cos(np.deg2rad(dec))),
        np.deg2rad(dec + 18.57 * ud / 3600000),
    )
    return X, mag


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


def plate0(q, V, mag):
    # Field near the full Moon, camera facing south east
    p = np.r_[0.0, 0.0, -0.42, 32200.0, 3.0, 0.0, 0.0]
    tr = cKDTree(q[:, :2])

    def model(p):
        return imagepos(p, V)

    target = -1
    # Coarse search within +/- 1.6 degrees about the geocentric Moon.
    from scipy.ndimage import gaussian_filter

    a = V[np.argsort(mag)[:85]]
    for roll in np.arange(-0.7, -0.15, 0.01):
        R = Rot.from_rotvec([0, 0, roll]).as_matrix()
        X = a @ R.T
        proj = X[:, :2] / X[:, 2, None] * 32200 + [2784, 1856]
        d = (q[:70, None, :2] - proj[None]).reshape(-1, 2)
        h = np.histogram2d(*d.T, bins=160, range=((-960, 960), (-960, 960)))[0]
        b = gaussian_filter(h, 1.2)
        if b.max() > target:
            target = b.max()
            t = np.array(np.unravel_index(b.argmax(), b.shape)) * 12 - 954
            p[:3] = (
                Rot.from_rotvec([-t[1] / 32200, t[0] / 32200, 0])
                * Rot.from_rotvec([0, 0, roll])
            ).as_rotvec()
    for tol in [42, 22, 11, 7, 5, 4, 3]:
        dv, j = tr.query(model(p))
        js = np.argsort(dv)
        _, keep = np.unique(j[js], return_index=True)
        sel = js[keep]
        sel = sel[dv[sel] < tol]

        def res(v):
            return np.r_[
                (imagepos(v, V[sel]) - q[j[sel], :2]).ravel(),
                v[5:] * 80,
                (v[4] - 3) * 0.5,
            ]

        p = least_squares(res, p, loss="soft_l1", f_scale=max(1.0, tol * 0.20)).x
    return p, q[j[sel], :2], model(p)[sel]


def plate75():
    m = geo(75)[0]
    c = unit(m)
    B = basis(c)
    S, M = cat()
    ok = ((S @ c) > 0.99) & (M < 9.7)
    q = detect(75, 350)
    p, z, u = plate0(q, S[ok] @ B.T, M[ok])
    print(
        "Calibration spots",
        len(z),
        "residuals",
        np.percentile(np.linalg.norm(u - z, axis=1), [25, 50, 90]),
        p,
    )
    order = np.argsort(z[:, 0])
    return dirvec(p, z[order]) @ B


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


def sel(photos, stars):
    observed = []
    for i, (x, y), im in zip(idxs, sq, photos):
        q = keys(im, centers(im, 60)[0], 70)
        B = basis(unit(geo(i)[0]))
        p, q0, u0 = plate0(q + [x + 0.5, y + 0.5], stars @ B.T, np.ones(len(stars)))
        pred = imagepos(p, stars @ B.T) - [x + 0.5, y + 0.5]
        dist, j = cKDTree(q).query(pred)
        r, coord = centers(im, 60)
        observed.append(
            (dist < 2.0)
            & (pred.min(1) > 70)
            & (pred.max(1) < 2580)
            & (np.linalg.norm(pred - r, axis=1) > 300)
        )
    return np.flatnonzero(observed[0] & observed[1])


def assemble():
    cs = plate75()
    images = []
    for i, f, label in zip(idxs, crops, ["red", "copper"]):
        m, r, tm = geo(i)
        images.append(
            dict(
                filename=label + ".png",
                principal=[2783.5 - f[0], 1855.5 - f[1]],
                moon=m.round(6).tolist(),
                from_inertial=r.round(12).tolist(),
            )
        )
    return dict(stars=cs.round(10).tolist(), images=images)


if __name__ == "__main__":
    a = Path("environment/assets")
    survey = assemble()
    saved = json.loads((a / "survey.json").read_text())
    photos = []
    for i, q, b, ref in zip(idxs, crops, survey["images"], saved["images"]):
        x, y, r, t = q
        im = cv.imread(str(getj(i)))[y:t, x:r]
        assert np.array_equal(im, cv.imread(str(a / b["filename"])))
        photos.append(im)
        for k in ["principal", "from_inertial", "moon"]:
            assert np.allclose(b[k], ref[k], rtol=1e-9, atol=1e-10)
        print(names[i], im.shape, geo(i)[2])
    stars = plate75()
    draw = json.loads(Path("authoring/selection.json").read_text())
    ids = sel(photos, stars)
    print("Eligible stars", ids)
    assert draw["indices"] == ids.tolist() and draw["selected"] in ids
    anchor = stars[draw["selected"]]
    print(
        "Angular chord discrepancy in calibrated pixels",
        32000 * np.linalg.norm(anchor - saved["anchor"]),
    )
    assert np.linalg.norm(anchor - saved["anchor"]) < 1e-6
    station = erfa.gd2gc(1, *np.deg2rad([8.643662, 47.409283]), 430) / 1000
    print("Survey record converted to WGS84, km", station)
    assert (
        json.loads(Path("tests/gt.json").read_text())["station"]
        == station.round(3).tolist()
    )
    for k in ids:
        print("alternative", k, *stars[k])
