"""Run from task root with the extracted session directory as argument."""

from pathlib import Path
import json, sys
import numpy as np
from scipy.spatial.transform import Rotation as Rot
import xml.etree.ElementTree as ET
import cv2 as cv

stem = "20190620_PigeonPostureDataset4_session07."
p = Path(sys.argv[1])


def find(k):
    a = p / (stem + k)
    return a if a.exists() else p / k


q = np.genfromtxt(find("csv"), delimiter=",", skip_header=5)
r = q[:240:2]
a = json.loads(Path("environment/assets/rig.json").read_text())
assert np.array_equal(r[:, 0], np.arange(1, 240, 2))
assert np.array_equal(r[:, 9:13], a["head"])
assert np.array_equal(a["fixes"], np.c_[np.arange(0, 120, 25), r[::25, 13:16]])
assert np.array_equal(
    np.array(
        [
            float(l.split("=")[-1])
            for l in find("head.mp").read_text().splitlines()
            if "=" in l
        ]
    ).reshape(-1, 3),
    a["head_markers"],
)
assert np.array_equal(r[0, 6:9], a["initial_mm"])
w = np.array(a["attitudes"])
assert np.array_equal(w[:, 0], np.r_[0:120:10, 119])
assert np.array_equal(w[:, 1:], r[w[:, 0].astype(int), 2:6])
shape = np.array(
    [
        float(l.split("=")[-1])
        for l in find("body.mp").read_text().splitlines()
        if "=" in l
    ]
).reshape(-1, 3)
assert np.array_equal(shape, a["markers"])
H = Rot.from_quat(r[:, 9:13]).as_matrix()
B = Rot.from_quat(r[:, 2:6]).as_matrix()
# Solve in world coordinates for both fixed local points at once.
A = np.concatenate((H, -B), axis=2).reshape(-1, 6)
v = (r[:, 6:9] - r[:, 13:16]).ravel()
rot = Rot.from_matrix(H)
delta = np.rad2deg((rot[1:] * rot[:-1].inv()).magnitude())
keep = np.ones(len(r), bool)
keep[1:-1] = np.minimum(delta[1:], delta[:-1]) <= 90
for limit in [45, 60, 120, 150]:
    assert np.array_equal(keep[1:-1], np.minimum(delta[1:], delta[:-1]) <= limit)
print(
    "Isolated rotations",
    [(int(i), delta[i - 1 : i + 1].round(1)) for i in np.where(~keep)[0]],
)
old = np.linalg.lstsq(A, v, rcond=None)[0]
A = A[keep.repeat(3)]
v = v[keep.repeat(3)]
x, _, rank, s = np.linalg.lstsq(A, v, rcond=None)
print("All frames", old[:3], "point difference", np.linalg.norm(old[:3] - x[:3]))
print("frame pairs, rank, condition number", keep.sum(), rank, s[0] / s[-1])
print("h, b, RMS in mm", x[:3], x[3:], np.sqrt(np.sum((A @ x - v) ** 2) / keep.sum()))
assert rank == 6
assert np.array_equal(
    np.round(x[:3], 3), json.loads(Path("tests/gt.json").read_text())["mm"]
)
tab = ET.parse(find("xcp"))
vid = cv.VideoCapture("environment/assets/stereo.mp4")
caps = []
for cam, offset, known in zip(
    ["2119571", "2118670"], [(288, 200), (1280, 256)], a["cameras"]
):
    frame = tab.find(f'.//Camera[@DEVICEID="{cam}"]//KeyFrame')

    def read(k):
        return np.fromstring(frame.get(k), sep=" ")

    U = Rot.from_quat(read("ORIENTATION")).as_matrix()
    X = read("POSITION")
    assert np.allclose(known["U"], U) and np.allclose(known["P"], X)
    assert np.isclose(known["f"], float(frame.get("FOCAL_LENGTH"))) and np.allclose(
        known["o"], read("PRINCIPAL_POINT") - offset
    )
    rec = np.genfromtxt(find(cam + ".database.csv"), delimiter=",", skip_header=1)[:60]
    assert np.array_equal(rec[:, 0], np.arange(0, 120, 2))
    # The archive's landmark table lists video frames 0,2,... in camera space.
    pp = rec[:, 15:36].reshape(-1, 7, 3)
    pp[pp[..., 2] < 1] = np.nan
    pp = pp @ U + X
    check = []
    for j in [-1, 0, 1]:
        e = q[16 + j : 240 + j : 4]
        y = []
        for k, pts in [(2, pp[4:, 4:]), (9, pp[4:, :4])]:
            ok = (
                np.isfinite(e).all(1)
                & np.isfinite(pts).all((1, 2))
                & (np.linalg.norm(e[:, k : k + 4], axis=1) > 0.9)
            )
            z = (pts[ok] - e[ok, None, k + 4 : k + 7]) @ Rot.from_quat(
                e[ok, k : k + 4]
            ).as_matrix()
            y.append(float(np.sqrt(z.var(0).sum(-1).mean())))
        check.append(y)
    print(cam, "dispersion at -1,0,+1 motion capture row", np.round(check, 6))
    assert max(check[1]) < 0.001
    cap = cv.VideoCapture(str(find(cam + ".avi")))
    assert cap.get(cv.CAP_PROP_FPS) == 50
    caps.append((cap, *offset))
d = []
for i in range(120):
    frame = np.hstack([cap.read()[1][y : y + 280, x : x + 384] for cap, x, y in caps])
    d.append(cv.absdiff(frame, vid.read()[1]).mean())
print("Mean absolute channel difference after video encoding", np.mean(d))
assert max(d) < 7 and not vid.read()[0]
