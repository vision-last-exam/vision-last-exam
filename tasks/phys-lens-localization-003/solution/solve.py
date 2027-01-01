"""Scene-specific search on the PNGs alone. No astrometry or external map."""

import json
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import cKDTree
from field import A, norm, unit, patches, read
from halos import centers, profile


def compact(cube, scale=1.0):
    return gaussian_filter(cube, (0, scale, scale)) - gaussian_filter(
        cube, (0, 3 * scale, 3 * scale)
    )


def peaks(h):
    white = h.mean(0)
    y, x = np.where((white == maximum_filter(white, 7)) & (white > 0.15))
    return np.column_stack([x, y])


def measure(cuts):
    # Contrast in the immediate surround and normalized radial shape.
    y, x = np.mgrid[-10:11, -10:11]
    r = np.hypot(x, y)
    flux = cuts[:, :, 10, 10].T
    stack = cuts.mean(0)
    z = stack[:, (r >= 5) & (r <= 10)]
    noise = 1.4826 * np.median(abs(z - np.median(z, 1)[:, None]), 1)
    signal = flux.mean(1)
    shape = (
        np.stack([stack[:, (r > lo) & (r <= lo + 1)].mean(1) for lo in range(4)], 1)
        / signal[:, None]
    )
    return unit(flux), signal, shape, signal / np.maximum(noise, 1.0e-6)


def inner(cube, galaxies, origin, transverse, length):
    # Each patch is filtered separately, with a margin outside the search.
    tree = cKDTree(galaxies)
    points, stamps = [], []
    for i, center in enumerate(galaxies):
        if (
            abs((center - origin) @ transverse) > 0.2 * length + 40
            or norm(center - A) > 0.6 * length + 40
        ):
            continue
        cut = patches(cube, center[None], 60)[:, 0]
        model, _ = profile(cut)
        h = compact(cut - model)
        q = peaks(h)
        p = q + center - 60
        d, index = tree.query(p)
        keep = (
            (d > 13)
            & (d < 35)
            & (index == i)
            & (norm(p - A) > 0.08 * length)
            & (norm(p - A) < 0.6 * length)
            & (abs((p - origin) @ transverse) < 0.2 * length)
            & (p >= 10).all(1)
            & (p < 2038).all(1)
        )
        if keep.any():
            points.append(p[keep])
            stamps.append(patches(h, q[keep], 10))
    return np.vstack(points), np.concatenate(stamps, axis=1)


def terms(cube):
    galaxies, major = centers(cube)
    origin = major[0]
    length = norm(major[0] - major[1])
    along = unit(major[0] - major[1])
    across = along[::-1] * [-1, 1]
    if (A - origin) @ across < 0:
        across *= -1
    frame = np.stack([along, across]).T / length
    a = (A - origin) @ frame
    h = compact(cube)
    f0, l0, s0, _ = measure(patches(h, A[None], 10))
    # The diffuse-light maxima set the scale and orientation of the lens.
    # Test a saddle in a member halo and a less magnified opposite image.
    q = peaks(h)
    uv = (q - origin) @ frame
    q = q[(uv[:, 1] < -0.4) & (abs(uv[:, 0]) < 0.65) & (norm(q - A) < 1.75 * length)]

    def describe(p, cut):
        color, flux, shape, sn = measure(cut)
        ok = (sn > 6) & (color.min(1) > 0)
        p, color, flux, shape = p[ok], color[ok], flux[ok], shape[ok]
        cost = (
            (norm(color - f0) / 0.12) ** 2
            + (norm(shape - s0) / 0.25) ** 2
            + (np.log(flux / l0) / 0.8) ** 2
        )
        return p, color, flux, shape, cost, (p - origin) @ frame

    n, fn, ln, hn, cn, rn = describe(*inner(cube, galaxies, origin, across, length))
    m, fm, lm, hm, cm, rm = describe(q, patches(h, q, 10))
    # Rough effective Einstein radius of two thirds of the clump separation.
    # Treat near-axis alignment and opposite-side distances as soft priors.
    far = -unit(a) * (4 / 3 - norm(a))
    parts = [
        cn[:, None] + cm,
        (norm(fn[:, None] - fm) / 0.11) ** 2,
        (norm(hn[:, None] - hm) / 0.12) ** 2,
        (np.log(ln[:, None] / (2 * lm)) / 0.55) ** 2,
        norm((rn - [a[0], 0]) / [0.18, 0.1])[:, None] ** 2 + norm((rm - far) / 0.20) ** 2,
    ]
    return n, m, np.stack(parts)


def solve(cube):
    n, m, parts = terms(cube)
    cost = parts.sum(0)
    i, j = np.unravel_index(cost.argmin(), cost.shape)
    return sorted([n[i].tolist(), m[j].tolist()])


if __name__ == "__main__":
    answer = {"counter_image_coords_xy": solve(read(Path(sys.argv[1])))}
    Path(sys.argv[2]).write_text(json.dumps(answer) + "\n", encoding="ascii")
