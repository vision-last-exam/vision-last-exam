from control_setup import (
    X,
    Z,
    x,
    a,
    B,
    H,
    r,
    T,
    keys,
    np,
    calc,
    grade,
    track,
    collapse,
    keep,
)

print(
    "base",
    grade(Z),
    "head position percentiles",
    np.percentile(np.linalg.norm(Z - T, axis=1)[keep], [25, 50, 90]),
)
print(
    "anchors only", np.linalg.norm(collapse(B[keys], X[keys], H[keys], T[keys]) - x[:3])
)
print(
    "linear",
    grade(np.stack([np.interp(np.arange(len(H)), keys, t) for t in T[keys].T], 1)),
)
print("backpack only", grade(X + B @ (B[0].T @ (T[0] - X[0]))))
print("stationary backpack", grade(Z, np.tile(X[0], (len(X), 1))))
from scipy.interpolate import CubicSpline

for offset in (False, True):
    base = X if offset else np.zeros_like(X)
    for mode in ("natural", "not-a-knot"):
        print(
            "spline relative to body",
            offset,
            mode,
            grade(
                base
                + CubicSpline(keys, (T - base)[keys], bc_type=mode)(np.arange(len(H)))
            ),
        )
for band in (16, 21, 26):
    for limit in (30, 45, 50, 55, 60, 65, 70):
        print(
            "band,limit,error",
            band,
            limit,
            round(grade(calc(band=band, limit=limit, th=120)), 3),
            flush=True,
        )
for th in [100, 110, 122, 130, 140]:
    print("threshold", th, grade(calc(th=th)))
for bw in [0.1, 0.25, 0.5, 1, 2, 4]:
    print("orientation kernel", bw, grade(calc(kernel=bw)))
for acc in [0.45, 0.6, 0.75, 0.9]:
    for sigma in [0.7, 1.5, 3]:
        print(
            "damping,scale,error",
            acc,
            sigma,
            round(grade(Z, track(acc, sigma)), 3),
            flush=True,
        )
