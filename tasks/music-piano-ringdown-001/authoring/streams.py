"""Independent streams indexed by purpose, fixed by the upstream revision."""

import numpy as np

REVISION = "f562e0b00e572a00b4fc67d43f6fb105f665f6bc"


def stream(index):
    return np.random.default_rng([index, int(REVISION, 16)])
