from pathlib import Path
import numpy as np
import cv2 as cv
from scipy.spatial.transform import Rotation
import sys, json


def counts(raw):
    u = np.fromfile(raw, "<u4")
    h = np.flatnonzero(u == 0xCAFE1122)
    zero = (int(u[h[0] + 1]) + int(u[h[0] + 2]) * 2**32) * 1e-8
    keep = np.ones(len(u), bool)
    keep[h[:, None] + np.arange(3)] = False
    q = u[keep]
    m, v = q[: (len(q) // 2) * 2].reshape(-1, 2).T
    k = np.flatnonzero((v >> 28) == 8)[0]
    m = m[k:]
    v = v[k:]
    ty = v >> 28
    k = np.maximum.accumulate(np.where(ty == 8, np.arange(len(v)), 0))
    time = (v[k].astype("int64") & ((1 << 28) - 1)) * 64 + ((v >> 22) & 63)
    t = time - time[0] - 1980000
    y = v & 2047
    x = (v >> 11) & 2047
    on = np.where((ty < 2) & (t >= 0) & (t < 300000) & (y < 90))[0]
    a = np.zeros((150, 90, 124), np.uint16)
    for i in range(32):
        r = x[on] + i
        j = on[(((m[on] >> i) & 1) == 1) & (r >= 120) & (r < 182)]
        np.add.at(a, (t[j] // 2000, y[j], x[j] + i - 120 + 62 * ty[j]), 1)
    assert a.max() <= 8
    return np.uint8(a * 30), zero


def motion(csv, zero, offset=0.0, lo=0.05, hi=0.15):
    u = np.genfromtxt(csv, delimiter=",", skip_header=1)
    times = u[:, -1] - zero - offset
    valid = (
        (np.abs(np.linalg.norm(u[:, 3:7], axis=1) - 1) < 0.01)
        & (times >= 1.98)
        & (times < 2.28)
    )
    q = Rotation.from_quat(u[valid, 3:7])
    t = times[valid]
    i, j = np.triu_indices(len(t), k=1)
    ok = (t[j] - t[i] >= lo - 1.0e-6) & (t[j] - t[i] <= hi + 1.0e-6)
    i = i[ok]
    j = j[ok]
    omega = (q[j] * q[i].inv()).as_rotvec() / (t[j] - t[i])[:, None]
    w = omega[:, [1, 2, 0]] * [1, -1, -1]
    speed = np.linalg.norm(w, axis=1)
    usable = np.abs(speed / np.median(speed) - 1) < 0.30
    return np.median(w[usable], axis=0), w


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    out, start = counts(sys.argv[1])
    cap = cv.VideoCapture(str(root / "environment/assets/pulses.mp4"))
    observed = []
    while cap.grab():
        observed.append(cap.retrieve()[1])
    assert np.array_equal(np.array(observed), np.repeat(out[:, :, :, None], 3, axis=-1))
    ref, w = motion(sys.argv[2], start)
    assert np.allclose(
        ref,
        json.loads((root / "tests/gt.json").read_text())["omega"],
        rtol=0,
        atol=1.0e-8,
    )
    print(
        "Events",
        int(out.sum() // 30),
        "omega",
        ref,
        "pairs",
        len(w),
        "in 2.5",
        np.sum(np.linalg.norm(w - ref, axis=1) < 2.5),
    )
    for l in [-0.08, -0.06, -0.04, -0.02, 0, 0.02, 0.04, 0.06, 0.08, 0.1]:
        v, w = motion(sys.argv[2], start, l)
        print(
            l,
            v.round(4),
            round(float(np.linalg.norm(v - ref)), 4),
            len(w),
            np.sum(np.linalg.norm(w - v, axis=1) < 2.5),
        )
