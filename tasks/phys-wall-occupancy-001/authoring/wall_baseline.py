"""Blind estimate by matching the repeated patterns of reflected light."""

import json
import sys
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d as smooth


def read(path):
    video = cv2.VideoCapture(path)
    tiles, marks = [], []
    while True:
        ok, frame = video.read()
        if not ok:
            break
        # Do not include the marker strip in the features.
        tiles.append(frame[:128].reshape(8, 16, 8, 16, 3).mean(axis=(1, 3, 4)))
        if len(marks) < 250:
            bar = frame[131:141].mean(axis=0)
            yellow = np.minimum(bar[:, 1], bar[:, 2]) - bar[:, 0]
            marks.append(np.where(yellow > yellow.max() / 2)[0].mean())
    video.release()
    return np.array(tiles), np.array(marks)


def match(sim, event, lag, span, radius):
    shifts = np.arange(lag - radius, lag + radius + 1)
    score = []
    for dt in shifts:
        ix = np.arange(max(0, event - span), min(event + span, len(sim) - dt))
        score.append(sim[ix, ix + dt].mean() if len(ix) >= span // 2 else -np.inf)
    return int(event + shifts[np.argmax(score)])


def solve(tiles, marks):
    right = marks >= 64
    cross = np.flatnonzero(right[1:] != right[:-1]) + 1
    assert len(cross) == 2 and right[-1]
    print("Calibration crossing frames (1-based)", cross + 1)
    estimates, periods = [], []
    for order in (0, 1, 2):
        for scale in (20, 35, 60):
            # Analyze the brightness and its first two spatial derivatives.
            # Suppress noise and remove changes in mean wall brightness.
            z = smooth(tiles, 1, axis=2, order=order).reshape(len(tiles), -1)
            z = smooth(z, 2, axis=0) - smooth(z, scale, axis=0)
            z -= z.mean(axis=1, keepdims=True)
            z /= np.maximum(1e-8, np.linalg.norm(z, axis=1, keepdims=True))
            sim = z @ z.T
            # The labeled sequence covers roughly one trip.
            lags = np.arange(len(marks) * 2 // 3, len(marks) * 4 // 3)
            period = int(lags[np.argmax([np.diag(sim, i).mean() for i in lags])])
            periods.append(period)
            for span in (40, 60, 80):

                def advance(events, cycles):
                    return [
                        match(sim, i, cycles * period, span, period // 8)
                        for i in events
                    ]

                first = advance(cross, 1)
                # Align to both the calibration and the preceding trip.
                estimates.extend([first + advance(cross, 2), first + advance(first, 1)])
    print("Period estimates", periods)
    print("Crossing frames (1-based), 10, 50 and 90 percentiles across methods")
    print(np.percentile(estimates, (10, 50, 90), axis=0) + 1)
    cuts = np.rint(np.median(estimates, axis=0)).astype(int)
    # Assume both repeats cross the midpoint twice.
    idx = np.arange(len(marks), len(tiles))
    state = np.searchsorted(cuts, idx, side="right") % 2 == 0
    return {"counts": state.reshape(-1, 60).sum(axis=1).tolist()}


if __name__ == "__main__":
    result = solve(*read(sys.argv[1]))
    print(result)
    with open(sys.argv[2], "w", encoding="utf8") as out:
        json.dump(result, out)
        out.write("\n")
