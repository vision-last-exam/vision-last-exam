import numpy as np
from scipy import ndimage as nd


def direct(v):
    # center of the turbulent free surface in the central strip
    v = v.astype(float)
    z = np.abs(np.diff(v, axis=0))
    # integrate movement in spatial cells, suppress isolated specular events
    p = np.mean(np.sqrt(z + 0.3), axis=2)
    g = nd.gaussian_filter(p, (1.85, 1.35))
    # crossing / difference of column sums on each side, g rises at leading boundary
    h = np.log(0.25 + g)
    d = np.roll(nd.uniform_filter1d(h, 9, axis=1), -5, axis=1) - np.roll(
        nd.uniform_filter1d(h, 9, axis=1), 6, axis=1
    )
    # smooth path of edge using incidence time expected within this single sequence
    y = np.arange(28, 155)
    dx = y[None, :] - y[:, None]
    a = d[0, y] + 0.04 * y
    parent = []
    for row in d[1:, y]:
        m = a[None, :] - 0.24 * (dx - 120 / len(v)) ** 2
        a = m.max(axis=1) + row
        parent.append(m.argmax(axis=1))
    pp = [np.argmax(a - 0.04 * y)]
    for p in parent[::-1]:
        pp.append(p[pp[-1]])
    edge = y[np.array(pp[::-1])]
    # centroid over excess temporal activity just under the leading edge
    a = np.arange(-6, 18)
    spot = g[np.arange(len(g))[:, None], np.clip(edge[:, None] + a, 0, 159)]
    w = np.maximum(0, spot - spot[:, :2].mean(axis=1, keepdims=True))
    shift = (a * w).sum(axis=1) / np.maximum(0.001, w.sum(axis=1))
    return nd.gaussian_filter1d(edge + shift, 3)
