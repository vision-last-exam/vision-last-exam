"""Compare true neighboring speckles to spatially permuted temporal traces."""

import json
from pathlib import Path
import av
import numpy as np


def measure():
    path = Path(__file__).resolve().parents[1] / "environment/assets/decay.avi"
    with av.open(str(path)) as stream:
        imgs = np.stack([f.to_ndarray(format="gray") for f in stream.decode(video=0)])
    rows = []
    rng = np.random.default_rng(800007)
    for sequence in imgs.reshape(12, 48, 192, 192):
        t = sequence[-20:].astype(float)
        t -= t.mean(0)
        t /= np.maximum(np.linalg.norm(t, axis=0), 1.0e-8)
        first = t[:, :, :-1].reshape(20, -1)
        second = t[:, :, 1:].reshape(20, -1)
        local = np.abs((first * second).sum(0))
        shuffled = np.abs((first * second[:, rng.permutation(second.shape[1])]).sum(0))
        rows.append(
            dict(neighbors=float(local.mean()), permuted=float(shuffled.mean()))
        )
    return rows


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
