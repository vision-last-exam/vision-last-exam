"""Analyze the measured local frequency vectors, with different starting points.
Run from the task folder, using NumPy and SciPy.
"""

import numpy as np
from scipy.optimize import least_squares


def basis(x, y, degree):
    # d(phi)/dx and d(phi)/dy for one polynomial phase surface
    def coeff(i, j, s, t):
        if i < s or j < t:
            return np.zeros(len(x))
        return (i if s else 1) * (j if t else 1) * x ** (i - s) * y ** (j - t)

    powers = [(i, n - i) for n in range(1, degree + 1) for i in range(n + 1)]
    return np.vstack(
        [
            np.column_stack([coeff(i, j, s, t) for i, j in powers])
            for s, t in [(1, 0), (0, 1)]
        ]
    )


def align(rows, degree, dx=330, dy=0):
    def parts(d):
        for k in (0, 1):
            side, kind, u, v, fx, fy = rows[rows[:, 1] == k].T
            yield (
                basis(
                    (u + d[0] * side - 224) / 224, (v + d[1] * side - 112) / 224, degree
                ),
                np.r_[fx, fy],
            )

    p = [np.linalg.lstsq(B, y, rcond=None)[0] for B, y in parts((dx, dy))]

    def residual(x):
        return np.concatenate(
            [B @ b - y for b, (B, y) in zip(np.split(x[2:], 2), parts(x[:2]))]
        )

    sol = least_squares(
        residual,
        np.r_[dx, dy, *p],
        loss="soft_l1",
        f_scale=0.0006,
        x_scale="jac",
        max_nfev=150,
    )
    return sol.x[:2]


if __name__ == "__main__":
    a = np.loadtxt("authoring/local_waves.csv", delimiter=",")
    print(
        "windows",
        len(a),
        "side and direction counts",
        np.bincount((a[:, 0] * 2 + a[:, 1]).astype(int)),
    )
    v = np.rint((a[:, 2] + a[:, 3] - 56) / 16).astype(int) % 2
    for degree in (2, 3, 4):
        for rows in (a, a[v == 0], a[v == 1]):
            print(
                degree,
                len(rows),
                np.round(
                    [
                        align(rows, degree, x, y)
                        for x, y in [(260, 80), (330, 0), (410, -80)]
                    ],
                    2,
                ).tolist(),
                flush=True,
            )
