"""Image operations shared by independent searches. Positions are always (x,y)."""

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter

A = np.array([1092, 1711])


def read(folder):
    cube = np.empty((3, 2048, 2048), dtype="f")
    for i in range(3):
        with Image.open(folder / f"{i+1:02}.png") as im:
            cube[i] = 0.08 * np.sinh((np.asarray(im, dtype="f") - 32768) / 2500)
    return cube


def norm(a):
    return np.linalg.norm(a, axis=-1)


def unit(a):
    return a / np.maximum(norm(a)[..., None], 1e-10)


def detect(cube):
    stack = cube.mean(axis=0)
    # Suppress diffuse light, detect PSF-sized and broader peaks.
    bg = gaussian_filter(stack, 9)
    images = [gaussian_filter(stack, s) - bg for s in (1.25, 2.5)]
    sn = [a / (1.4826 * np.median(abs(a - np.median(a)))) for a in images]
    strength = np.maximum(*sn)
    y, x = np.where((strength == maximum_filter(strength, 9)) & (strength > 4.5))
    p = np.column_stack((x, y))
    return np.vstack([A, p[(norm(p - A) > 40) & (p >= 3).all(1) & (p < 2045).all(1)]])


def patches(image, p, r):
    y, x = np.mgrid[-r : r + 1, -r : r + 1]
    return image[
        ..., (p[:, 1, None, None] + y).clip(0, 2047), (p[:, 0, None, None] + x).clip(0, 2047)
    ]


def aperture(cube, p, r=3):
    h = int(2.5 * r)
    y, x = np.mgrid[-h : h + 1, -h : h + 1]
    d = np.hypot(x, y)
    raw, bg = [], []
    for band in cube:
        t = patches(band, p, h)
        raw.append(t[:, d <= r].mean(1))
        bg.append(np.median(t[:, (d >= 1.6 * r) & (d <= h)], axis=1))
    return np.array(raw).T, np.array(bg).T
