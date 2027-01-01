"""Robust elliptical light profiles from the observed field, in PNG coordinates."""

import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.optimize import least_squares
from field import norm

Y, X = np.mgrid[-60:61, -60:61]
D = np.hypot(X, Y)


def centers(cube):
    white = cube.mean(0)
    smooth = gaussian_filter(white, 3)
    y, x = np.where((smooth == maximum_filter(smooth, 25)) & (smooth > 10))
    p = np.column_stack([x, y])
    diffuse = gaussian_filter(white, 25)[y, x]
    major = p[diffuse.argsort()[::-1]]
    return p, np.stack([major[0], major[norm(major - major[0]) > 200][0]])


def radius(par):
    x, y, angle, q = par[:4]
    s, c = np.sin(angle), np.cos(angle)
    return np.hypot((X - x) * c + (Y - y) * s, ((Y - y) * c - (X - x) * s) / q)


def profile(cut):
    # Estimate orientation and axis ratio from moments. Fit the wings robustly
    # with a softened power law and a sloping sky. Ignore the inner PSF.
    white = cut.mean(0)
    w = np.maximum(white - np.median(white[D < 25]), 0) * (D < 15)
    lam, vec = np.linalg.eigh(
        [[np.sum(w * X * X), np.sum(w * X * Y)], [np.sum(w * X * Y), np.sum(w * Y * Y)]]
    )
    pa = np.arctan2(*vec[::-1, 1])
    h = max(float(white[D < 4].mean()), 1.0)
    p0 = [0, 0, pa, np.sqrt(lam[0] / lam[1]).clip(0.35, 0.95), h, 6, 1.3, 0, 0, 0]
    select = (D > 6) & (D < 32)
    x, y, data = X[select], Y[select], white[select]

    def err(p):
        x0, y0, angle, q, amplitude, scale, slope, sky, gx, gy = p
        s, c = np.sin(angle), np.cos(angle)
        u, v = x - x0, y - y0
        r2 = (u * c + v * s) ** 2 + ((v * c - u * s) / q) ** 2
        return amplitude * (1 + r2 / scale**2) ** (-slope) + sky + gx * x + gy * y - data

    params = least_squares(
        err,
        p0,
        loss="soft_l1",
        f_scale=0.2,
        max_nfev=65,
        bounds=(
            [-4, -4, -8, 0.2, 0, 0.5, 0.35, -100, -3, -3],
            [4, 4, 8, 1.3, h * 30, 40, 6, 100, 3, 3],
        ),
    ).x
    rho = radius(params)
    # Per-band medians in thin isophotes, independently of the power law.
    bins = np.arange(1, 61)
    order = rho.ravel().argsort()
    r = rho.ravel()[order]
    values = cut.reshape(3, -1)[:, order]
    med = np.array(
        [
            np.median(values[:, lo:hi], axis=1)
            for lo, hi in zip(r.searchsorted(bins - 1.2), r.searchsorted(bins + 1.2))
        ]
    )
    model = np.stack([np.interp(rho, bins, b) for b in med.T])
    return model, params
