"""Recover synchronized wrist paths from one calibrated overhead view."""

import json
from pathlib import Path

import cv2 as cv
import numpy as np
from geometry import pointmap, refine

HERE = Path(__file__).resolve().parent


def crops(frame):
    small = cv.resize(frame, (170, 96), interpolation=cv.INTER_AREA)
    return np.stack([small[:, :96], small[:, ::-1][:, :96]])


def detect(path, start, end):
    """Ensemble two independently fitted priors and two detectors before peak extraction."""
    cv.setNumThreads(3)

    def pair(prefix):
        return [
            cv.dnn.readNetFromONNX(str(HERE / f"{prefix}-{i}.onnx")) for i in (1, 2)
        ]

    priors = pair("prior")
    detectors = pair("landmarks")

    def combine(models, blob):
        result = []
        for net in models:
            net.setInput(blob)
            result.append(net.forward())
        return (result[0] + result[1]) * 0.5

    camera = np.asarray(json.loads((HERE / "camera.json").read_text()))
    cap = cv.VideoCapture(str(path))

    for _ in range(start):
        if not cap.grab():
            raise ValueError("missing calibration frames")
    guesses = []
    keypoints = []
    for i in range(start, end, 48):
        batch = []
        for j in range(i, min(end, i + 48)):
            ok, frame = cap.read()
            if not ok:
                raise ValueError(f"missing frame {j}")
            batch.extend(crops(frame))
        blob = cv.dnn.blobFromImages(
            batch, scalefactor=1.0 / 127.5, mean=(127.5, 127.5, 127.5)
        )
        guesses.append(combine(priors, blob).reshape(-1, 2, 3))
        keypoints.append(pointmap(combine(detectors, blob)).reshape(-1, 2, 12, 3))
    assert not cap.grab()
    cap.release()
    q = np.concatenate(guesses) / 3.0 + np.array([0.1, 1.4, 1.5])
    q[:, 0, 0] *= -1
    k = np.concatenate(keypoints)
    angles = np.stack([refine(q[:, s], k[:, s], s, camera) for s in (0, 1)], 1)
    return angles


def wrist(q):
    a, b, c = np.moveaxis(q, 2, 0)
    d = b - c
    horizontal = 20 - 264 * np.cos(b) + 245 * np.cos(d) + 60 * np.sin(d)
    height = 113.5 + 264 * np.sin(b) + 60 * np.cos(d) - 245 * np.sin(d)
    return np.stack([horizontal * np.cos(a), horizontal * np.sin(a), height], -1)


def summarize(poses, starts):
    arms = wrist(poses)
    rows = []
    for lo, hi in zip(starts, starts[1:]):
        blocks = (hi - lo) // 10
        part = arms[lo : lo + blocks * 10].reshape(blocks, 10, 6)
        rows.append(part.mean(axis=1))
    return np.vstack(rows)


def solve(video, record):
    starts = np.asarray(record["starts"][10:], dtype=int)
    q = detect(video, int(starts[0]), int(starts[-1]))
    means = summarize(q, starts - starts[0])
    return {"path": np.rint(means).astype(int).tolist()}


if __name__ == "__main__":
    data = json.loads(Path("recorder.json").read_text())
    answer = solve("input.mp4", data)
    Path("answer.json").write_text(json.dumps(answer, separators=(",", ":")) + "\n")
