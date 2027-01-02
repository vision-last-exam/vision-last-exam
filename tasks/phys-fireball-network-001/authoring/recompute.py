"""Usage: python3 recompute.py ORIGINAL_DIRECTORY hygdata_v41.csv"""

import numpy as np, cv2 as cv
import csv, erfa, sys, json, hashlib
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares

original = Path(sys.argv[1])
task = Path(__file__).resolve().parents[1]
assets = task / "environment/assets"
Q = Rotation.from_rotvec([0.73, -1.36, 2.73]).as_matrix()
fits = [
    "FF_US001L_20230427_085201_824_0585728.fits",
    "FF_US001P_20230427_085202_603_0589312.fits",
    "FF_US003G_20230427_085203_220_0597504.fits",
]
headers = [
    "2023-04-27T08_51_51_RMS_US001L.ecsv",
    "2023-04-27T08_51_52_RMS_US001P.ecsv",
    "2023-04-27T08_52_03_RMS_US003G.ecsv",
]
digests = [
    "0b193fdb27e55ed6a03c4b3e1f5653bc5066a655733636b827c6da126eb5723a",
    "a1e299cc0edfb1be7e9cb20e744621b01022c5ac40dd8ac02751b522c2050c64",
    "db1e0fe69848a8d38ea49fa84843c8c0725b5f30139527eb60a07db7faacb95e",
]
seeds = [
    [
        -0.001199673500011585,
        -0.00020920951420483254,
        0.1431422265102018,
        897.7921632232297,
        0.43400381410173394,
        0.4446882062724872,
        0.03345996003616002,
    ],
    [
        0.04648718528898528,
        -0.10540699261785534,
        0.09481196805733441,
        914.8473145781684,
        0.8393950372969914,
        -1.441928747967868,
        2.258727247425576,
    ],
    [
        -0.010603146324291624,
        0.009362737112616374,
        -0.00019073928887656182,
        896.1137666110142,
        0.3712225322582116,
        0.8433072234247262,
        -0.5457537727724717,
    ],
]


def read(i):
    h = {}
    for line in (original / headers[i]).read_text().splitlines():
        if not line.startswith("#"):
            break
        if line.startswith("# - {") and ": " in line:
            k, v = line[5:-1].split(": ", 1)
            h[k] = v
    return None, h


def show(i):
    b = (original / fits[i]).read_bytes()
    assert hashlib.sha256(b).hexdigest() == digests[i]
    return np.array(
        [
            np.frombuffer(
                b, offset=5760 + j * (921600 + 2880), count=921600, dtype=np.uint8
            ).reshape(720, 1280)
            for j in range(3)
        ]
    )


def stars():
    with open(sys.argv[2]) as f:
        rows = csv.reader(f)
        next(rows)
        next(rows)
        ra, dec, mag = np.array(
            [
                [float(row[t]) for t in [7, 8, 13]]
                for row in rows
                if float(row[13]) <= 7.0
            ]
        ).T
    et = erfa.dtf2d("UTC", 2023, 4, 27, 8, 52, 7)
    r = erfa.c2t06a(et[0], et[1] + 69.184 / 86400, *et, 0, 0)
    stars = unit(90 - 15 * ra, dec) @ r.T
    return stars, mag


def ground(h):
    a, b = np.radians([float(h[k]) for k in ("obs_latitude", "obs_longitude")])
    v = float(h["obs_elevation"]) * 0.001
    M = np.array(
        [
            [-np.sin(b), np.cos(b), 0],
            [-np.sin(a) * np.cos(b), -np.sin(a) * np.sin(b), np.cos(a)],
            [np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)],
        ]
    )
    R = 6378.137 / np.sqrt(1 - 0.00669437999 * np.sin(a) ** 2)
    return np.array(
        [
            (R + v) * np.cos(a) * np.cos(b),
            (R + v) * np.cos(a) * np.sin(b),
            (R * (1 - 0.00669437999) + v) * np.sin(a),
        ]
    ), M


def unit(az, el):
    a, e = np.radians([az, el])
    return np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], -1)


def camera(i):
    q, h = read(i)
    az, alt, roll = np.array([float(h[z]) for z in ["obs_az", "obs_ev", "obs_rot"]])
    S, B = ground(h)
    axes = np.array([unit(az + 90, 0), unit(az, alt - 90), unit(az, alt)]) @ B
    return axes, roll


def detect(i):
    u = show(i)[2].astype("float32")
    bg = cv.GaussianBlur(u, (17, 17), 4)
    f = cv.GaussianBlur(u, (5, 5), 0.85) - bg
    y, x = np.where((f > 1.5) & (f == cv.dilate(f, np.ones((9, 9), np.uint8))))
    ix = np.argsort(-f[y, x])
    out = []
    for j in ix[:950]:
        a, b = x[j], y[j]
        if min(a, b, 1279 - a, 719 - b) < 4:
            continue
        Z = np.clip(f[b - 3 : b + 4, a - 3 : a + 4], 0, None) ** 1.5
        off = np.arange(-3, 4)
        out.append(
            [a + Z.sum(0) @ off / Z.sum(), b + Z.sum(1) @ off / Z.sum(), float(f[b, a])]
        )
    return np.array(out)


def detect2(i):
    u = show(i)[2].astype(float)
    bg = cv.GaussianBlur(u, (17, 17), 4)
    f = u - bg
    ks = detect(i)
    out = []
    for a, b, w in ks:
        x, y = round(a), round(b)
        u = f[y - 2 : y + 3, x - 2 : x + 3]
        n = np.sum(u > u.max() * 0.25)
        if 3 <= n <= 20 and u.max() > 4:
            out.append([a, b, w])
    return np.array(out)


def ray(c, params, base):
    x = (c - params[:2]) / 900
    x[:, 0] += params[2] * x[:, 1]
    x[:, 1] *= params[3]
    r = (x * x).sum(1)
    a = np.polyval(params[4:9][::-1], r)
    v = np.c_[x * a[:, None], np.ones(len(c))]
    return (
        v
        / np.linalg.norm(v, axis=1)[:, None]
        @ Rotation.from_rotvec(params[9:]).as_matrix().T
        @ base
    )


def physical(i, drop=None):
    V, mag = stars()
    base, _ = camera(i)
    ks = detect2(i)
    z = np.array(seeds[i])
    c = ks[:, :2]
    if drop != None:
        mask = np.arange(len(c)) % 5 != drop
    else:
        mask = np.ones(len(c), bool)
    params = np.r_[640, 360, 0, 1, 900 / z[3], z[4:7] * 900 / z[3], 0, z[:3]]
    T = cKDTree(V)
    for tol in [5, 5, 4, 3, 2, 1.8, 1.8]:
        dist, ix = T.query(ray(c, params, base))
        good = dist * 900 < tol
        J = mask & good
        X = c[J]
        target = V[ix[J]]

        def fun(p):
            return (900 * (target - ray(X, p, base))).ravel()

        params = least_squares(
            fun, params, loss="soft_l1", f_scale=0.6, x_scale="jac", max_nfev=30
        ).x
    return params, base, (sum(good), np.percentile(dist[good] * 900, [50, 95]))


def main():
    rec = json.loads((assets / "cameras.json").read_text())
    S = np.array([ground(read(i)[1])[0] for i in range(3)])
    B = (S - S[0]) @ Q.T
    assert (
        json.loads((task / "tests/gt.json").read_text())["position"]
        == np.round(B[2], 6).tolist()
    )
    for i, k in enumerate("ABC"):
        data = rec[k]
        assert data["start"] == float(
            fits[i].split("_")[3][-2:] + "." + fits[i].split("_")[4]
        )
        for n, v in zip(["peak", "frame", "mean"], show(i)):
            assert np.array_equal(
                v, cv.imread(str(assets / (k + "_" + n + ".png")), -1)
            )
        if i < 2:
            assert np.allclose(data["origin"], B[i])
        p, base, (count, err) = physical(i)
        print(k, "matches", count, "angular residual x 900", err)
        assert np.allclose(p[:9], data["lens"], atol=0.002)
        if i == 0:
            expected = Q @ base.T @ Rotation.from_rotvec(p[-3:]).as_matrix()
            assert np.allclose(data["rotation"], expected, atol=1e-4)
    print("Ground position", B[2])


if __name__ == "__main__":
    main()
