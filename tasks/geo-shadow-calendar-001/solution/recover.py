"""Manual image-only Husum cross-view geometry check.
Run with python3 -B recover.py. Requires NumPy and SciPy.
Coordinates are approximate and in ORIGINAL PNG pixels. The program has no input
besides these measurements and the prompt's time/coordinates. It uses no metadata.
No external resources or trial result files are accessed.
"""

import numpy as np
import datetime
from scipy.optimize import least_squares

np.set_printoptions(precision=3, suppress=True)
# First two ground matches are also B lamp bases. The last four are the two
# corners of the near fountain apron, then its left and right projecting ends.
groundA = np.array(
    [
        [1271, 799],
        [1408, 817],
        [765, 884],
        [615, 858],
        [818, 858],
        [429, 839],
        [1005, 839],
    ],
    float,
)
groundB = np.array(
    [
        [1246, 588],
        [1584, 698],
        [1484, 1208],
        [1160, 1190],
        [1374, 1106],
        [762, 1196],
        [1390, 972],
    ],
    float,
)
headsA = np.array(
    [[201, 749], [124, 847], [1173, 733], [1058, 949]], float
)  # head, shadow, head, shadow
feetB = np.array([[1246, 588], [1584, 698], [1974, 826], [2426, 968]], float)
headsB = np.array([[1250, 332], [1594, 411], [1986, 516], [2442, 638]], float)
shadowsB = np.array([[926, 550], [1224, 652], [1580, 772], [1992, 908]], float)
pi = np.pi
rad = np.deg2rad
deg = np.rad2deg
cos, sin = np.cos, np.sin
phi = rad(54.476987)
lon = 9.051664


def solar_table():
    g = np.arange(365) * 2 * pi / 365
    E = 229.18 * (
        0.000075
        + 0.001868 * cos(g)
        - 0.032077 * sin(g)
        - 0.014615 * cos(2 * g)
        - 0.040849 * sin(2 * g)
    )
    D = (
        0.006918
        - 0.399912 * cos(g)
        + 0.070257 * sin(g)
        - 0.006758 * cos(2 * g)
        + 0.000907 * sin(2 * g)
        - 0.002697 * cos(3 * g)
        + 0.00148 * sin(3 * g)
    )
    return D, E


D, E = solar_table()


def sunA():
    # Non-leap July 2, fixed UTC+02.
    k = 182
    ha = rad((12 * 60 + 6 - 14 * 60 + 4 * lon + E[k]) / 4)
    az = 180 + deg(np.arctan2(sin(ha), cos(ha) * sin(phi) - np.tan(D[k]) * cos(phi)))
    el = deg(np.arcsin(sin(phi) * sin(D[k]) + cos(phi) * cos(D[k]) * cos(ha)))
    return az, el


def invert(az, el):
    a = rad(az)
    e = rad(el)
    d = np.arcsin(sin(phi) * sin(e) + cos(phi) * cos(e) * cos(a))
    ha = np.arctan2(-cos(e) * sin(a), sin(e) * cos(phi) - cos(e) * cos(a) * sin(phi))
    out = []
    for k in [np.argmin(abs(D[:172] - d)), np.argmin(abs(D[172:] - d)) + 172]:
        mins = 14 * 60 - 4 * lon - E[k] + deg(ha) * 4
        out.extend([k + 1, mins])
    return np.array(out)


def dates(out):
    return [
        (
            datetime.datetime(2025, 1, 1)
            + datetime.timedelta(days=float(k - 1), minutes=float(m))
        ).strftime("%m-%d %H:%M")
        for k, m in out.reshape(2, 2)
    ]


def rays(points, f, alpha, cx, cy, roll=0):
    # Ground intersection, with the camera at height 1. Plan axes are right and away.
    s, c = sin(rad(alpha)), cos(rad(alpha))
    x, y = (points - [cx, cy]).T
    cc, ss = cos(rad(roll)), sin(rad(roll))
    x, y = cc * x - ss * y, ss * x + cc * y
    return np.c_[x, f * c - y * s] / (y * c + f * s)[:, None]


def solve(
    ga=groundA,
    gb=groundB,
    ha=headsA,
    fb=feetB,
    hb=headsB,
    sb=shadowsB,
    ca=(720, 480),
    cb=(1408, 792),
    verbose=False,
    spacing=50,
    tilt=0,
    b_focal=None,
    a_focal=None,
):
    def metric(c):
        foot = rays(fb, *c, *cb, tilt)
        head = rays(hb, *c, *cb, tilt)
        shade = rays(sb, *c, *cb, tilt)
        h = 1 - np.sum(foot * head, axis=1) / np.sum(head**2, axis=1)
        v = (shade - foot) / h[:, None]
        return h, foot, head, v

    def loss(c):
        h, foot, head, v = metric(c)
        return np.r_[
            np.diff(foot, 2, axis=0).ravel() / h.mean() * spacing,
            (h / h.mean() - 1) * 100,
            (v - v.mean(axis=0)).ravel() * 80,
            ((foot - head * (1 - h[:, None])) / h.mean()).ravel() * 70,
        ]

    c = least_squares(loss, [4800, 18], bounds=([2400, 8], [12000, 35]), max_nfev=80).x
    if b_focal is not None:
        bfit = least_squares(
            lambda v: loss([b_focal, v[0]]), [18], bounds=([8], [35]), max_nfev=80
        )
        c = np.array([b_focal, bfit.x[0]])
    h, foot, head, v = metric(c)
    elb = deg(np.arctan2(1, np.linalg.norm(v, axis=1)))
    bearb = deg(np.arctan2(v[:, 1], -v[:, 0]))
    b = rays(gb, *c, *cb, tilt)

    def reg(x, ret=False):
        f, y0, roll = x
        args = (f, deg(np.arctan((ca[1] - y0) / f)), *ca, roll)
        a = rays(ga, *args)
        ac = a - a.mean(axis=0)
        bc = b - b.mean(axis=0)
        U, S, Vt = np.linalg.svd(ac.T @ bc)
        R = U @ Vt
        scale = S.sum() / (ac * ac).sum()
        err = (ac @ R * scale - bc) / h.mean()
        if ret:
            return args, R, err
        return err.ravel()

    x = least_squares(
        reg, [980, 725, 0], bounds=([650, 670, -2], [1550, 770, 2]), max_nfev=100
    ).x
    if a_focal is not None:
        afit = least_squares(
            lambda v: reg([a_focal, *v]),
            [725, 0],
            bounds=([670, -2], [770, 2]),
            max_nfev=100,
        )
        x = np.r_[a_focal, afit.x]
    args, R, err = reg(x, True)
    # Rays from the top of each person's head to its cast shadow meet at a solar vanishing point.
    l = np.cross(np.c_[ha[::2], np.ones(2)], np.c_[ha[1::2], np.ones(2)])
    vp = np.cross(l[0], l[1])
    av = rays((vp[:2] / vp[2])[None], *args)[0]
    ela = deg(np.arctan2(1, np.linalg.norm(av)))
    avb = av @ R
    beara = deg(np.arctan2(avb[1], -avb[0]))
    azA, elA = sunA()
    azB = azA + bearb.mean() - beara
    elB = elb.mean()
    answer = invert(azB, elB)
    if verbose:
        print("A f, horizon, roll", x, "B f, pitch", c)
        print("B four lamp height/camera height", h)
        print("B four lamp-derived elevation", elb, "shadow angles", bearb)
        print("Ground residuals in lamp heights", np.linalg.norm(err, axis=1))
        print(
            "A sunlight vanishing point",
            vp[:2] / vp[2],
            "A elevation [image, clock]",
            np.round([ela, elA], 3),
        )
        print("A to B ground rotation", round(deg(np.arctan2(R[0, 1], R[0, 0])), 3))
        print("B az, el", np.round([azB, elB], 3), "candidates", dates(answer))
    return np.r_[azB, elB, answer, ela - elA, x[0], c[0]]


if __name__ == "__main__":
    result = solve(verbose=True)
