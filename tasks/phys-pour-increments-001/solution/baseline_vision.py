import numpy as np
from scipy.ndimage import gaussian_filter, uniform_filter1d


def estimate(v):
    z = v[:, :, 10:54].astype(float)
    s = np.abs(np.diff(z, axis=0))
    # Estimate local temporal variability and robust vertical change
    m = gaussian_filter(np.mean(s, axis=2), (1.45, 1.15))
    p = np.log(0.72 + m)
    h = uniform_filter1d(p, 9, axis=1)
    q = np.roll(h, -5, axis=1) - np.roll(h, 7, axis=1)
    # accumulate candidate moving edges through time
    y = np.arange(40, 137)
    rate = np.arange(0.08, 1.01, 0.04)
    t = np.arange(len(m)) - (len(m) - 1) / 2
    paths = np.rint(y[None, :, None] - rate[:, None, None] * t).astype(int)
    score = (q[np.arange(len(t)), paths] * np.exp(-0.5 * (t / 15) ** 2)).mean(axis=-1)
    return y[score.max(0).argmax()]
