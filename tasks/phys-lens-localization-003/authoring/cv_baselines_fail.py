"""Full-field attacks. Ground truth is read only after all rankings are frozen."""

from pathlib import Path
import json
import sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
from itertools import product

TASK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TASK / d) for d in ("solution", "tests")]
from field import A, aperture, detect, norm, patches, read, unit
from evaluate import KEY, score, RADIUS


def color_cost(f):
    return norm(unit(f) - unit(f)[:1])


def sed(cube, p):
    raw, sky = aperture(cube, p, 3)
    return color_cost(raw), raw, color_cost(raw - sky)


def template(cube, peaks):
    # Permit pixel offsets at the supplied anchor as well as all detections.
    white = cube.mean(0)
    high = gaussian_filter(white, 1.5) - gaussian_filter(white, 5)
    cut = patches(high, peaks, 5)
    dy, dx = np.divmod(cut.reshape(len(peaks), -1).argmax(1), 11)
    p = (peaks + np.column_stack((dx, dy)) - 5).clip(0, 2047)
    # Multi-aperture local SED and scale/orientation/parity invariant NCC.
    distances = []
    for r in (3, 5, 8):
        raw, bg = aperture(cube, p, r)
        distances.append(color_cost(raw - bg))
    sed_distance = np.sqrt(np.mean(np.square(distances), axis=0))
    image = gaussian_filter(white, 0.9) - gaussian_filter(white, 7)
    y, x = np.mgrid[-9:10, -9:10]
    disk = np.hypot(x, y) <= 9
    y, x = y[disk], x[disk]
    anchor = image[p[0, 1] + y, p[0, 0] + x]
    target = unit(anchor - anchor.mean())
    ncc = np.full(len(p), -1.0)
    for scale in (0.6, 1.0, 1.5):
        for theta in np.arange(12) * np.pi / 6:
            a, b = scale * np.cos(theta), scale * np.sin(theta)
            for parity in (-1, 1):
                xx = p[:, 0, None] + a * x - parity * b * y
                yy = p[:, 1, None] + b * x + parity * a * y
                data = map_coordinates(image, (yy, xx), order=1, mode="nearest")
                corr = unit(data - data.mean(axis=1, keepdims=True)) @ target
                ncc = np.maximum(ncc, corr)
    return p, (sed_distance / 0.15) ** 2 + (1 - ncc) / 0.2


def ridges(cube):
    # Evaluate the Hessian at two PSF scales. Work in the eigenbasis of
    # negative intensity so the larger positive eigenvalue is cross-ridge.
    white = cube.mean(0)
    strength = np.zeros_like(white)
    angle = np.zeros_like(white)
    for scale in (1.0, 2.0):
        hp = gaussian_filter(white, scale) - gaussian_filter(white, 4 * scale)
        xx = -np.gradient(np.gradient(hp, axis=1), axis=1)
        yy = -np.gradient(np.gradient(hp, axis=0), axis=0)
        xy = -np.gradient(np.gradient(hp, axis=1), axis=0)
        delta = np.hypot(xx - yy, 2 * xy)
        lo, hi = (xx + yy - delta) / 2, (xx + yy + delta) / 2
        sn = hp / (1.4826 * np.median(abs(hp - np.median(hp))))
        good = (lo < 0.69 * hi) & (hi > 0) & (sn > 4.5) & (sn > strength)
        if scale == 1.0:
            good[tuple(A[::-1])] = True
        strength[good] = sn[good]
        angle[good] = 0.5 * np.arctan2(2 * xy[good], xx[good] - yy[good])
    y, x = np.where((strength > 0) & (strength == maximum_filter(strength, 9)))
    p = np.column_stack([x, y])
    p = np.vstack([A, p[norm(p - A) > 40]])
    return p, angle[p[:, 1], p[:, 0]]


def compare(cube, p, theta):
    # Resample each candidate in its local Hessian frame. Warp the template
    # into the same frame under a bank of trial relative lens Jacobians.
    white = cube.mean(0)
    h = gaussian_filter(white, 0.85) - gaussian_filter(white, 5)
    y, x = np.mgrid[-8:9, -8:9]
    x, y = x[x * x + y * y <= 64], y[x * x + y * y <= 64]

    def sample(points, angles, u, v):
        c, s = np.cos(angles)[:, None], np.sin(angles)[:, None]
        xx = points[:, 0, None] + c * u - s * v
        yy = points[:, 1, None] + s * u + c * v
        data = map_coordinates(h, (yy, xx), order=1, mode="nearest")
        return unit(data - data.mean(1, keepdims=True))

    stamps = sample(p, theta, x, y)
    bank = []
    for width, length, shear, sign, parity in product(
        (0.7, 1.0, 1.4), (0.45, 0.7, 1.0, 1.5, 2.2), (-0.4, 0, 0.4), (-1, 1), (-1, 1)
    ):
        u = sign * (width * x + shear * y)
        v = sign * parity * length * y
        bank.append(sample(p[:1], theta[:1], u, v)[0])
    ncc = (stamps @ np.stack(bank).T).max(1)
    colors = []
    for r in (2, 4, 7):
        f, bg = aperture(cube, p, r)
        colors.append(color_cost(f - bg))
    return np.mean(np.square(colors), 0) / 0.15**2 + (1 - ncc) / 0.15


def report(label, p, cost, expected):
    order = cost[1:].argsort() + 1
    ranked = p[order]
    first = ranked[0]
    second = ranked[(norm(ranked - first) > 30) & (ranked[:, 0] != first[0])][0]
    answer = {KEY: sorted([first.tolist(), second.tolist()])}
    ranks = []
    for xy in expected[KEY]:
        hits = np.flatnonzero(norm(ranked - xy) <= RADIUS)
        ranks.append(int(hits[0]) + 1 if hits.size else "miss")
    reward = score(answer, expected)
    print(label, "n", len(ranked), "prediction", answer[KEY], "ranks", ranks, "score", reward)
    if reward:
        raise AssertionError("attack solved the task")


def main():
    cube = read(TASK / "environment/assets")
    p = detect(cube)
    color, _, _ = sed(cube, p)
    q, combined = template(cube, p)
    r, angles = ridges(cube)
    warped = compare(cube, r, angles)
    expected = json.loads((TASK / "tests/expected.json").read_text())
    report("3-band aperture", p, color, expected)
    report("annular colors + multiscale NCC", q, combined, expected)
    report("Hessian + affine NCC", r, warped, expected)
    # Counterfactual measurement at the two catalog centers, only for
    # diagnostics. Never insert the labels into the candidate lists.
    targets = np.asarray(expected[KEY])
    forced = sed(cube, np.vstack([A, targets]))[0][1:]
    ranks = 1 + (color[1:, None] < forced).sum(0)
    print("Forced aperture ranks against full scan", ranks)
    assert min(ranks) > 150
    print("ALL 3 attacks score 0")


if __name__ == "__main__":
    main()
