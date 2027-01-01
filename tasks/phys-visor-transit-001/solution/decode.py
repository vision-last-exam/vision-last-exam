"""Estimate both hidden light traces from the two public videos only."""
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares


def video(path, nblocks, measure):
    cap = cv2.VideoCapture(str(path))
    samples = []
    for _ in range(24*nblocks):
        ok, frame = cap.read()
        if not ok:
            raise ValueError("short video")
        samples.append(measure(frame))
    cap.release()
    return np.asarray(samples).reshape(nblocks, 24, -1)


def side(frame):
    # Four patches on the taped chassis. Stay clear of the fixed diagonal mask.
    boxes = [(205, 156, 55, 105), (215, 131, 35, 48), (245, 195, 34, 60), (218, 230, 68, 38)]
    result = []
    for x, y, w, h in boxes:
        b, _, r = frame[y:y+h, x:x+w].mean(axis=(0, 1))
        result.append(r-b)
    return np.r_[result, frame[46:92, 161:193, 1].ravel()]


def direct(frame):
    b, _, r = frame[:216, 64:240].astype(np.int32).transpose(2, 0, 1)
    return np.maximum(b-r, 0).reshape(2, 108, 176).sum(axis=(1, 2))


def read(work):
    data = video(work/"receiver.mp4", 20, side)
    sensor, shoulder = data[:, :, :4], data[:, :, 4:]
    reference = np.percentile(shoulder, 90, axis=1, keepdims=True)
    glint_loss = np.maximum(reference-shoulder-3, 0).mean(axis=2)
    sensor -= np.median(sensor, axis=1, keepdims=True)
    q = video(work/"calibration.mp4", 4, direct)
    quiet = np.median(q[:, [0, 1, 2, 21, 22, 23]], axis=1, keepdims=True)
    return np.dstack((sensor, glint_loss)), np.maximum(1-q/quiet, 0)


def phase(sensor):
    # Changes of visor color and a dark reflection crossing the silver shoulder
    # arrive in opposite orders on the two sweep directions.
    color = sensor[:, :, [0, 3]].mean(axis=2)
    peak = gaussian_filter1d(color, 1, axis=1).argmax(axis=1)
    near = abs(np.arange(24)-peak[:, None]) <= 7
    dark = (sensor[:, :, 4]*near).argmax(axis=1)
    return peak, dark-peak


def direct_profile(t, motion, shape):
    """Two overlapping lobes in normalized transit time, one for each half of the ring."""
    start, travel, a, b = motion
    top_width, bottom_width, spill_top, spill_bottom = shape
    s = (t-start)/travel
    top = a*np.exp(-0.5*(s/top_width)**2)
    bottom = b*np.exp(-0.5*((s-1)/bottom_width)**2)
    return np.column_stack((top + spill_top*bottom, bottom + spill_bottom*top))


def indirect_profile(t, motion, response):
    """Predict four measured color excursions for the same passage."""
    start, travel, a, b = motion
    s = (t-start)/travel
    w1, w2, exp1, exp2 = response[:4]
    top = (a/0.6)**exp1 * np.exp(-0.5*(s/w1)**2)
    bottom = (b/0.6)**exp2 * np.exp(-0.5*((s-1)/w2)**2)
    return np.column_stack((top, bottom)) @ response[4:].reshape(2, 4)


def estimate(sensor, direct_loss, train):
    peak, lag = phase(sensor)
    direction = np.where(lag > 0, 1, -1)
    # Orient all sweeps top first. Estimate the local color baseline on both flanks.
    time = direction[:, None]*(np.arange(24)-peak[:, None])
    signal = sensor[:, :, :4].copy()
    for i, t in enumerate(time):
        flanks = (abs(t) >= 4) & (abs(t) <= 6)
        signal[i] -= np.median(signal[i, flanks], axis=0)

    # Scale guesses are in exposure intervals, fractions of travel and color levels.
    # Only direct calibration blocks contribute to the two shared profiles.
    motion0 = [-1, 2, .6, .55]
    shape0 = [.35, .4, .15, .2]
    response0 = np.array([.27, .32, 1.5, 1.2, 6, 5, 4, 3, 2, 2, 3, 2])

    def fit_direct(z):
        tracks = z[4:].reshape(-1, 4)
        residuals = [(direct_profile(time[k], p, z[:4])-direct_loss[k])/.04
                     for k, p in zip(train, tracks)]
        return np.r_[np.ravel(residuals), (z[:4]-shape0)/.12]

    initial = np.r_[shape0, np.tile(motion0, len(train))]
    fit = least_squares(fit_direct, initial, loss="soft_l1", max_nfev=100).x
    shape = fit[:4]
    tracks = fit[4:].reshape(-1, 4)

    def fit_indirect(response):
        residuals = []
        for k, p in zip(train, tracks):
            residual = indirect_profile(time[k], p, response)-signal[k]
            residuals.extend((residual[abs(time[k]) <= 4]/.5).ravel())
        scale = [.1, .1, .5, .5] + [2]*8
        return np.r_[residuals, (response-response0)/scale]

    response = least_squares(fit_indirect, response0, loss="soft_l1", max_nfev=100).x

    def invert(t, observed):
        use = abs(t) <= 4

        def residual(p):
            mismatch = indirect_profile(t[use], p, response)-observed[use]
            # Both losses come from a single sweep across a fixed-width visor.
            return np.r_[(mismatch/.5).ravel(), (p-motion0)/[1.3, .55, .26, .26], (p[2]-p[3])/.12]

        bounds = ([-3, 1.1, .02, .02], [.5, 3.6, 1, 1])
        fits = [least_squares(residual, [c, 2, .6, .55], bounds=bounds, loss="soft_l1")
                for c in (-2, -1, 0)]
        return direct_profile(t, min(fits, key=lambda r: r.cost).x, shape).clip(0, 1)

    loss = np.stack([invert(t, obs) for t, obs in zip(time, signal)])
    return loss, peak+direction, lag


def solve(work):
    signal, reference = read(work)
    loss, frame, lag = estimate(signal, reference, np.arange(4))
    rows = {}
    for i in range(4, len(signal)):
        top, bottom = np.rint(loss[i].T*1000).astype(int).tolist()
        rows[f"{i-3:02}"] = {"direction": "down" if lag[i] > 0 else "up",
                            "frame": int(frame[i]), "upper": top, "lower": bottom}
    return {"passes": rows}


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    (workspace/"answer.json").write_text(json.dumps(solve(workspace))+"\n")
