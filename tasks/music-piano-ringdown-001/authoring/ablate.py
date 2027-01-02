"""Test whether any per-mode powers can explain the images under wrong calibration."""

import json
from pathlib import Path
import sys
import numpy as np
from loading import loads
from plan import plan

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import decode as d  # noqa: E402


def test():
    assets = root / "environment/assets"
    flat, images = d.scans(assets)
    _, bank = d.read(assets)
    aperture = d.recover_shutters(flat)
    shifted = aperture.copy()
    shifted[0] = np.roll(shifted[0], 1, axis=1)
    avg = np.full(144, 3.5)
    rigs = [
        (r["speed"], np.array(load["mass"]), np.array(load["spring"]))
        for r, load in zip(plan(), loads(), strict=True)
    ]
    records = []
    for i, (target, rig) in enumerate(zip(images, rigs, strict=True)):
        y = target.ravel().astype(float)

        def fit(settings, shutters):
            _, spatial, _ = d.power_dictionary(*settings, bank)
            matrix = d.transport(shutters, spatial)
            # Unconstrained real powers form a superset of physical inputs.
            x = d.pos(matrix.T @ matrix, matrix.T @ y, assume_a="pos")
            return float(np.sqrt(np.mean((matrix @ x - y) ** 2)))

        near = rig[0] + (1 if rig[0] < 125 else -1)
        records.append(
            dict(
                correct=fit(rig, aperture),
                rounded_gates=fit(rig, np.rint(aperture)),
                offset_one_gate=fit(rig, shifted),
                speed_off_by_one=fit((near, *rig[1:]), aperture),
                uniform=fit((rig[0], avg, avg), aperture),
                neighboring_trial=fit(rigs[(i + 1) % 12], aperture),
            )
        )
        print(i + 1, records[-1], file=sys.stderr, flush=True)
    return dict(metric="minimum RMS pixel residual in sensor counts", trials=records)


if __name__ == "__main__":
    print(json.dumps(test(), indent=2))
