"""Pixel descriptors for the original nine-setting matching experiment."""

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.optimize import linear_sum_assignment


def feature(a, s):
    sharp = a - gaussian_filter(a, (0, 1, 1.4))
    dx = np.diff(a, axis=2, prepend=a[:, :, :1])
    dy = np.diff(a, axis=1)
    f = [a.mean(1), np.abs(dx).mean(1), np.abs(sharp).mean(1), np.abs(dy).mean(1)]
    return [gaussian_filter1d(u, s, axis=1)[:, 1:430:3] for u in f]


def costs(a, b):
    width = 67
    n, count = a.shape
    center = (count - width) // 2
    shifts = range(-center, center + 1)
    x = np.stack([a[:, center + h // 2 : center + h // 2 + width] for h in shifts])
    y = np.stack(
        [b[:, center + h // 2 - h : center + h // 2 - h + width] for h in shifts]
    )
    d = (
        (x * x).sum(2)[:, :, None]
        + (y * y).sum(2)[:, None, :]
        - 2 * (x @ y.transpose(0, 2, 1))
    )
    return np.maximum(d / width, 1e-5) ** 0.5


def build(p):
    far, near = sorted(p.glob("F*.png")), sorted(p.glob("N*.png"))
    a = np.stack([np.asarray(Image.open(f), np.float32)[-8:] for f in far])
    b = np.stack([np.asarray(Image.open(f), np.float32)[:8] for f in near])
    stack = []
    for h, s in [(5, 6), (6, 8), (8, 9)]:
        x = feature(a[:, -h:], s)
        planes = []
        for lower in (b[:, :h], b[:, :h, ::-1]):
            planes.append(np.stack([costs(v, w) for v, w in zip(x, feature(lower, s))]))
        scores = np.stack(planes)
        for weights in ([1, 2, 4, 2], [1, 3, 1, 3], [1, 0, 2, 0]):
            stack.append(
                (scores * np.array(weights)[:, None, None, None]).sum(1).min(1)
            )
    return [f.name for f in far], [f.name for f in near], np.array(stack)


def solve(c):
    y, t = linear_sum_assignment(c.min(axis=0))
    return t, c.argmin(axis=0)[y, t]
