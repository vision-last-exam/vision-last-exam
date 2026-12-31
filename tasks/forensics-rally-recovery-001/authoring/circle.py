"""Generic full-block audio matching. No gain model or buffer boundary estimation.

The default grants correct parents. Pass --blind to infer the parents from audio.
Requires shallow.py, pcm_check.py, PyAV, NumPy, and SciPy.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.fft import rfft, irfft
from scipy.optimize import linear_sum_assignment

from pcm_check import pcm
from shallow import legal


def unit(x):
    y = x - x.mean(axis=-1, keepdims=True)
    return y / np.maximum(1e-12, np.linalg.norm(y, axis=-1, keepdims=True))


def features(x, y, name, bins):
    def convert(data):
        magnitude = np.abs(data[..., :-1])
        bands = magnitude.reshape(*magnitude.shape[:-1], bins, -1)
        f = np.log1p(np.sqrt((bands**2).mean(axis=-1)))
        if name == "flat":
            f -= f.mean(axis=(0, 1), keepdims=True)
        return unit(f)

    return convert(x), convert(y)


def pairwise(a, b, idx, method):
    """Collect cheap spectral or waveform scores for each candidate parent pair."""
    out = np.empty((len(idx), 7, 20), dtype=np.float64)
    for start in range(0, len(idx), 6):
        i, j = idx[start : start + 6].T
        if method == "dot":
            scores = b[j] @ a[i].transpose(0, 2, 1)
        else:
            c = b[j, :, None] * a[i, None].conj()
            v = irfft(c, workers=1)
            if method == "signed":
                scores = v.max(axis=-1)
            else:
                peak = np.abs(v).max(axis=-1)
                if method == "psr":
                    peak /= np.maximum(1e-12, v.std(axis=-1))
                scores = peak
        out[start : start + len(i)] = scores
    return out


def fft_weight(x, band, beta, flatten):
    hz = np.arange(x.shape[-1]) * 12.5
    x = x.copy()
    if flatten:
        x /= np.maximum(1e-12, np.median(np.abs(x), axis=(0, 1), keepdims=True))
    x[..., (hz < band[0]) | (hz > band[1])] = 0
    x /= np.maximum(1e-10, np.abs(x)) ** beta
    return x / np.maximum(1e-12, np.linalg.norm(x, axis=-1, keepdims=True))


def inputs(task, blind):
    media = task / "environment" / "assets"
    a = pcm(media / "A.mov", 22).astype("f")
    b = pcm(media / "B.mov", 21).astype("f").reshape(21, 7, 3840)
    a = np.lib.stride_tricks.sliding_window_view(a, 3840, axis=1)[:, ::1920, :]
    chain = json.loads((task / "tests" / "gt.json").read_text())["chain"]
    pairs = sorted(zip(chain[:-1], chain[1:]), key=lambda z: z[0][1])
    parents = np.array([nxt[0] - 1 for _, nxt in pairs])
    starts = np.array([row[3] for row, _ in pairs])
    if blind:
        idx = np.indices((22, 21)).reshape(2, -1).T
    else:
        idx = np.stack([parents, np.arange(21)], axis=-1)
    return a, b, idx, parents, starts


def evaluate(name, scores, idx, parents, starts):
    fitted = legal(-scores)
    value = np.take_along_axis(scores, fitted[..., None], axis=-1).sum(axis=(1, 2))
    if len(idx) == 21:
        select = np.arange(21)
    else:
        row, col = linear_sum_assignment(-value.reshape(22, 21))
        select = (row * 21 + col)[col.argsort()]
    correct_parent = idx[select, 0] == parents
    nearest = (scores[select].argmax(axis=-1) == starts) & correct_parent[:, None]
    hits = (fitted[select] == starts) & correct_parent[:, None]
    print(
        f"{name:24} {correct_parent.sum():7d} {nearest.sum():8d} "
        f"{hits.sum():8d} {hits.all(axis=1).sum():8d}",
        flush=True,
    )


def main(task, blind, names):
    a, b, idx, parents, starts = inputs(task, blind)
    x, y = rfft(a, workers=1), rfft(b, workers=1)
    print("Parents inferred" if blind else "Parents granted")
    print("Method                   parents  nearest disjoint fullsets")

    def test(name, get, method):
        if names and name not in names:
            return
        u, v = get()
        evaluate(name, pairwise(u, v, idx, method), idx, parents, starts)

    test("zero-lag", lambda: (unit(a), unit(b)), "dot")
    for m, n in [("raw", 32), ("flat", 32), ("flat", 192), ("flat", 1920)]:
        test(f"spectrum-{m}-{n}", lambda: features(x, y, m, n), "dot")
    for name, lo, hi, beta, flat, method in [
        ("circular", 1, 24000, 0, False, "signed"),
        ("circular-abs", 1, 24000, 0, False, "abs"),
        ("gcc-phat", 1, 24000, 1, False, "signed"),
        ("gcc-phat-abs", 1, 24000, 1, False, "abs"),
        ("hp2", 2000, 24000, 0, False, "abs"),
        ("hp4", 4000, 24000, 0, False, "abs"),
        ("bp2-10", 2000, 10000, 0, False, "abs"),
        ("phat2-10", 2000, 10000, 1, False, "abs"),
        ("phat2-18", 2000, 18000, 1, False, "abs"),
        ("whiten2-18", 2000, 18000, 0, True, "abs"),
        ("whiten2-10", 2000, 10000, 0, True, "abs"),
        ("soft-phat2-18", 2000, 18000, 0.5, False, "abs"),
        ("soft-flat2-18", 2000, 18000, 0.5, True, "abs"),
        ("psr-soft2-18", 2000, 18000, 0.5, False, "psr"),
    ]:
        test(
            name,
            lambda: tuple(fft_weight(z, (lo, hi), beta, flat) for z in (x, y)),
            method,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    parser.add_argument("--blind", action="store_true")
    parser.add_argument("--only", nargs="+")
    args = parser.parse_args()
    main(args.task, args.blind, args.only)
