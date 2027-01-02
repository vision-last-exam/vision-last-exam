"""How often do a straight time fit and a single spectral peak suffice?"""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "solution"))
from compute import read


def estimate(x, velocity, mode, width, cut, floor):
    v = np.abs(velocity)
    if mode == "power":
        v = v ** 2
    v = gaussian_filter1d(v, width, axis=0)
    arrival = np.argmax(v >= cut * v.max(0), axis=0) / 5
    slope = np.polyfit(x, arrival, 1)[0]
    rate = 1 / slope
    trace = v.sum(1)
    spec = abs(np.fft.rfft(trace - trace.mean(), n=10000))
    spec[:int(2 * floor)] = 0
    return rate, spec


def check():
    scans = [read(TASK / "environment/assets", name) for name in "AB"]
    key = json.loads((TASK / "tests/gt.json").read_text())
    scores = []
    for quantity in ("amplitude", "power"):
        for width in (1, 5, 10):
            for ratio in (.25, .5, 1.0):
                for floor in (12, 40):
                    ra, rb = [estimate(x, v, quantity, width, ratio, floor)
                              for x, _, v in scans]
                    s = ra[1] * rb[1]
                    peak = float(np.argmax(s) / 2)
                    fit = abs(ra[0] - key["A"]) <= .5 and abs(rb[0] - key["B"]) <= .5
                    scores.append(dict(quantity=quantity, sigma=width, fraction=ratio,
                                       low_hz=floor, speeds=[round(float(v[0]), 4) for v in (ra, rb)],
                                       peak_hz=peak, speeds_correct=bool(fit),
                                       direct=int(fit and abs(peak - key["hz"]) <= 6.5),
                                       halved=int(fit and abs(peak / 2 - key["hz"]) <= 6.5)))
    return dict(settings=len(scores), both_speeds=sum(s["speeds_correct"] for s in scores),
                direct=sum(s["direct"] for s in scores), halved=sum(s["halved"] for s in scores),
                rows=scores)


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
