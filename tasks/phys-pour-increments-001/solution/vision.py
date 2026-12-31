"""Estimate bulk level from an individual 43-frame optical clip."""

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, uniform_filter1d

STRIPS = ((7, 57), (7, 28), (36, 57), (16, 48), (22, 42))


def track(strip, velocity=0.45):
    # Contrast of motion across a candidate boundary. Compress isolated splashes.
    change = np.abs(np.diff(strip.astype(float), axis=0))
    activity = gaussian_filter(np.sqrt(change + 0.3).mean(axis=2), (1.85, 1.35))
    log_activity = np.log(0.25 + activity)
    smooth = uniform_filter1d(log_activity, 9, axis=1)
    evidence = np.roll(smooth, -5, axis=1) - np.roll(smooth, 6, axis=1)

    # Keep the central estimate away from the bottle shoulder and base.
    center = len(change) // 2
    evidence[center, :40] = -100
    evidence[center, 132:] = -100
    rows = np.arange(28, 155)
    penalty = 0.24 * (rows[None, :] - rows[:, None] - velocity) ** 2
    scores = evidence[0, rows]
    back = []
    for frame in evidence[1:, rows]:
        proposals = scores[None, :] - penalty
        scores = proposals.max(axis=1) + frame
        back.append(proposals.argmax(axis=1))
    path = [scores.argmax()]
    for previous in reversed(back):
        path.append(previous[path[-1]])
    edge = rows[path[::-1]]

    # Center of excess motion underneath the leading edge.
    offsets = np.arange(-6, 18)
    indices = np.clip(edge[:, None] + offsets, 0, strip.shape[1] - 1)
    local = np.take_along_axis(activity, indices, axis=1)
    weights = np.maximum(0, local - local[:, :2].mean(axis=1, keepdims=True))
    shift = (weights * offsets).sum(axis=1) / np.maximum(0.001, weights.sum(axis=1))
    bulk = gaussian_filter1d(edge + shift, 3)[center]
    return bulk, edge[0] - edge[-1]


def estimate(v, minimum_motion=4, velocity=0.45):
    tracks = np.array([track(v[:, :, a:b], velocity) for a, b in STRIPS])
    # Ribs can produce a strong but stationary motion boundary.
    moving = tracks[:, 1] >= minimum_motion
    if moving.sum() >= 2:
        tracks = tracks[moving]
    return float(np.median(tracks[:, 0]))
