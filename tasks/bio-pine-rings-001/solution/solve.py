"""Two polar tracking passes on the input scan. No source annotations are read."""

import json
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.signal import find_peaks


def edges(image, origin, count, blur, normalizer):
    """Positive radial contrast, normalized against the local background."""
    angles = np.arange(count)[:, None] * (2 * np.pi / count)
    r = np.arange(830)
    strip = cv2.remap(
        image,
        (origin[0] + np.cos(angles) * r).astype(np.float32),
        (origin[1] + np.sin(angles) * r).astype(np.float32),
        cv2.INTER_LINEAR,
    )[:, :, 1].astype(float)
    mode = ("wrap", "nearest")
    grad = gaussian_filter(strip, blur, order=(0, 1), mode=mode)
    scale = np.sqrt(gaussian_filter(grad**2, normalizer, mode=mode))
    return np.clip(grad / (scale + 1e-6), -3, 3)


def aligned(field, angle):
    offset = int(np.rint(angle * len(field) / (2 * np.pi)))
    return np.roll(field, -offset, axis=0)


def band_area(field, radius):
    """Select a closed sequence of inner/outer peak pairs with a soft width prior."""
    start = int(radius) - 135
    candidates, links = [], []
    for t, row in enumerate(field):
        peaks = find_peaks(row[start:start + 270], distance=16, prominence=0.4)[0] + start
        peaks = peaks[(peaks > 30) & (peaks < 815)]
        if len(peaks) < 2:
            peaks = np.array([round(radius) - 20, round(radius) + 20])
        i, j = np.triu_indices(len(peaks), 1)
        width = peaks[j] - peaks[i]
        pairs = np.column_stack((peaks[i], peaks[j]))[(width >= 15) & (width <= 115)]
        if t == 0:
            pairs = pairs[(pairs[:, 0] < radius - 4) & (pairs[:, 1] > radius + 4)]
        if not len(pairs):
            pairs = np.array([[round(radius) - 22, round(radius) + 22]])

        width = pairs[:, 1] - pairs[:, 0]
        cost = -row[pairs].sum(axis=1) + 0.001 * (width - 50)**2
        cost += 0.00015 * (pairs.mean(axis=1) - radius)**2
        if t == 0:
            guess = [max(np.r_[radius - 90, peaks[peaks < radius - 5]]),
                     min(np.r_[radius + 90, peaks[peaks > radius + 5]])]
            seed = pairs[np.argmin(np.sum((pairs - guess)**2, axis=1))]
            cost += np.sum((pairs - seed)**2, axis=1)
        else:
            delta = pairs[:, None, :] - candidates[-1][None, :, :]
            # Cap the jump penalty across deep stains or the open crack.
            transitions = previous + np.minimum(
                0.1 * (delta**2).sum(axis=2), 9 + 0.012 * np.abs(delta).sum(axis=2)
            )
            links.append(transitions.argmin(axis=1))
            cost += transitions.min(axis=1)
        candidates.append(pairs)
        previous = cost

    index = np.argmin(previous + 0.1 * np.sum((candidates[-1] - seed)**2, axis=1))
    area = 0
    for t in reversed(range(len(candidates))):
        inner, outer = candidates[t][index]
        area += outer**2 - inner**2
        if t:
            index = links[t-1][index]
    return np.pi * area / len(field)


def opposite_midpoint(field, radius):
    """Use broader angular smoothing and track the two radial edges independently."""
    width = 201
    left = round(radius) - width // 2
    signal = field[:, left:left + width]
    profile = signal[[-1, 0, 1]].mean(axis=0)
    peaks = find_peaks(profile, distance=20, prominence=0.6)[0]
    lo, hi = peaks[peaks < 93], peaks[peaks > 107]
    seeds = np.array([lo[-1] if len(lo) else 75, hi[0] if len(hi) else 125])
    anchor = (np.arange(width) - seeds[:, None])**2
    cost = anchor.astype(float)
    steps = np.arange(-6, 7)
    history = []
    for row in signal[1:]:
        choices = np.stack([np.roll(cost, step, axis=1) for step in steps])
        choices += 0.06 * steps[:, None, None]**2
        history.append(steps[choices.argmin(axis=0)])
        cost = choices.min(axis=0) + 0.0004 * anchor - row
        cost[:, :6] = cost[:, -6:] = np.inf
    pos = (cost + 0.06 * anchor).argmin(axis=1)
    for link in reversed(history[len(field) // 2:]):
        pos -= link[np.arange(2), pos]
    return round(float(left + pos.mean()))


def solve(root):
    cv2.setNumThreads(1)
    image = cv2.imread(str(root / "scan.png"))
    probes = json.loads((root / "probes.json").read_text())
    origin = np.array(probes["center"])
    fine = edges(image, origin, 720, (1.8, 2.5), (4, 31))
    coarse = edges(image, origin, 360, (4, 3), (6, 36))
    areas, radii = {}, {}
    for name, point in probes["points"].items():
        x, y = np.asarray(point) - origin
        angle, radius = np.arctan2(y, x), np.hypot(x, y)
        areas[name] = band_area(aligned(fine, angle), radius)
        radii[name] = opposite_midpoint(aligned(coarse, angle), radius)
    return {"order": "".join(sorted(areas, key=areas.get)), "radii": radii}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    (root / "answer.json").write_text(json.dumps(solve(root)) + "\n")
