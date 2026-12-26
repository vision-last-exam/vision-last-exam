"""Estimate synchronization from the distribution of motion over epipolar planes."""

import json
from pathlib import Path
import sys

import cv2
import numpy as np


def unit(v):
    return v / np.linalg.norm(v)


def plane_bins(cameras):
    """Use a common angular coordinate about the line between camera centres."""
    matrices = [np.array(cameras[name], dtype=float) for name in "AB"]
    inverses = [np.linalg.inv(p[:, :3]) for p in matrices]
    a, b = [-m @ p[:, 3] for m, p in zip(inverses, matrices)]
    axis = unit(b - a)
    middle = sum(unit(m @ [223.5, 179.5, 1]) for m in inverses)
    up = unit(np.cross(axis, middle))
    forward = unit(np.cross(up, axis))
    # Pixel centres after a factor-of-two area downsample.
    y, x = np.indices((180, 224))
    pixels = np.stack([2 * x + 0.5, 2 * y + 0.5, np.ones_like(x)], axis=-1)
    for m in inverses:
        angle = np.arctan2(pixels @ (m.T @ up), pixels @ (m.T @ forward))
        yield np.clip(np.rint(angle * 160 + 250), 0, 500).astype(int).ravel()


def motion_profile(path, bins):
    video = cv2.VideoCapture(str(path))
    frames = []
    try:
        while True:
            ok, frame = video.read()
            if not ok:
                break
            small = cv2.resize(frame, (224, 180), interpolation=cv2.INTER_AREA)
            frames.append(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
    finally:
        video.release()
    if len(frames) != 10:
        raise ValueError(f"Expected ten frames in {path}")

    profiles = []
    for first, second in zip(frames, frames[1:]):
        flow = cv2.calcOpticalFlowFarneback(first, second, None, 0.5, 3, 19, 3, 5, 1.2, 0)
        weights = np.maximum(np.linalg.norm(flow, axis=2) - 0.5, 0)
        hist = np.bincount(bins, weights=weights.ravel(), minlength=501)
        profiles.append(np.cumsum(hist / (hist.sum() + 1e-6)))
    return np.stack(profiles)


def solve(root):
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    cameras = json.loads((root / "cameras.json").read_text())
    groups = []
    for side, bins in zip("AB", plane_bins(cameras)):
        groups.append([motion_profile(root / f"{side}{i}.mp4", bins) for i in range(1, 4)])
    # A mean 1-D transport cost, averaged across the nine aligned transitions.
    costs = np.array([[np.abs(a - b).mean() for b in groups[1]] for a in groups[0]])
    i, j = np.unravel_index(costs.argmin(), costs.shape)
    return {"match": f"A{i + 1}+B{j + 1}"}


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    (workspace / "answer.json").write_text(json.dumps(solve(workspace)) + "\n")
