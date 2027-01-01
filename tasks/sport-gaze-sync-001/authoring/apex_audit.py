"""Measure the labeled toss on the released reference video, without gaze data."""

import json
from pathlib import Path

import cv2
import numpy as np

vid = cv2.VideoCapture(
    str(Path(__file__).resolve().parents[1] / "environment/assets/reference.mp4")
)
frames = np.arange(816, 834)
vid.set(cv2.CAP_PROP_POS_FRAMES, int(frames[0]))
patches = []
for i in frames:
    ok, image = vid.read()
    if not ok:
        raise RuntimeError(f"Could not decode frame {i}")
    patches.append(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)[105:192, 551:692])
vid.release()


def measure(threshold):
    # The ball is the topmost bright blob in this fixed, inspected window.
    ys = []
    for patch in patches:
        y, _ = np.where(patch > threshold)
        ys.append(float(105 + y[y < y.min() + 10].mean()))
    return ys


vertical = measure(155)
apex = int(frames[np.argmin(vertical)])
fit = np.polyfit(frames - apex, vertical, 2)
print(
    json.dumps(
        {
            "measured_frame": apex,
            "seconds": apex * 1001 / 30000,
            "quadratic_vertex": apex - float(fit[1] / (2 * fit[0])),
            "first_frame": int(frames[0]),
            "center_y": vertical,
            "threshold_sweep": {
                k: int(frames[np.argmin(measure(k))]) for k in range(120, 201, 5)
            },
        },
        indent=2,
    )
)
