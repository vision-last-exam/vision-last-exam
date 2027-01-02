"""Repeat the motion estimate after dropping the site with a missing trigger."""
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from compute import identify
from rebuild import laser


def sample(source, repetition):
    pair = []
    for n in "AB":
        x, y, encoded = laser(source, n, repetition)
        v = (encoded.astype(float) - 32768) * 1e-6
        keep = (np.arange(len(x)) != 70) if n == "B" else np.full(len(x), True)
        pair.append((x[keep], y[keep], v[:, keep]))
    return identify(pair)[0]


if __name__ == "__main__":
    for repeat in [None, 0, 1]:
        print(repeat, json.dumps(sample(Path(sys.argv[1]), repeat)))
