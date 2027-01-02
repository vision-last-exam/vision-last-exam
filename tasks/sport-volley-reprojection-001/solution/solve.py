"""Estimate timing from the early flights, then transfer the ball between views."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np


def candidates(frame):
    b, g, r = cv.split(frame[:650].astype(np.int16))
    mask = (r - b > 48) & (g - b > 26) & (r > 116) & (g > 93) & (r - g < 79)
    _, _, stats, centres = cv.connectedComponentsWithStats(mask.astype(np.uint8))
    _, _, w, h, s = stats.T
    keep = (
        (s > 30)
        & (s < 1300)
        & (w >= 4)
        & (h >= 4)
        & (w < 55)
        & (h < 55)
        & (s > w * h * 0.3)
    )
    keep &= (w > h * 0.4) & (w < h * 2.5)
    return centres[keep]


def track(path):
    cap = cv.VideoCapture(str(path))
    records = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        records.append(candidates(frame))
    cap.release()
    result = np.full((len(records), 2), np.nan)
    # Remove recurrent background blobs, then keep the highest moving patch.
    for i, points in enumerate(records):
        for p in sorted(points, key=lambda p: p[1]):
            count = sum(np.any(abs(a - p).sum(axis=1) < 5) for a in records[::6])
            if count < 4:
                result[i] = p
                break
    return result


def sample(track, time):
    ix = np.where(np.isfinite(track[:, 0]))[0]
    return np.column_stack([np.interp(time, ix, track[ix, k]) for k in (0, 1)])


# Four static controls read from the exposed panels. Bottom and top of the
# two net supports, starting on the side away from the referee platform.
posts = np.array(
    [
        [[183, 229], [181, 90], [665, 171], [660, 65]],
        [[408, 246], [410, 143], [856, 279], [855, 154]],
        [[634, 216], [633, 107], [152, 256], [157, 101]],
    ]
)
posts = posts.transpose(1, 0, 2).reshape(4, 6) * 1.6 + np.tile([0, 320], 3)


def contact(track):
    # Intersect the incoming and outgoing image arcs at the first reception.
    i = np.where(np.isfinite(track[:, 1]))[0]

    def arc(start, end):
        t = i[(i >= start) & (i <= end)]
        return np.polyfit(t, track[t, 1], 2)

    return min(np.roots(arc(33, 48) - arc(54, 66)), key=lambda t: abs(t - 50))


def solve(tracks, lag=None, static=True, model="fractional"):
    if lag is None:
        a, b, c = map(contact, tracks)
        lag = c - (a + b) / 2
        print("Contact fits, common lag", a, b, c, lag)

    def inputs(t):
        return np.column_stack([sample(v, t - lag) for v in tracks[:2]])

    time = np.r_[7:46, 59:90]
    xy = np.c_[inputs(time), sample(tracks[2], time)]
    if static:
        xy = np.vstack((xy, posts))
    norm = (xy - 600) / 500
    x, y = norm[:, :4], norm[:, 4:]
    m = np.c_[np.ones(len(x)), x]
    query = (inputs(np.arange(102, 207, 8)) - 600) / 500
    design = np.c_[np.ones(len(query)), query]
    if model == "fractional":
        # Fit a shared perspective denominator for both coordinates.
        a = np.c_[np.kron(m, np.eye(2)), -x.repeat(2, axis=0) * y.reshape(-1, 1)]
        coef = np.linalg.lstsq(a, y.ravel(), rcond=None)[0]
        pred = design @ coef[:10].reshape(5, 2) / (1 + query @ coef[10:])[:, None]
    else:
        pred = design @ np.linalg.lstsq(m, y, rcond=None)[0]
    return np.rint(pred * 500 + 600).astype(int)


def refine(path, x):
    cap = cv.VideoCapture(str(path))
    frames = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        frames.append(im[:590, 530:1000])
    cap.release()
    bg = np.median(frames[::3], axis=0)
    out = x.copy()
    for i, (u, v) in enumerate(x):
        u = int(round(u)) - 530
        v = int(round(v))
        if not (18 < u < 452 and 18 < v < 572):
            continue
        px = (slice(v - 17, v + 18), slice(u - 17, u + 18))
        diff = np.linalg.norm(frames[i][px] - bg[px], axis=2)
        yy, xx = np.mgrid[-17:18, -17:18]
        mask = (diff > 60) & (xx**2 + yy**2 < 15**2)
        if mask.sum() < 45:
            continue
        out[i] = [u + 530 + xx[mask].mean(), v + yy[mask].mean()]
    return out


def fill_gap(a, b, order=2, project=True):
    # In B the ball reaches a local maximum in image y at each contact.
    peaks = [120 + np.argmax(b[120:150, 1]), 150 + np.argmax(b[150:180, 1])]

    def knot(i):
        def fit(k):
            return np.polyfit(k, b[k, 1], 2)

        roots = np.roots(fit(np.arange(i - 10, i)) - fit(np.arange(i + 1, i + 11)))
        return min(roots, key=lambda t: abs(t - i))

    t0, t1 = map(knot, peaks)

    # Fit A's horizontal motion and its vertical difference from B. The
    # latter removes most of the common gravitational acceleration.
    def wing(times):
        y = np.c_[a[times, 0], a[times, 1] - b[times, 1]]
        coeff = np.polyfit(times, y, order)
        return lambda t: np.stack([np.polyval(c, t) for c in coeff.T], -1)

    incoming = np.arange(96, 120)
    outgoing = np.arange(180, 206)
    left = wing(incoming)
    right = wing(outgoing)

    # Local vertical curvature gives a first-order relative image scale
    # under the common gravity assumption. Use it to weight endpoint
    # projections along the middle flight, allowing the depth to change.
    def curvature(k):
        return np.polyfit(k, a[k, 1], 2)[0]

    ratio = curvature(incoming) / curvature(outgoing) if project else 1.0
    print("Flight boundaries and apparent scale ratio", t0, t1, ratio)
    filled = a.copy()
    t = np.arange(120, 180)
    s = np.clip((t - t0) / (t1 - t0), 0, 1)
    progress = (ratio * s / (1 - s + ratio * s))[:, None]
    bridge = left(t0) * (1 - progress) + right(t1) * progress
    filled[t] = np.where(
        (t < t0)[:, None], left(t), np.where((t > t1)[:, None], right(t), bridge)
    )
    filled[t, 1] += b[t, 1]
    return filled


def read_tracks(work):
    first, last, b, c = [track(work / (key + ".mp4")) for key in ("A1", "A2", "B", "C")]
    # On the two boundary flights include the dark panels of the moving
    # ball for sub-pixel trend estimates. Keep calibration frames unchanged.
    first[96:] = refine(work / "A1.mp4", first)[96:]
    last = refine(work / "A2.mp4", last)
    a = np.vstack([first, np.full((60, 2), np.nan), last])
    return a, b, c


def main(work):
    a, b, c = read_tracks(work)
    pred = solve([fill_gap(a, b), b, c])
    (work / "answer.json").write_text(json.dumps(dict(trail=pred.tolist())) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
