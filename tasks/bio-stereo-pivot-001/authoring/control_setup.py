from recompute import r, a, H, keep, x
import sys, cv2 as cv, numpy as np
from pathlib import Path

sys.path.insert(0, str(Path("solution").resolve()))
from solve import estimate, fast, collapse, along, Rotation, Slerp

cap = cv.VideoCapture("environment/assets/stereo.mp4")
V = np.stack(np.split(np.stack([cap.read()[1] for _ in r]), 2, 2), axis=1)
F = np.stack([fast(v) for v in V.transpose(1, 0, 2, 3, 4)], 1)
cams = [{k: np.asarray(v) for k, v in cam.items()} for cam in a["cameras"]]
w = np.array(a["attitudes"])
B = Slerp(w[:, 0], Rotation.from_quat(w[:, 1:]))(np.arange(len(r))).as_matrix()


def track(acc=0.75, sigma=1.5):
    return along(
        cams,
        np.array(a["markers"]),
        B,
        np.array(a["initial_mm"]),
        F,
        acc=acc,
        sigma=sigma,
    )


X = track()
T = r[:, 13:16]


def grade(Z, P=X):
    return np.linalg.norm(collapse(B[keep], P[keep], H[keep], Z[keep]) - x[:3])


keys = np.array(a["fixes"])[:, 0].astype(int)


def calc(**params):
    return estimate(cams, V, H, np.array(a["head_markers"]), keys, T[keys], **params)


Z = calc()
