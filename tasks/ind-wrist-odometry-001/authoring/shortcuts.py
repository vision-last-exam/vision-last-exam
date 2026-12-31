"""Stress-test image-patch, motion and no-image shortcuts. No access to raw logs."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.linalg import solve
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from evaluate import metrics  # noqa: E402
from reconstruct import summarize  # noqa: E402
from text_only import guesses  # noqa: E402


def prepare(n):
    c = cv.VideoCapture("environment/assets/input.mp4")
    v = np.empty((n, 45, 80, 3), np.uint8)
    for i in range(len(v)):
        ok, im = c.read()
        assert ok
        v[i] = cv.resize(im, (80, 45), interpolation=cv.INTER_AREA)
    assert not c.read()[0]
    c.release()
    return v


def patch(x, s, mode):
    result = []
    for tile in x[:, :, :: 1 if s == 0 else -1, :][:, :, :44, :]:
        u = tile.astype("float32") / 255
        y = u.mean(-1)
        c = u[:, :, 0] - u[:, :, 2]
        mask = ((y - 0.56) * 4 + c * 2).clip(0, 1)
        dark = ((0.33 - y) * 5).clip(0, 1)
        choices = [
            y,
            c,
            mask,
            dark,
            np.stack([y, mask], -1),
            np.stack([y, c, dark], -1),
        ]
        result.append(
            cv.resize(choices[mode], (20, 20), interpolation=cv.INTER_AREA).ravel()
        )
    return np.asarray(result)


def models(x, y, step):
    train = x[step]
    norm = np.square(train).sum(1)

    def dist(p):
        return np.maximum(
            np.square(p).sum(1)[:, None] + norm[None, :] - 2 * p @ train.T, 0
        )

    scale = np.float32(-1.0 / (0.6 * np.median(dist(train))))
    a = np.exp(dist(train) * scale)
    a.flat[:: len(a) + 1] += 0.003
    m = y.mean(0)
    coef = solve(a.astype(float), y - m, assume_a="pos")
    v = train - train.mean(0)
    ridge = solve(v.T @ v + 0.05 * np.eye(v.shape[1]), v.T @ (y - m), assume_a="pos")
    approx = []
    for j in range(0, len(x), 512):
        f = x[j : j + 512]
        d = dist(f)
        ix = np.argpartition(d, 4, axis=1)[:, :5]
        approx.append(
            [
                np.exp(d * scale) @ coef + m,
                y[d.argmin(1)],
                y[ix].mean(1),
                (f - train.mean(0)) @ ridge + m,
            ]
        )
    return np.concatenate(approx, axis=1)


def baseline_rows(q, starts):
    result = summarize(q.reshape(-1, 2, 3), starts)
    return np.rint(result).astype(int).tolist()


def main():
    cv.setNumThreads(1)
    r = json.loads(Path("environment/assets/recorder.json").read_text())
    truth = json.loads(Path("tests/gt.json").read_text())
    rows = np.array(r["calibration"])
    starts = np.asarray(r["starts"])
    frames = rows[:, 0]
    pose = rows[:, 1:] * 1e-6

    def report(label, answer):
        m = metrics(answer, truth)
        print(
            label,
            "paired",
            m["paired"],
            "valid takes",
            sum(t["local_ok"] for t in m["takes"]),
            "valid counters",
            sum(u["drift_ok"] for t in m["takes"] for u in t["arms"]),
            "reward",
            m["reward"],
            flush=True,
        )

    for label, pred in guesses(r):
        report(label, pred["path"])
    v = prepare(starts[-1])
    estimates = []
    for idx in (0, 1, 2, 3, 4, 5):
        out = np.concatenate(
            [
                models(patch(v, s, idx), pose[:, 3 * s : 3 * s + 3], frames)
                for s in (0, 1)
            ],
            axis=2,
        )
        estimates.append(out)
        for name, arr in zip(("rbf", "1nn", "5nn", "ridge"), out):
            for sigma in (0, 1.5, 2.5):
                pred = arr if sigma == 0 else gaussian_filter1d(arr, sigma, axis=0)
                report((idx, name, sigma), baseline_rows(pred, starts[10:]))
    for name, arr in zip(("rbf", "1nn", "5nn", "ridge"), np.mean(estimates, axis=0)):
        report(("mean", name), baseline_rows(arr, starts[10:]))


if __name__ == "__main__":
    main()
