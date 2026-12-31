"""Post-hoc two-candidate check on B21. Uses only decoded pixels and hypotheses."""

import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from recover import media


def displacement(frames, i, j, kind):
    # Register grayscale images directly. No corner detections or flow estimates.
    _, matrix = cv2.findTransformECC(
        frames[i],
        frames[j],
        np.eye(2, 3, dtype=np.float32),
        kind,
        (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 50, 1e-6),
    )
    center = np.array([frames.shape[2] / 2, frames.shape[1] / 2, 1])
    return (matrix - np.eye(2, 3)) @ center


def compare(a, b, kind):
    # The two reconstructions agree on the other six starts in A10.
    parallels = [(7, 0), (5, 2), (9, 4), (0, 6), (12, 8), (2, 12)]
    y = displacement(b, 10, 11, kind)
    x = np.array([displacement(a, t, t + 1, kind) for t in (17, 18)])
    local = np.linalg.norm(x - y, axis=1)
    dist = []
    for i, j in parallels:
        z = displacement(b, j, 10, kind)
        dist.append([np.linalg.norm(displacement(a, i, k, kind) - z) for k in (17, 18)])
    d = np.array(dist)
    print("local", local, "paired medians", np.median(d, axis=0),
          "votes for 17", (d[:, 0] < d[:, 1]).sum(), "of 6")


if __name__ == "__main__":
    assets = ROOT / "environment/assets"
    top = media(assets, "A", "video")[9]
    bottom = media(assets, "B", "video")[20]
    np.set_printoptions(precision=4)
    for h in (80, 112, 144, 176, 208, 256):
        for k in (cv2.MOTION_TRANSLATION, cv2.MOTION_EUCLIDEAN):
            print(h, "translation" if k == 0 else "rigid", end=" ")
            compare(top[:, -h:], bottom[:, :h], k)
