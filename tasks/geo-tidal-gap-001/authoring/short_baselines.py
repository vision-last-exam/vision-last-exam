"""Run from the task root with the path to the uncut source videos.
Measure pairwise lags at several baselines using pixels withheld from the task.
"""

from pathlib import Path
import numpy as np
import cv2 as cv
import sys, json
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.fft import rfft2, irfft2, fftshift


def capture(p):
    m = json.loads(Path("authoring/draw.json").read_text())
    mid = np.array([m["left"], m["right"]]) + m["side"] // 2
    offsets = [13, 21, 29, 45, 77, 141]
    v = cv.VideoCapture(str(Path(p) / "B2.mp4"))
    z = np.zeros((len(offsets), 2, 960, 352), np.float32)
    for k in range(960):
        ok, b = v.read()
        assert ok
        for j, (x, y) in enumerate(mid):
            for i, g in enumerate(offsets):
                w = (mid[1, 0] - mid[0, 0] - g) // 2
                left = x + w - 5 if j == 0 else x - w
                z[i, j, k] = b[y - 176 : y + 176, left : left + 5, 1].mean(axis=1)
    return offsets, z


def pairs(v):
    def fft(x):
        return rfft2(x - x.mean(0), s=(2 * len(x), 2 * x.shape[1]))

    a, b = map(fft, v)
    h = abs(a) * abs(b)
    q = fftshift(
        irfft2(a.conj() * b / (gaussian_filter(h, (4, 1)) + 0.02 * h.mean()) ** 0.5)
    )
    picks = []
    for _ in range(2):
        t, y = np.unravel_index(q.argmax(), q.shape)
        picks.append((int(t - 960), int(y - 352), round(float(q[t, y] / q.std()), 2)))
        q[max(t - 30, 0) : t + 31, max(y - 15, 0) : y + 16] = 0
    return picks


if __name__ == "__main__":
    gaps, z = capture(sys.argv[1])
    m = []
    for g, v in zip(gaps, z):
        p = pairs(v)
        print(
            "unseen columns",
            g,
            "strip distance",
            g + 5,
            "peaks (delay, row, standardized score)",
            p,
        )
        m.append(p[0][0])
    t = np.array(m[:-1]) / 30
    r = np.array(gaps[:-1]) + 5
    slope = t @ r / (t @ t)
    print("through-origin apparent speed on five shorter distances (px/s)", slope)
    print("predicted long delay, frames", 30 * (gaps[-1] + 5) / slope)
