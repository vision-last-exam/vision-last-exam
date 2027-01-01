"""Recover associations from channel morphology, spectra and position-velocity diagrams."""

import os

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import (
    gaussian_filter,
    gaussian_filter1d,
    binary_opening,
    binary_closing,
)
from scipy.optimize import linear_sum_assignment
import sys, json


def colors(im, kind, threshold=37):
    r, g, b = im.transpose(2, 0, 1) / 255.0
    if kind == "channel":
        flag = (np.ptp(im, axis=2) > threshold) & ~((r > g + 0.13) & (r > b + 0.08))
        m = binary_opening(binary_closing(flag))

        def tiles(x):
            return x.reshape(3, 96, 7, 149).transpose(0, 2, 1, 3).reshape(21, 96, 149)

        return tiles(m), tiles(m * (0.18 + g))
    flag = np.ptp(im, axis=2) > 60
    m = binary_opening(binary_closing(flag, iterations=2))
    return m, m * (0.09 + np.clip(0.34 * (1 + r - b) + 0.27 * g, 0, 1))


def spectrum(im):
    r, g, b = im.transpose(2, 0, 1)
    zero = np.argmax(((im.mean(2) < 217) & (np.ptp(im, axis=2) < 30)).sum(1))
    shade = ((g - r > 7) & (g - b > 7) & (g > 203) & (g < 248)).sum(0)
    y, x = np.where(r > g + 72)
    trace = np.bincount(x, y, minlength=len(shade)) / np.maximum(
        1, np.bincount(x, minlength=len(shade))
    )
    flux = np.where(trace == 0, 0, np.maximum(zero - trace, 0))
    zone = np.flatnonzero(shade > 1)
    flux[: zone[0]] = flux[zone[-1] :] = 0
    return np.maximum(flux, shade)


def slit_candidates(t, y, x, v):
    data = np.vstack([t, y, x])
    cov = np.cov(data, aweights=v)
    # Consider the long axis and the projected velocity gradient.
    u = np.linalg.eigh(cov[1:, 1:])[1][:, -1]
    if np.dot(cov[0, 1:], u) < 0:
        u = -u
    a = np.arctan2(u[1], u[0])
    for alpha in (
        a,
        a - 0.24,
        a + 0.24,
        a + 0.5,
        a - 0.5,
        np.arctan2(cov[0, 2], cov[0, 1]),
    ):
        yield (
            x * np.sin(alpha) + y * np.cos(alpha),
            y * np.sin(alpha) - x * np.cos(alpha),
        )


def normalized(t, x, w, width):
    def rescale(v):
        m = np.average(v, weights=w)
        s = np.sqrt(np.average((v - m) ** 2, weights=w))
        return (v - m) / max(0.25, s)

    a, b = rescale(t), rescale(x)
    if np.cov(a, b, aweights=w)[0, 1] < 0:
        b = -b
    frame = np.histogram2d(a, b, bins=40, range=[(-3, 3), (-3, 3)], weights=w)[0]
    r = gaussian_filter(frame, width)
    return (r / np.linalg.norm(r)).ravel()


def projected(Q, power):
    m, v = Q
    t, y, x = np.nonzero(m)
    w = v[t, y, x] ** power
    x = x - v.shape[2] / 2
    y = y - v.shape[1] / 2
    result = []
    for along, across in slit_candidates(t, y, x, w):
        for r in [7, 15, 40]:
            q = w * np.exp(-(across**2) / (2 * r * r))
            result.append(normalized(t, along, q, (1.7, 1.25)))
    return np.array(result)


def diagram(Q, power):
    m, v = Q
    t, x = np.nonzero(m)
    s = normalized(t, x, v[t, x] ** power, (1.95, 1.4))
    return [s, s[::-1]]


def spectral_weights(counts, spectra, smoothing=0.5):
    # Sample the line in channel units. Allow offsets around the systemic velocity
    # and modest changes in the step, with a cost for both.
    offsets = np.arange(-1.2, 1.201, 0.05)
    scales = np.arange(0.8, 1.21, 0.025)
    at = (np.arange(21) - 10)[None, None, :] * scales[:, None, None] + offsets[
        None, :, None
    ]
    cost = 0.008 * offsets[None, :] ** 2 + (scales[:, None] - 1) ** 2
    c = counts / np.linalg.norm(counts, axis=1, keepdims=True)
    out = []
    for v in spectra:
        axis = (np.arange(len(v)) - (len(v) - 1) / 2) * 19.5 / len(v)
        grid = np.interp(
            at, axis, gaussian_filter1d(v, smoothing * len(v) / 19.5), left=0, right=0
        )
        norm = grid / np.maximum(1e-15, np.linalg.norm(grid, axis=-1, keepdims=True))
        out.append(((c @ norm.reshape(-1, 21).T) - cost.ravel()).max(axis=1))
    return np.array(out).T


def observations(root, threshold=37):
    c = [
        colors(np.array(Image.open(f).convert("RGB"), float), "channel", threshold)
        for f in sorted(root.glob("C*.webp"))
    ]
    plate = [
        np.array(Image.open(f).convert("RGB"), float)
        for f in sorted(root.glob("P*.png"))
    ]
    pv = [colors(v[208:, 3:-3], "slit") for v in plate]
    curves = np.array([spectrum(v[:198]) for v in plate])
    return c, pv, curves


def parts(obs, smoothing=0.5):
    c, pv, curves = obs
    spec = []
    proj = []
    for j in (0, 1):
        counts = np.array([q[j].sum(axis=(1, 2)) for q in c])
        spec.append(spectral_weights(counts, curves, smoothing))
    for p in [1.0, 0.1]:
        a = np.array([projected(q, p) for q in c])
        b = np.array([diagram(q, p) for q in pv])
        cross = (a.reshape(-1, 1600) @ b.reshape(-1, 1600).T).reshape(
            len(c), 18, len(pv), 2
        )
        proj.extend([cross[:, :3].max(axis=(1, 3)), cross.max(axis=(1, 3))])
    return np.array(spec), np.array(proj)


def score(S, P, slit_weight=0.5):
    return S.mean(0) + slit_weight * P.mean(0)


def assignment(M):
    i, j = linear_sum_assignment(-M)
    return j + 1, float(M[i, j].sum())


if __name__ == "__main__":
    root = Path(sys.argv[1])
    answer, value = assignment(score(*parts(observations(root))))
    text = json.dumps({"partners": answer.tolist()})
    print(text, value)
    if "--write" in sys.argv:
        (root / "answer.json").write_text(text + "\n")
