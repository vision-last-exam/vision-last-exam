import cv2 as cv
import numpy as np
import json
from pathlib import Path
import sys
from itertools import combinations
from scipy.optimize import least_squares


def get_scale(views, poses, projection):
    left, right = projection
    values = []
    for i, frame in enumerate(views[:-2]):
        a, b = frame
        c = views[i + 2][0]
        pt = cv.goodFeaturesToTrack(a, 600, 0.003, 6, blockSize=5)

        def track(b):
            q, ok, _ = cv.calcOpticalFlowPyrLK(a, b, pt, None, winSize=(15, 15))
            r, ok2, _ = cv.calcOpticalFlowPyrLK(b, a, q, None, winSize=(15, 15))
            flag = ok[:, 0] & ok2[:, 0] & (np.linalg.norm(pt - r, axis=2)[:, 0] < 0.55)
            return q[:, 0], flag.astype(bool)

        x = pt[:, 0]
        y, keep = track(b)
        z, ok = track(c)
        keep &= ok & (abs(x[:, 1] - y[:, 1]) < 0.6) & (x[:, 0] - y[:, 0] > 4)
        keep &= z[:, 0] - x[:, 0] > 8
        if not keep.any():
            continue
        p = cv.triangulatePoints(
            left, right, x[keep].T.astype(float), y[keep].T.astype(float)
        )
        j = i + 2
        R, t = poses[i, :, :3], poses[i, :, 3]
        S, u = poses[j, :, :3], poses[j, :, 3]
        base = left[:, :3] @ S.T @ R @ (p[:3] / p[3]) + left[:, 3:]
        d = left[:, :3] @ S.T @ (t - u)
        q = z[keep, 0]
        scales = (q * base[2] - base[0]) / (d[0] - q * d[2])
        values.extend(np.c_[scales, x[keep, 0] - y[keep, 0]])
    # Fit a common disparity zero-point error as a nuisance parameter.
    # Naive depth is baseline*f/d, so scale_obs*d = scale*(d + bias).
    estimates, disp = np.array(values).T
    design = np.column_stack((disp, np.ones(len(disp))))
    fit = least_squares(
        lambda p: design @ p - disp * estimates, np.zeros(2), loss="soft_l1", f_scale=30
    )
    return float(fit.x[0])


# Hand marks in the upper view, at the rear emblem or centre of plate patch.
# Each list starts at the given frame.
marks = [
    (2, [135, 190, 262]),
    (4, [162, 221, 316]),
    (6, [155, 222, 337]),
    (8, [184, 256, 388]),
    (10, [196, 273, 440]),
    (11, [148, 206, 308]),
    (12, [151, 200, 270, 393]),
    (13, [103, 147, 198, 278, 426]),
    (17, [78, 92, 121, 155, 214, 310, 485]),
    (22, [94, 125, 161, 219, 321, 485]),
    (24, [115, 150, 191, 248, 334, 465]),
    (28, [199, 245, 303, 385, 482]),
    (32, [123, 144, 171, 204, 245, 297, 364]),
    (36, [83, 93, 108, 118, 133, 145, 157, 175, 192, 210, 234, 251]),
]


def recover(rig, scale, angle=45):
    T = np.array(rig["poses"])
    P = np.array(rig["projections"])[0]
    out = []
    for (start, marks_x), (length, width) in zip(marks, rig["footprints"].values()):
        A, b = [], []
        for i, u in enumerate(marks_x, start):
            r = T[i, :, :3] @ (P[0, :3] - u * P[2, :3])
            A.append(r[[0, 2]])
            b.append(r @ (scale * T[i, :, 3]) + u * P[2, 3] - P[0, 3] - r[1])
        x, z = np.linalg.lstsq(A, b, rcond=None)[0]
        a = np.deg2rad(angle)
        shift = length / 2 - 0.1
        out.append((x + shift * np.cos(a), z + shift * np.sin(a), angle, length, width))
    return np.array(out)


def optimize(rows):
    # Project the centre and the two half axes onto all track normals.
    x, z, a, l, w = rows.T[:, :, None]
    h = np.deg2rad(np.arange(601) / 10)
    q = z * np.cos(h) - x * np.sin(h)
    d = np.deg2rad(a) - h
    radius = (l * np.abs(np.sin(d)) + w * np.abs(np.cos(d))) / 2
    best = -np.inf
    for i, j, k in combinations(range(1, 13), 3):
        if j - i < 2 or k - j < 2:
            continue
        lo, hi = q - radius, q + radius
        hi[[i, j, k]] = -np.inf
        lo[[i, j, k]] = np.inf
        lower = np.maximum.reduce(
            [hi[:n].max(0) - 12 * b for b, n in enumerate((i, j, k))]
        )
        upper = np.minimum.reduce(
            [lo[n + 1 :].min(0) - 12 * b for b, n in enumerate((i, j, k))]
        )
        m = int(np.argmax(upper - lower))
        if upper[m] - lower[m] > best:
            best = upper[m] - lower[m]
            answer = dict(
                move="".join(chr(65 + n) for n in (i, j, k)),
                heading=m,
                offset=round(500 * (upper[m] + lower[m])),
            )
    return answer


def main(work):
    rig = json.loads((work / "rig.json").read_text())
    cap = cv.VideoCapture(str(work / "row.mp4"))
    views = [
        cv.cvtColor(cap.read()[1], cv.COLOR_BGR2GRAY).reshape(2, 274, 560)
        for _ in rig["poses"]
    ]
    cap.release()
    scale = get_scale(views, np.array(rig["poses"]), np.array(rig["projections"]))
    print("Estimated displacement (m)", scale)
    rows = recover(rig, scale)
    answer = optimize(rows)
    print(answer)
    (work / "answer.json").write_text(json.dumps(answer) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
