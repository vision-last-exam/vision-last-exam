"""Blind calibration from differential moveout on the public raster panels."""

import itertools
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import signal
from scipy.ndimage import gaussian_filter1d

# The unordered control coordinates, in the order printed in instruction.md.
SITES = np.array([
    [-183.752050, 200.392717], [219.656077, -85.368015],
    [-64.972753, 155.814115], [69.604215, -242.860395],
    [54.989594, 60.708093], [-77.755721, 72.559137],
    [1.603775, 234.832788], [-50.236742, -152.232193],
])


def read_panel(path):
    ink = np.asarray(Image.open(path)).reshape(17, 97, -1) < 100
    count = ink.sum(axis=1)
    return np.einsum("ijk,j->ik", ink, 48.0 - np.arange(97)) / np.maximum(count, 1)


def lags(traces):
    # Favor the coherent, longer-period part of the wave packet over site noise.
    filt = signal.butter(3, [0.055, 0.45], fs=20, btype="bandpass", output="sos")
    y = signal.sosfiltfilt(filt, traces)[:, 160:2040] * signal.windows.tukey(1880, 0.24)
    live = np.flatnonzero(y.any(axis=1))
    y = y[live] / np.linalg.norm(y[live], axis=1, keepdims=True)
    f = np.fft.rfft(y, n=4096)
    i, j = np.triu_indices(len(live), 1)
    grid = np.arange(-840, 841)
    corr = np.fft.irfft(f[i] * f[j].conj())[:, grid]
    delays = grid[np.argmax(corr, axis=1)] / 20
    quality = np.maximum(corr.max(axis=1), 0) ** 4
    design = np.eye(len(live))[i] - np.eye(len(live))[j]
    # Consistency around cycles downweights lags that lock onto the wrong phase.
    w = quality
    for k in range(10):
        q = np.linalg.lstsq(design * w[:, None], delays * w, rcond=None)[0]
        residual = q[i] - q[j] - delays
        w = quality / np.sqrt(1 + (residual / max(0.35, 5 * 0.5**k))**2)
    result = np.full(len(traces), np.nan)
    result[live] = q - np.median(q)
    return result


def geometry(times):
    # Per-event origins and per-receiver statics are additive. The remaining
    # plane-wave delays factor into a slowness vector and a station vector.
    z = np.nan_to_num(times)
    for k in range(50):
        bias = z.mean(axis=0) + z.mean(axis=1, keepdims=True) - z.mean()
        u, s, v = np.linalg.svd(z - bias, full_matrices=False)
        fit = (u[:, :2] * s[:2]) @ v[:2] + bias
        lim = max(0.45, 5 * 0.85**k)
        z = fit + np.nan_to_num((times - fit).clip(-lim, lim))
    return v[:2].T, fit, s


def register(points):
    # Find the two best injections. A partial affine residual is a lower
    # bound on every extension, even if the map is subsequently refitted.
    controls = np.c_[SITES, np.ones(len(SITES))]
    tri = np.array(list(itertools.combinations(range(len(SITES)), 3)))
    first = list(tri[np.argmax(abs(np.linalg.det(controls[tri])))])
    order = first + [i for i in range(len(SITES)) if i not in first]
    n = len(points)
    limit = 0.04
    while limit <= 0.16:
        candidates = np.array(list(itertools.permutations(range(n), 3)))
        for k in range(4, len(order) + 1):
            row, new = np.where((candidates[:, :, None] != np.arange(n)).all(axis=1))
            candidates = np.column_stack([candidates[row], new])
            design = controls[order[:k]]
            proj = np.eye(k) - design @ np.linalg.pinv(design)
            error = np.linalg.norm(proj @ points[candidates], axis=(1, 2))
            if k < len(order):
                candidates = candidates[error <= limit]
        winners = np.argsort(error)
        if len(winners) >= 2 and error[winners[1]] <= limit:
            ties = candidates[winners[0]][np.argsort(order)]
            return ties, error[winners[:2]]
        limit *= 2
    raise ValueError("No consistent control geometry")


def beam(traces, xy):
    # Evaluate all pairs at a *common* trial slowness, retaining secondary
    # correlation peaks that the independent delay picks discarded.
    live = np.flatnonzero(traces.any(axis=1))
    tapered = traces[live] * signal.windows.tukey(traces.shape[1], 0.35)
    f = np.fft.rfft(tapered, n=4096)
    hz = np.fft.rfftfreq(4096, 0.05)
    f /= (gaussian_filter1d(abs(f)**2, 4, axis=1) + 1)**0.25
    f[:, (hz <= 0.055) | (hz >= 0.45)] = 0
    f /= np.linalg.norm(f, axis=1, keepdims=True)
    i, j = np.triu_indices(len(live), 1)
    correlation = np.fft.irfft(f[i] * f[j].conj()) * 2048
    angle = np.radians(np.arange(360))
    slowness = np.arange(35, 86) / 1000
    direction = -np.column_stack([np.sin(angle), np.cos(angle)])
    grid = direction[:, None, :] * slowness[None, :, None]
    baselines = xy[live[i]] - xy[live[j]]
    delay = np.einsum("ij,kj->ik", baselines, grid.reshape(-1, 2))
    indices = np.rint(20 * delay).astype(int)
    score = correlation[np.arange(len(i))[:, None], indices].mean(axis=0)
    return score.reshape(360, -1).max(axis=1)


def invert(times, panels):
    points, fit, spectrum = geometry(times)
    ties, costs = register(points)
    h = np.c_[points, np.ones(len(points))]
    xy = h @ np.linalg.lstsq(h[ties], SITES, rcond=None)[0]
    xy[ties] = SITES
    gradients = np.linalg.lstsq(np.c_[xy, np.ones(len(xy))], fit.T, rcond=None)[0]
    # Travel time increases away from a source, not towards it.
    bearings = np.degrees(np.arctan2(-gradients[0], -gradients[1])) % 360
    for i in np.flatnonzero(np.nanmedian(abs(times - fit), axis=1) > 0.5):
        bearings[i] = beam(panels[i], xy).argmax()
    answer = {
        "ties": (ties + 1).tolist(),
        "locations": np.delete(xy, ties, axis=0).tolist(),
        "bearings": bearings.tolist(),
    }
    return answer, costs, spectrum


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    panels = [read_panel(p) for p in sorted(workspace.glob("panel??.png"))]
    answer, _, _ = invert(np.stack([lags(x) for x in panels]), panels)
    (workspace / "answer.json").write_text(json.dumps(answer, allow_nan=False) + "\n")
