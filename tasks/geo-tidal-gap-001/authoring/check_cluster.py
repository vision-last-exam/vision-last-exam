"""Given the directory holding the full B2.mp4, test a possible misassociation from trial A."""

from pathlib import Path
import cv2 as cv
import numpy as np
import sys, json


def getframes():
    f = cv.VideoCapture(str(Path(sys.argv[1]) / "B2.mp4"))
    V = []
    for i in range(541):
        assert f.grab()
        if i % 3:
            continue
        m = f.retrieve()[1][475:605, 440:830, 1]
        V.append(m)
    return np.stack(V)


def block(v, k=6, q=80):
    # mean along x-advection. approximate px/s = 13
    b = []
    for j in range(0, len(v) - 10, 10):
        imgs = [
            np.roll(x, -round(i * 1.3), axis=1) for i, x in enumerate(v[j : j + 10])
        ]
        val = np.percentile(imgs, 50, axis=0)
        b.append(np.clip((val - 97) * 3, 0, 255).astype("u1"))
    return np.array(b)


def drift(U, w=22, v=180, pinit=(62, 77), step=13):
    images = [
        cv.GaussianBlur(np.maximum(x.astype("float32") - v, 0), (5, 5), 1) for x in U
    ]
    p = np.array(pinit)
    Z = []
    for j, x in enumerate(images):
        if j:
            p[0] += step
        near = np.int32(p)
        r = x[near[1] - w : near[1] + w, near[0] - w : near[0] + w]
        if j:
            sm = cv.matchTemplate(x, prev, cv.TM_CCORR_NORMED)
            a, b = near - w
            q = 7
            A = sm[b - q : b + q + 1, a - q : a + q + 1]
            if not A.size:
                break
            y1, x1 = np.unravel_index(A.argmax(), A.shape)
            p += np.array([x1, y1]) - q
            r = x[p[1] - w : p[1] + w, p[0] - w : p[0] + w]
            Z.append([*p, A.max()])
        else:
            Z.append([*p, 1.0])
        prev = r
    return np.array(Z)


if __name__ == "__main__":
    U = block(getframes())
    # rounded fit in trial A, then keep its dense cluster
    a = np.array(json.loads(Path("authoring/cluster.json").read_text()))
    r = a[:, 1:3] + a[:, 0, None] * [12.2706, 0.0274] - [332.90, -12.37]
    print("pairs and component RMS", len(a), np.sqrt((r**2).mean(0)))
    print(
        "distinct observation times", len(np.unique(a[:, 3])), len(np.unique(a[:, 4]))
    )
    print("left row span", np.min(a[:, 6]), np.max(a[:, 6]))
    # A flow-aligned median for each second, in coordinates at the start of that second.
    # Full-frame x starts at 440 and y at 475. The two crop origins are
    # (306,480) and (671,455). The last right point is measured at t=17.2.
    q = a[a[:, 4].argmax()]
    start = np.median(a[:, 5:7] - a[:, 3, None] * [12.2706, 0.0274], axis=0) + [-134, 5]
    end = q[7:9] + [231, -20] - [13 * (q[4] - 17), 0]
    for w in [12, 18, 22, 28]:
        x = drift(U, w, 100, np.rint(start).astype(int))
        y = drift(U[::-1], w, 100, np.rint(end).astype(int), -13)[::-1]
        assert len(x) == len(y) == 18
        d = y[:, :2] - x[:, :2]
        print(
            "half width",
            w,
            "seeds",
            x[0, :2],
            y[-1, :2],
            "median separation",
            np.median(d, axis=0),
            "minimum score",
            round(float(min(x[:, 2].min(), y[:, 2].min())), 3),
        )
        if w == 18:
            print("positions", np.c_[x[:, :2], y[:, :2]].astype(int).tolist())
