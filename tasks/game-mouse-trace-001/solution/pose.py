"""Recover relative yaw and pitch from pairs of matched image points."""

import numpy as np
from panorama import recover_turn

# Shared camera intrinsics for the centered crop, in pixels.
FOCAL = 480.0
CENTER = np.array([429.5, 214.5])


def rays(matches):
    start = (matches[:, :2] - CENTER) / FOCAL
    finish = start + matches[:, 2:4] / FOCAL

    def unit(xy):
        v = np.column_stack((xy, np.ones(len(xy))))
        return v / np.linalg.norm(v, axis=1)[:, None]

    a, b = unit(start), unit(finish)
    return (a + b) / 2, b - a


def rough_rotation(matches):
    """Robust rotation-only fit, used as a prior for the parallax fit."""
    if len(matches) < 8:
        return np.zeros(3), 50.0
    mid, delta = rays(matches)
    confidence = np.prod(np.clip((matches[:, 4:7] - 0.5) / 0.4, 0.1, 1), axis=1)
    weight = confidence
    jac = np.cross(mid, delta)
    for scale in (20, 10, 6, 4, 2, 1, 1, 1):
        gram = (mid.T * weight) @ mid
        rotation = np.linalg.solve(np.eye(3) * np.trace(gram) - gram, weight @ jac)
        residual = np.linalg.norm((delta - np.cross(rotation, mid)) * FOCAL, axis=1)
        weight = confidence / (1 + (residual / scale) ** 2)
    return rotation * FOCAL, np.median(residual)


def pitch_profile(increments, rotation, error):
    # Yaw about the world vertical also induces apparent roll at nonzero pitch.
    # Fit a single initial pitch using these roll observations over the clip.
    mid = np.cumsum(increments) - 0.5 * increments
    votes = np.arctan2(rotation[:, 2], rotation[:, 1]) - mid
    votes = (votes + np.pi / 2) % np.pi - np.pi / 2
    weights = np.sum(rotation[:, 1:] ** 2, axis=1) / (1 + error) ** 1.5
    grid = np.linspace(-1, 1, 801)
    prior = np.exp(-0.5 * (grid / 0.23) ** 2)
    scores = prior * 100 + (weights / (1 + ((votes - grid[:, None]) / 0.055) ** 2)).sum(
        axis=1
    )
    return mid + grid[np.argmax(scores)]


def rotation_and_translation(matches, pitch, rough, error):
    """Search translation directions and fit two angles in each epipolar model."""
    mid, delta = rays(matches)
    shift = delta * FOCAL
    weight = np.prod(np.clip((matches[:, 4:7] - 0.58) / 0.36, 0.1, 1), axis=1)
    c, s = np.cos(pitch), np.sin(pitch)
    vertical = np.array([0, c, s])
    initial = np.array([rough[0], rough @ vertical])
    center = mid - np.cross(rough, shift) / (4 * FOCAL**2)

    def search(az, el, first_scale):
        t = np.column_stack(
            (np.cos(az) * np.cos(el), np.sin(el), np.sin(az) * np.cos(el))
        )
        n = np.cross(center, t[:, None, :])
        n /= np.sqrt((n * n).sum(2) + 0.0001)[:, :, None]
        jac = np.cross(mid, n)
        a, b = jac[:, :, 0], jac[:, :, 1] * c + jac[:, :, 2] * s
        d = (shift * n).sum(2)
        x0, y0 = initial
        residual = d - a * x0 - b * y0
        for scale in (first_scale, 2, 1, 0.6, 0.5):
            w = weight / (1 + (residual / scale) ** 2)
            aa, ab, bb = (
                (a * a * w).sum(1) + 0.06,
                (a * b * w).sum(1),
                (b * b * w).sum(1) + 0.06,
            )
            ad, bd = (a * d * w).sum(1) + 0.06 * x0, (b * d * w).sum(1) + 0.06 * y0
            det = aa * bb - ab * ab
            x, y = (ad * bb - bd * ab) / det, (bd * aa - ad * ab) / det
            residual = d - a * x[:, None] - b * y[:, None]

        # Penalize mixed depth signs, large residual flow and vertical travel.
        unexplained = shift - np.cross(
            np.column_stack((x, y * c, y * s))[:, None, :], mid
        )
        depth = (unexplained * t[:, None, :]).sum(2)
        power = (unexplained * unexplained).sum(2)
        loss = np.log1p((residual / 0.55) ** 2) + 0.14 * np.log1p(power / 16)
        score = (loss * weight).sum(1) / weight.sum()
        sign = np.sign(np.clip(depth, -1, 1) @ weight)
        score += (weight * np.clip(-depth * sign[:, None] - 0.25, 0, 1)).sum(
            1
        ) / weight.sum()
        score += 0.12 * np.abs(t @ vertical)
        k = np.argmin(score)
        return az[k], el[k], np.array([x[k], y[k]])

    el, az = np.meshgrid(
        np.arange(-1.26, 1.27, 0.21),
        np.linspace(-np.pi / 2, np.pi / 2, 25, endpoint=False),
    )
    az, el, estimate = search(
        np.r_[az.ravel(), 0, np.pi / 2], np.r_[el.ravel(), 1.57, 0], 6
    )
    for step in (0.045, 0.013, 0.004):
        az, el, estimate = search(
            az + np.tile(np.arange(-2, 3), 7) * step,
            el + np.repeat(np.arange(-3, 4), 5) * step,
            5,
        )
    if error < 0.5:
        estimate = initial * (1 - error**2) + estimate * error**2
    return estimate


def motion(matches, frames):
    """Two passes refine the pitch profile and recover the angular increments."""
    rotations, errors = map(np.asarray, zip(*(rough_rotation(v) for v in matches)))
    increments = 2 * np.arctan(rotations[:, 0] / (2 * FOCAL))
    for _ in range(2):
        pitch = pitch_profile(increments, rotations, errors)
        angles = np.zeros((len(matches), 2))
        for i, v in enumerate(matches):
            if len(v) >= 8:
                x, y = rotation_and_translation(v, pitch[i], rotations[i], errors[i])
                half_pitch = np.arctan(x / (2 * FOCAL))
                angles[i] = [
                    -2 * np.arctan(y / (2 * FOCAL) * np.cos(half_pitch)),
                    2 * half_pitch,
                ]
        increments = angles[:, 1]

    # Fast turns can exceed the local search even with many false matches.
    for i in np.flatnonzero(errors > 20):
        angles[i] = recover_turn(frames[i], frames[i + 1], angles[i])
    return angles * FOCAL
