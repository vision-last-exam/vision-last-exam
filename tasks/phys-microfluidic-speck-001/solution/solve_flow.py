"""Find isolated dark spots close to the middle of the image."""

import sys, cv2, json
import numpy as np
from pathlib import Path


def solve(filename, size=0.25):
    v = cv2.VideoCapture(str(filename))
    frames = (158, 188, 208, 417, 447, 467)  # indices supplied by the question
    result = []
    for t in range(1, max(frames) + 1):
        ok, bgr = v.read()
        if t not in frames:
            continue
        h, w = bgr.shape[:2]
        x0, y0 = int(w * (1 - size) / 2), int(h * (1 - size) / 2)
        img = cv2.cvtColor(bgr[y0 : h - y0, x0 : w - x0], cv2.COLOR_BGR2GRAY).astype(
            "float32"
        )
        s = cv2.GaussianBlur(img, (0, 0), 0.9)
        # A dark speck is brighter in *all* outward directions. Reject edges.
        ring = np.minimum.reduce(
            [
                np.roll(s, (dy, dx), (0, 1))
                for dy, dx in [
                    (4, 0),
                    (0, 4),
                    (-4, 0),
                    (0, -4),
                    (3, 3),
                    (3, -3),
                    (-3, 3),
                    (-3, -3),
                ]
            ]
        )
        val = (ring - s) * np.exp(
            -0.5 * ((np.arange(x0, w - x0) - w / 2) / (w * 0.05)) ** 2
        )[None, :]
        val[:5] = val[-5:] = val[:, :5] = val[:, -5:] = 0
        y, x = np.unravel_index(val.argmax(), val.shape)
        result.extend([int(x + x0), int(y + y0)])
    v.release()
    return {"centers": result}


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(json.dumps(solve(sys.argv[1])) + "\n")
