"""Estimate radial localization scatter on three separate FOD training scans."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi

from replay import labels, exposures
from coarse import native as s

TRAINING = ("s02_d09", "s04_d09", "s08_d06")


def edt(mask):
    return ndi.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1, 1:-1]


def one(folder, name):
    path = folder / "Avocado/Training" / name
    truth = labels(path) == 4
    xyz = np.argwhere(truth)
    # Use one padded region for the two distance fields, retaining small cavities.
    box = tuple(slice(max(0, lo-14), min(n, hi+15))
                for lo, hi, n in zip(xyz.min(0), xyz.max(0), s.SHAPE))
    assert truth[box].sum() == truth.sum()
    reference = edt(truth[box])
    del truth
    vol, internal = s.envelope(s.reconstruct(exposures(path)))
    estimated = edt((vol[box] < .005) & internal[box])
    estimated = np.maximum(0., estimated - .5)
    edge = (reference >= s.RADIUS) & (reference < s.RADIUS + 1)
    error = estimated[edge] - reference[edge]
    return {"scan": name, "centres": len(error),
            "signed_median_steps": float(np.median(error)),
            "abs_p50_steps": float(np.percentile(abs(error), 50)),
            "abs_p90_steps": float(np.percentile(abs(error), 90)),
            "abs_p95_steps": float(np.percentile(abs(error), 95))}


def main(folder):
    s.cv.setNumThreads(1)
    scans = []
    for name in TRAINING:
        row = one(folder, name)
        print(row, flush=True)
        scans.append(row)
    q = float(np.median([r["abs_p90_steps"] for r in scans]))
    radial = float(np.ceil(q*s.PITCH*100)/100)
    length = int(np.ceil(2*radial/s.PITCH))
    result = {"training": scans, "pitch_mm": s.PITCH, "median_abs_p90_mm": q*s.PITCH,
              "allowance_mm": radial, "length_steps": length,
              "length_allowance_mm": length*s.PITCH}
    print("radial mm", radial, "length steps", length)
    path = Path(__file__).with_name("calibration.json")
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
