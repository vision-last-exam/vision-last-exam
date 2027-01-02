"""Counterfactual photometry. Grant all alignment and true mechanical motion."""

import json
from pathlib import Path
import numpy as np
from audit import reference, d
from experiment import evolve, schedule, plan, loads, stream


def rms(angle, centered):
    # Fit a separate static sine and cosine coefficient per pixel using
    # just the last 20 frames, then predict the first 28.
    c, s = np.cos(angle), np.sin(angle)
    a, b, y = c[-20:], s[-20:], centered[-20:]
    cc, ss, cs = (a * a).sum(0), (b * b).sum(0), (a * b).sum(0)
    cy, sy = (a * y).sum(0), (b * y).sum(0)
    den = cc * ss - cs * cs
    alpha = (ss * cy - cs * sy) / den
    beta = (cc * sy - cs * cy) / den
    diff = centered[:28] - alpha * c[:28] - beta * s[:28]
    return float(np.mean(diff**2) ** 0.5)


def measure():
    assets = Path(__file__).resolve().parents[1] / "environment/assets"
    movies, bank = d.read(assets)
    pcm = np.rint(bank * 32768).astype(np.int16)
    gen = stream(5)
    excite = stream(6)
    rows = []
    y, x = np.indices((d.N, d.N))
    for img, run, load, clock in zip(movies, plan(), loads(), schedule(), strict=True):
        phase = img.astype(float) - 128
        tap, ref, coeff = reference(gen)
        u, _ = evolve(pcm, run, load, clock, excite)
        motion = u.reshape(48, 4, d.N, d.N)[:, tap, y, x]
        exact = ref + motion

        def remove(err):
            return sum(
                2 * np.pi * val[:, tap] * field
                for val, field in zip(err.transpose(1, 0, 2), d.F0, strict=True)
            )

        flat = coeff.copy()
        flat[:, 2] = 0
        rows.append(
            dict(
                full=rms(exact, phase),
                frozen_motion=rms(ref, phase),
                plane=rms(exact - remove(coeff - flat), phase),
                integer_tilts=rms(exact - remove(flat - np.rint(flat)), phase),
                order_shift=rms(ref + np.roll(motion, 1, axis=0), phase),
            )
        )
    return rows


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
