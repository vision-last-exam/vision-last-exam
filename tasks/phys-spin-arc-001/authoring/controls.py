"""Run from the task directory with NumPy, SciPy, OpenCV."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
import cv2 as cv
import runpy, json, itertools

code = runpy.run_path("solution/solve.py")
pic = code["clean"](code["read"](Path("environment/assets")))
p = code["fit"](pic)
gt = np.array(json.loads(Path("tests/gt.json").read_text())["omega"])


def lift(j, U):
    t = np.full(len(U), j)
    x, y, r, s = code["model"](p, t)
    b = code["axes"](p, t)
    xy = (U - np.c_[x, y]) / np.c_[r, s]
    z = -np.sqrt(np.maximum(1.06**2 - (xy**2).sum(1), 0))
    return np.einsum("ni,nij->nj", np.c_[xy, z], b)


def whole(frames, first, window, dt, radius, percentile, method):
    idx = np.arange(4, 146, dt)
    centers = np.stack(code["model"](p, idx), 1)
    L = []
    for j in idx:
        im = frames[j - window // 2 : j + window // 2].sum(0)
        L.append(cv.GaussianBlur(np.uint8(np.minimum(im * 84, 255)), (5, 5), 0.8))
    K = []
    for i, (a, b) in enumerate(zip(L, L[1:])):
        u, v, r, s = centers[i]
        mask = np.zeros_like(a)
        cv.ellipse(
            mask,
            (round(u), round(v)),
            (round(r * percentile), round(s * percentile)),
            0,
            0,
            360,
            255,
            -1,
        )
        P = cv.goodFeaturesToTrack(a, 20, 0.04, 4, mask=mask)
        if P is None:
            continue
        P = P.reshape(-1, 2)
        if method == "pyr":
            T, st, _ = cv.calcOpticalFlowPyrLK(
                a, b, P, None, winSize=(radius, radius), maxLevel=2
            )
            ok = st[:, 0] > 0
            P, T = P[ok], T[ok]
        else:
            flow = cv.calcOpticalFlowFarneback(a, b, None, 0.5, 3, radius, 3, 5, 1.2, 0)
            T = P + flow[P[:, 1].astype(int), P[:, 0].astype(int)]
        if len(T) == 0:
            continue
        U, V = lift(idx[i], P), lift(idx[i + 1], T)
        K.append(np.c_[U, V])
    if not K:
        return None
    rows = np.concatenate(K)

    def fun(w):
        return (
            Rotation.from_rotvec(w * (dt * 0.002)).apply(rows[:, :3]) - rows[:, 3:]
        ).ravel()

    w = least_squares(fun, np.zeros(3), f_scale=0.04, loss="soft_l1").x
    vec = Rotation.from_rotvec([0.03, 0.05, 0.08]).apply(w)
    return float(np.linalg.norm(vec - gt))


if __name__ == "__main__":
    tracks = [code["pts"](pic, p, t) for t in code["marks"]()]

    def score(tracks, a=1.06, f=185):
        w, r = code["ang"](p, tracks, rad=a, f=f)
        return float(np.linalg.norm(w - gt))

    def report(v):
        print(
            "pass",
            sum(x <= 2.5 for x in v),
            "of",
            len(v),
            "min median max",
            np.round(np.percentile(v, [0, 50, 100]), 3),
            flush=True,
        )

    print(
        "reference",
        score(tracks),
        "single tracks",
        [round(score([t]), 3) for t in tracks],
    )
    print(
        "leave one out",
        [round(score(tracks[:i] + tracks[i + 1 :]), 3) for i in range(5)],
    )
    print("radius and focal scale")
    report(
        [
            score(tracks, r, f)
            for r, f in itertools.product(
                [1, 1.03, 1.06, 1.09, 1.12], [165, 175, 185, 195, 205]
            )
        ]
    )
    rng = np.random.default_rng(99)
    for sigma in [0.25, 0.5, 1.0]:
        print("jitter", sigma)
        report(
            [
                score(
                    [v + rng.normal(size=v.shape) * [0, sigma, sigma] for v in tracks]
                )
                for i in range(60)
            ]
        )
    for method in ["pyr", "dense"]:
        for frac in [0.6, 0.85, 1.15]:
            values = [
                whole(pic, p, w, t, r, frac, method)
                for w, t, r in itertools.product([2, 4, 8], [5, 10], [7, 11, 17, 25])
            ]
            print(method, frac)
            report([x if x is not None else 1e5 for x in values])
