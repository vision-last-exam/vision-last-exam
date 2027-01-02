"""Measure the withheld AN03 frames directly, without any camera transfer.
Run python authoring/rebuild.py /path/to/volliq/M1/AN03/frames
"""

import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np


def measure(frame, cut=48):
    b, g, r = cv.split(frame[:580].astype(np.int16))
    mask = (r - b > cut) & (g - b > 26) & (r > 116) & (g > 93) & (r - g < 79)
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
        & (w > 0.4 * h)
        & (w < 2.5 * h)
    )
    return centres[keep], stats[keep, :4]


def derive(source):
    result = []
    for n in range(386, 491, 8):
        frame = cv.imread(str(source / f"frame_{n:04}.jpg"))
        centres, boxes = measure(frame)
        i = centres[:, 1].argmin()
        p = centres[i]
        x, y, w, h = boxes[i]
        bbox = np.array([x + (w - 1) / 2, y + (h - 1) / 2])
        delta = np.linalg.norm(p - bbox)
        print(n, p.round(2), "support", w, h, "box centre difference", round(delta, 2))
        result.append(p.round(2).tolist())
    return result


if __name__ == "__main__":
    trail = derive(Path(sys.argv[1]))
    path = Path(__file__).resolve().parents[1] / "tests/gt.json"
    assert trail == json.loads(path.read_text())["trail"]
    print("All centres reproduced.")

    # Optional independent check on the actual missing A frames.
    if len(sys.argv) > 2:
        import runpy

        root = path.parents[1]
        solver = runpy.run_path(str(root / "solution/solve.py"))
        a, b, c = solver["read_tracks"](root / "environment/assets")
        predicted = solver["fill_gap"](a, b)
        detections = []
        for n in range(404, 464):
            frame = cv.imread(str(Path(sys.argv[2]) / f"frame_{n:04}.jpg"))
            centres, _ = measure(frame)
            detections.append(centres)
        # Suppress stationary signage in A by repeat position across the gap.
        observed = []
        for centres in detections:
            moving = [
                q
                for q in centres
                if sum(np.any(abs(a0 - q).sum(axis=1) < 5) for a0 in detections) < 8
            ]
            observed.append(min(moving, key=lambda q: q[1]))
        t = np.arange(120, 180)
        for key, values in [
            ("Piecewise", predicted[t]),
            ("Straight", solver["sample"](a, t)),
        ]:
            errors = np.linalg.norm(values - observed, axis=1)
            print(
                key,
                "A outage RMS",
                float(np.sqrt(np.mean(errors**2))),
                "max",
                max(errors),
            )
