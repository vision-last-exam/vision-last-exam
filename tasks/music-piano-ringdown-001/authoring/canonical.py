"""Check the exponential sum in acquisition coordinates using only decoded parameters."""

import numpy as np
from scipy.linalg import eigh


def image(run, calibration, bank, switches, apertures):
    speed, mass, spring = calibration
    orders = np.indices((12, 12)).reshape(2, -1) + 1
    freqs = np.pi * speed * np.hypot(orders[0] / 0.5, orders[1] / 0.37)

    def basis(x, y):
        return np.sin(np.pi * np.outer(x, orders[0])) * np.sin(
            np.pi * np.outer(y, orders[1])
        )

    bins = (np.arange(12) + 1) / 13
    load = basis(*np.meshgrid(bins, bins))
    M = np.eye(144) + load.T @ (load * (np.asarray(mass) * 0.012 / 42.25)[:, None])
    K = np.diag(freqs**2) + load.T @ (
        load * (np.asarray(spring) * (2 * np.pi * 60) ** 2 / 42.25)[:, None]
    )
    w2, rotation = eigh(K, M)
    wd = np.sqrt(w2 - 144)
    coords = basis(*np.meshgrid([0.17, 0.38, 0.59, 0.8], [0.19, 0.48, 0.77])) @ rotation
    instants = (1664 - np.arange(1601)) / 8000
    derivative = np.diff(bank, axis=1, prepend=0.0, append=0.0)
    omega = -12 + 1j * wd
    moments = derivative @ np.exp(np.outer(instants, omega))
    waves = np.array(
        [
            sum(moments[r - 1] * np.exp(-0.0005 * t * omega) for r, t in pair)
            for pair in run
        ]
    )
    envelope = abs((switches @ (coords * waves)) * (770 / wd)) ** 2 * w2
    p = (np.arange(83) + 0.5) / 83
    response = basis(*np.meshgrid(p, p)) @ rotation
    return (envelope @ ((response**2).T) * apertures.reshape(16, -1)).sum(0) * (
        2**24 / 1.0e8
    )
