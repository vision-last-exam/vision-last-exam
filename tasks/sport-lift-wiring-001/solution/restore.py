"""Infer the attachment permutation from visible motion and anonymous accelerometry."""
import argparse
import json
from pathlib import Path
import warnings

import cv2 as cv
import numpy as np
from scipy.fft import irfft, next_fast_len, rfft
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.optimize import linear_sum_assignment
from scipy.stats import rankdata

cv.setNumThreads(2)
cv.ocl.setUseOpenCL(False)
HERE = Path(__file__).resolve().parent
LAGS = np.arange(-170, 481)  # video time minus local sample time, in 10 ms steps
ROWS = np.arange(12)


def frames(path):
    stream = cv.VideoCapture(str(path))
    assert stream.isOpened()
    while True:
        ok, im = stream.read()
        if not ok:
            break
        yield cv.cvtColor(im, cv.COLOR_BGR2GRAY)
    stream.release()


def locate(video, atlas):
    # The text files transcribe visible anatomy in representative first-lift poses.
    # Generate their appearance from the input every time. Reuse the poses even
    # across long holds and multiple occlusions, without chaining identity by flow.
    poses = np.loadtxt(atlas)
    ids = poses[:, 0].astype(int)
    centers = poses[:, 1:].reshape(len(ids), 12, 2) * (500 / 224) + [110, 100]
    small = np.array([cv.resize(x, (72, 128), interpolation=cv.INTER_AREA)
                      for x in frames(video)])
    library = [x[16:105, 19:53].copy() for x in small[ids]]
    costs = np.empty((len(small), len(ids), 3))
    for i, x in enumerate(small):
        for j, pose in enumerate(library):
            error = cv.matchTemplate(x[8:113, 9:63], pose, cv.TM_SQDIFF)
            value, _, (dx, dy), _ = cv.minMaxLoc(error)
            costs[i, j] = (value, 10 * (dx - 10), 10 * (dy - 8))
    best = np.argmin(gaussian_filter1d(costs[:, :, 0], .55, axis=0), axis=1)
    anchors = centers[best] + costs[np.arange(len(best)), best, None, 1:]
    return median_filter(anchors, size=(3, 1, 1)).astype(np.float32)


def step(image, neighbor, points):
    tracked, ok, residual = cv.calcOpticalFlowPyrLK(
        image, neighbor, points.reshape(-1, 1, 2), None, winSize=(19, 19),
        maxLevel=3, criteria=(cv.TERM_CRITERIA_COUNT | cv.TERM_CRITERIA_EPS, 15, .02),
        minEigThreshold=1e-5)
    delta = tracked.reshape(-1, 2) - points
    delta[(ok.ravel() == 0) | (residual.ravel() > 38) | (np.abs(delta).max(1) > 120)] = np.nan
    return delta


def measure(video, atlas):
    anchors = locate(video, atlas)
    grid = np.mgrid[-18:19:6, -18:19:6].reshape(2, -1).T.astype(np.float32)
    fixed = np.array([(x, y) for x in (54, 108, 612, 666)
                      for y in range(70, 1221, 65)], np.float32)
    stream = frames(video)
    before = mid = next(stream)
    tracks, room = [], []
    for i, after in enumerate(stream):
        points = np.vstack(((anchors[i, :, None, :] + grid).reshape(-1, 2), fixed))
        both = np.stack([step(mid, frame, points) for frame in (before, after)], axis=-1)
        tracks.append(both[:-len(fixed)].reshape(12, len(grid), 2, 2))
        room.append(both[-len(fixed):])
        before, mid = mid, after
    assert len(tracks) == len(anchors) - 1
    return np.asarray(tracks), np.asarray(room)


def acceleration(track, room):
    # The same material point is the origin of both displacements. Adding
    # backward and forward displacements gives its central second difference.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="All-NaN slice encountered")
        background = np.nanmedian(room, axis=1)
        planar = np.nanmedian((track - background[:, None, None]).sum(-1), axis=2)
        direct = np.nanmedian(track.sum(-1), axis=2) - np.nanmedian(room.sum(-1), axis=1)[:, None]
    return np.nan_to_num(planar), np.nan_to_num(direct)


def cues(vector, gravity):
    # The last coordinate points down. At rest, the measured norm is one g.
    g = np.zeros(vector.shape[-1])
    g[-1] = gravity
    return (-vector[..., -1], np.linalg.norm(vector - g, axis=2),
            np.linalg.norm(vector, axis=2))


def visual(front, side):
    fp, f = front
    sp, s = side
    # Approximately orthogonal views. From standing heights of about 480
    # and 580 pixels at 30 Hz, one g is roughly 3.1 and 3.7 px/frame^2.
    f, s = f / 3.1, s / 3.7
    both = np.stack([f[..., 0], s[..., 0], (f[..., 1] + s[..., 1]) / 2], axis=-1)
    # Also retain independent planar projections for asymmetric occlusions.
    return cues(fp, 3.1), cues(sp, 3.7), cues(both, 1.)


def standard(x):
    return (x - x.mean(0)) / np.maximum(x.std(0), 1e-6)


def lag_scores(x, y):
    # Convert the visual time axis to 100 Hz, with no wrap at the ends.
    t = np.arange((len(x) - 1) * 10 // 3) * .3
    i = t.astype(int)
    u = x[i] + (x[i + 1] - x[i]) * (t - i)[:, None]
    n = next_fast_len(2 * max(len(u), len(y)))
    a = rfft(standard(u), n, axis=0)
    b = rfft(standard(y), n, axis=0)
    product = a[:, :, None] * b[:, None, :].conj()
    return (irfft(product, n, axis=0)[LAGS] / len(y)).astype(np.float32)


def smooth(x, sigma):
    return gaussian_filter1d(x, sigma, axis=0)


def score_view(view, sensors):
    # Rank the visual cues like the sensors. The first two describe signed
    # excursions of the force magnitude. The last represents impact strength.
    comparisons = []
    for values, target in zip(view, (sensors, sensors, np.abs(sensors - .5))):
        x = (rankdata(values, axis=0) - .5) / len(values)
        for fast, slow in ((.8, 0), (.7, 4), (2, 25)):
            a, b = smooth(x, fast), smooth(target, fast * 10 / 3)
            if slow:
                a -= smooth(a, slow)
                b -= smooth(b, slow * 10 / 3)
            comparisons.append(lag_scores(a, b))
    return np.mean(comparisons, axis=0)


def assignment(score, roughness):
    # Row order of the visual measurements is right then left. The only
    # inequality is the supplied same-leg calibration. An infeasible optimum
    # must lose one of the two conflicting assignments. Branch on both.
    def visit(a):
        order = linear_sum_assignment(-a)[1]
        if a[ROWS, order].min() < -50:
            return -np.inf, None
        for thigh in (3, 9):
            if roughness[order[thigh]] >= roughness[order[thigh + 1]]:
                candidates = []
                for r in (thigh, thigh + 1):
                    sub = a.copy()
                    sub[r, order[r]] = -100
                    candidates.append(visit(sub))
                return max(candidates, key=lambda pair: pair[0])
        return float(a[ROWS, order].sum()), order
    return visit(score)


def solve(sensors, front, side):
    projections = visual(front, side)
    scores = np.mean([score_view(v, sensors) for v in projections], axis=0)
    joint = scores.max(0)
    roughness = np.sqrt(np.mean(np.diff(sensors, axis=0) ** 2, axis=0))
    value, mapping = assignment(joint, roughness)
    # Every different permutation omits at least one winning edge.
    others = []
    for r, c in enumerate(mapping):
        trial = joint.copy()
        trial[r, c] = -100
        others.append(assignment(trial, roughness))
    second, runner = max(others, key=lambda pair: pair[0])
    print("Best and runner-up scores", value, second, flush=True)
    print("Differing positions (answer order)", np.flatnonzero(np.roll(mapping != runner, 6)) + 1)
    print("Estimated offsets in 10 ms steps (answer order)",
          np.roll(LAGS[scores.argmax(0)[ROWS, mapping]], 6))
    return {"sensors": (np.roll(mapping, 6) + 1).tolist()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    ws = parser.parse_args().workspace
    readings = np.loadtxt(ws / "motion.csv", delimiter=",", skiprows=1) / 100
    evidence = []
    for name in ("front", "side"):
        tracks = measure(ws / (name + ".mp4"), HERE / (name + ".txt"))
        evidence.append(acceleration(*tracks))
        print(name, len(evidence[-1][0]), "motion estimates per segment", flush=True)
    result = solve(readings, *evidence)
    (ws / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf-8")
