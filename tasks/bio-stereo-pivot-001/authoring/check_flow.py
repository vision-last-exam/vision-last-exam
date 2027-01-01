"""Compare image displacements near backpack features to the two pose estimates."""

import json, cv2 as cv, numpy as np
from pathlib import Path


def project(label, cameras, markers):
    q = np.loadtxt(f"authoring/pose_{label}.csv", delimiter=",")
    pts = markers @ q[:, :9].reshape(-1, 3, 3).transpose(0, 2, 1) + q[:, None, 9:12]
    out = []
    for c in cameras:
        u = (pts - c["P"]) @ np.array(c["U"]).T
        out.append(u[:, :, :2] / u[:, :, 2:] * c["f"] + c["o"])
    return np.stack(out, 1)


def flow(x, y, v, win):
    p = v.astype(np.float32).reshape(-1, 1, 2)
    kw = dict(winSize=(win, win), maxLevel=2)
    q, m, _ = cv.calcOpticalFlowPyrLK(x, y, p, None, **kw)
    r, n, _ = cv.calcOpticalFlowPyrLK(y, x, q, None, **kw)
    ok = (m * n > 0) & (np.linalg.norm(r - p, axis=2) < 1.0)
    return q.reshape(-1, 2) - v, ok.ravel()


def test(V, m, side, start, end, win, lag):
    a, b = m[:, :, side]
    records = []
    for j in range(start, end):
        i = j - lag
        origin = (a[i] + b[i]) / 2
        pts, ok = flow(V[i, side], V[j, side], origin, win)
        result = np.stack(
            [np.linalg.norm(tr[j] - tr[i] - pts, axis=1) for tr in (a, b)], 1
        )
        records.extend(result[ok])
    return len(records), np.median(records, 0) if records else (np.nan, np.nan)


if __name__ == "__main__":
    cfg = json.loads(Path("environment/assets/rig.json").read_text())
    m = np.stack([project(i, cfg["cameras"], np.array(cfg["markers"])) for i in "ab"])
    cap = cv.VideoCapture("environment/assets/stereo.mp4")
    V = np.stack(
        np.split(np.stack([cap.read()[1][:, :, 1] for _ in range(120)]), 2, axis=2),
        axis=1,
    )
    for side in [0, 1]:
        for j in [90, 110]:
            for lag in [5, 10, 15, 20]:
                print(
                    side,
                    j,
                    lag,
                    " ".join(
                        f"{w} {n} {e[0]:.2f}/{e[1]:.2f}"
                        for w in (9, 13, 17, 21, 25)
                        for n, e in [test(V, m, side, j, j + 10, w, lag)]
                    ),
                )
