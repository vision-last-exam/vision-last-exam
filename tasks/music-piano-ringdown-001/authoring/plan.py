"""Draw the drive log before computing any mechanical or optical response."""

import json
from pathlib import Path
import numpy as np
from streams import stream


def plan():
    gen = stream(1)
    runs = []
    for _ in range(12):
        keys = gen.permutation(32)[:24] + 1
        tick = gen.integers(0, 16, 24)
        events = np.stack((keys, tick), axis=1).reshape(12, 2, 2).tolist()
        runs.append(
            dict(speed=int(gen.integers(85, 126)), sites=[sorted(x) for x in events])
        )
    return runs


if __name__ == "__main__":
    Path(__file__).with_name("drives.json").write_text(
        json.dumps(plan(), indent=1) + "\n"
    )
