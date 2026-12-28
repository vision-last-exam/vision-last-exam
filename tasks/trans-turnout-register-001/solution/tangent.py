"""Second reading of the crossing using a local straight-line transform."""

import numpy as np
from scipy.ndimage import map_coordinates


def trace(img, yc, xtop, xbottom, polarity):
    # Search along the predicted axis and the normal to it. Both sides
    # of the X must support the same tangent. The two rail flanks have
    # unequal brightness, so compare with the average of both flanks.
    xmid = (xtop + xbottom) / 2
    center_angle = np.arctan2(xbottom - xtop, 20)
    angles = center_angle + np.linspace(-0.28, 0.28, 29)[:, None, None]
    dr = np.linspace(-5, 5, 41)[None, :, None]
    along = np.r_[-20:-5, 6:21][None, None, :]
    c, s = np.cos(angles), np.sin(angles)

    def sample(offset):
        x = xmid + along * s + (dr + offset) * c
        y = yc + along * c - (dr + offset) * s
        return map_coordinates(img, [y, x], order=1, mode="nearest")

    middle = (sample(0) + 0.5 * (sample(1) + sample(-1))) / 2
    side = (sample(-3) + sample(3) + sample(-5) + sample(5)) / 4
    ridge = (middle - side) * polarity
    before, after = np.split(ridge, 2, axis=2)

    def evidence(arm):
        mass = np.mean(arm, axis=2, keepdims=True)
        return np.clip(mass / max(1.0, mass.max()), -0.3, 1.0)

    support = evidence(before) + evidence(after)
    support -= 0.18 * (dr / 3) ** 2 + 0.12 * ((angles - center_angle) / 0.18) ** 2
    posterior = np.exp(8 * (support - support.max()))
    posterior /= posterior.sum()
    return np.array([(posterior * (xmid + dr / c)).sum(), (posterior * (s / c)).sum()])


def tangent(img, mark):
    y, tl, tr, bl, br, sign = mark
    y += 10
    x1, s1 = trace(img, y, tl, br, sign)
    x2, s2 = trace(img, y, tr, bl, sign)
    dy = (x2 - x1) / (s1 - s2)
    return np.array([x1 + s1 * dy, y + dy])
