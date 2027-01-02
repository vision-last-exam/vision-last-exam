"""Randomized installation of calibrated lumped elements."""

import json
from pathlib import Path
import numpy as np
from streams import stream


def loads():
    rng = stream(2)
    return [
        dict(
            mass=rng.permutation(np.arange(144) % 8).tolist(),
            spring=rng.permutation(np.arange(144) % 8).tolist(),
        )
        for _ in range(12)
    ]


if __name__ == "__main__":
    Path(__file__).with_name("loads.json").write_text(
        json.dumps(loads(), indent=1) + "\n"
    )
