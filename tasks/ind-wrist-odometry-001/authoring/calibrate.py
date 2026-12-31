"""Fit a static camera to manually located housings in calibration frames."""

import numpy as np
from geometry import pose, project
from scipy.optimize import least_squares

# Frame, then left and right elbow and wrist (x,y). Zeros are omitted.
ann = np.asarray(
    [
        [115, 108, 99, 165, 47, 293, 130, 295, 7],
        [230, 0, 0, 45, 78, 247, 83, 202, 22],
        [400, 63, 140, 101, 34, 0, 0, 313, 117],
        [720, 62, 123, 94, 29, 251, 91, 212, 11],
        [850, 62, 123, 94, 29, 0, 0, 0, 0],
        [1265, 50, 153, 87, 42, 274, 130, 201, 67],
        [1458, 0, 0, 67, 59, 270, 115, 208, 28],
        [1591, 62, 158, 121, 51, 278, 110, 226, 27],
        [1997, 41, 161, 37, 49, 242, 96, 185, 44],
        [2143, 0, 0, 34, 61, 232, 91, 179, 39],
        [2814, 65, 127, 101, 24, 295, 128, 265, 25],
        [3077, 51, 140, 58, 29, 272, 111, 211, 52],
        [3250, 81, 112, 136, 31, 304, 162, 309, 32],
        [3442, 42, 155, 39, 41, 301, 95, 0, 0],
        [3680, 72, 110, 105, 25, 278, 114, 252, 8],
        [3841, 63, 112, 94, 23, 0, 0, 310, 108],
        [4375, 50, 143, 89, 67, 292, 156, 247, 62],
        [4521, 52, 149, 92, 67, 0, 0, 276, 82],
        [4731, 0, 0, 70, 120, 265, 116, 188, 66],
        [5050, 0, 0, 45, 94, 0, 0, 0, 0],
        [5327, 0, 0, 48, 92, 307, 177, 293, 39],
    ]
)


def joints(q, side, p):
    _, E, W, _, _, _ = pose(q, side, p)
    return project(np.stack([E, W], 1), p)


def calibrate(row):
    init = np.array(
        [204.0, -0.03, 0.0, 0.0, 0.0, 300.0, 1040.0, -0.15, 600.0, -0.2, 0.2, 0.03]
    )
    q = np.asarray([row[t] for t in ann[:, 0]]).reshape(-1, 2, 3) * 1e-6
    obs = ann[:, 1:].reshape(-1, 2, 2, 2)

    def score(p):
        y = np.stack([joints(q[:, s], s, p) for s in range(2)], 1)
        d = y - obs
        return np.r_[
            d[obs > 0].flatten(),
            (p - init)
            / np.array([55, 0.25, 0.11, 0.07, 23, 140, 145, 0.3, 90, 0.35, 0.35, 0.16])
            * 2.0,
        ]

    fit = least_squares(score, init, loss="soft_l1", f_scale=3, x_scale="jac")
    p = fit.x
    pred = np.stack([joints(q[:, s], s, p) for s in range(2)], 1)
    print("calibrated", p)
    print("error", np.percentile(np.abs((pred - obs)[obs > 0]), [10, 50, 90, 95]))
    return p
