"""Principal-point sweep and joint annotation sensitivity. No change to the fit."""

import json
import sys
from datetime import datetime
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import recover as r


def measure(result, truth):
    # The measured canopy in B supports the declining branch. This experiment
    # is conditional on the branch and does not estimate seasonal accuracy.
    stamp = r.dates(result[2:6])[1]
    d = datetime.strptime("2025-" + stamp, "%Y-%m-%d %H:%M")
    return (d.date() - truth.date()).days, (
        d.hour - truth.hour
    ) * 60 + d.minute - truth.minute


def draw(point, noise, rng):
    def vary(p):
        return p + rng.uniform(-noise, noise, size=p.shape)

    feet = vary(r.feetB)
    ground = vary(r.groundB)
    ground[:2] = feet[:2]
    return r.solve(
        vary(r.groundA),
        ground,
        vary(r.headsA),
        feet,
        vary(r.headsB),
        vary(r.shadowsB),
        cb=point,
    )


def main():
    truth = datetime.fromisoformat(
        json.loads((ROOT / "tests/gt.json").read_text())["timestamp"]
    )
    center = np.array([1408.0, 792.0])
    full = np.array([6000 / 2 - 1920, 4000 / 2 - 2150])
    for w in np.linspace(0, 1, 5):
        pp = center + w * (full - center)
        val = r.solve(cb=pp)
        print(
            "B center",
            pp.tolist(),
            "seasonal candidates",
            r.dates(val[2:6]),
            "late-season error",
            measure(val, truth),
        )
    for pp in [center, full]:
        for width in [1, 2]:
            rng = np.random.default_rng(254)
            samples = np.array(
                [measure(draw(pp, width, rng), truth) for j in range(500)]
            )
            hits = np.all(np.abs(samples) <= [10, 60], axis=1)
            print(
                "B center",
                pp.tolist(),
                "uniform ±",
                width,
                "px",
                int(hits.sum()),
                "/ 500 pass",
                "signed day/minute P05/50/95",
                np.percentile(samples, [5, 50, 95], axis=0, method="nearest")
                .astype(int)
                .tolist(),
                flush=True,
            )


if __name__ == "__main__":
    main()
