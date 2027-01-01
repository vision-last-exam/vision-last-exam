"""Optional author-side registration, with the two original match files.

Run python register_edits.py VIEWING_EDIT FULL_MATCH > registration.csv.
Both source files are private calibration inputs. Neither is needed by the solver.
Report the local edit-to-match alignment around the viewer's selected crop.
"""

import sys

import cv2 as cv
import numpy as np

cv.setNumThreads(2)
s = cv.VideoCapture(sys.argv[1])
r = cv.VideoCapture(sys.argv[2])


def get(v, i):
    v.set(1, i)
    return cv.cvtColor(v.read()[1], 6)


def reg(i, j):
    h = cv.SIFT_create(nfeatures=2500)
    a, b = get(s, i), get(r, j)
    p, u = h.detectAndCompute(a, None)
    q, v = h.detectAndCompute(b, None)
    matches = cv.BFMatcher().knnMatch(u, v, k=2)
    good = [x for x, y in matches if x.distance < 0.73 * y.distance]
    mat, mask = cv.estimateAffinePartial2D(
        np.float32([p[m.queryIdx].pt for m in good]),
        np.float32([q[m.trainIdx].pt for m in good]),
        ransacReprojThreshold=2,
    )
    return mat, int(mask.sum())


mats = []
for i in (0, 150, 350, 580, 810, 1000, 1400, 1600):
    m, count = reg(i, i + 102)
    if count < 10:
        raise ValueError("Insufficient feature matches")
    mats.append(m)
m = np.median(mats, 0)
s.set(1, 0)
r.set(1, 0)


def prep(g):
    return cv.resize(
        cv.GaussianBlur(g[95:557, 216:1194], (5, 5), 1),
        (326, 154),
        interpolation=cv.INTER_AREA,
    )


ref = []
for j in range(931):
    ok, f = r.read()
    ref.append(prep(cv.cvtColor(f, 6)))
ref = np.array(ref)
res = []
for i in range(747):
    if i < 568:
        s.grab()
        continue
    ok, f = s.read()
    a = prep(cv.warpAffine(cv.cvtColor(f, 6), m, (1280, 720)))
    inds = np.arange(max(0, i + 5), min(len(ref), i + 185))
    err = np.mean(np.abs(ref[inds].astype(np.int16) - a), axis=(1, 2))
    ix = np.argsort(err)
    j = int(inds[ix[0]])
    res.append([i, j, j * 1001 / 30000 - i / 30, float(err[ix[0]]), float(err[ix[1]])])
print("edit_frame,source_frame,offset_seconds,mae,next_mae")
for row in res:
    print(f"{row[0]},{row[1]},{row[2]:.7f},{row[3]:.4f},{row[4]:.4f}")
