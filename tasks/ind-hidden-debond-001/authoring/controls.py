"""Re-run the reference, ablations and time-of-flight controls from the two image stacks."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi, signal

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import solver as s


def envelopes(change):
    # Give the simpler method the same registration as the reference.
    amplitude = abs(signal.hilbert(change, axis=0))
    lines = np.arange(9, 125, 12)
    yy, xx = [q.ravel() for q in np.meshgrid(lines, lines)]
    traces = amplitude[:, yy, xx]
    x, y = np.meshgrid(np.arange(-240, 241, 4), np.arange(-240, 241, 4))
    distance = (np.hypot(x, y)[:, :, None] +
                np.hypot(x[:, :, None]-(xx-62), y[:, :, None]-(yy-62)))
    for speed in [1.30, 1.45, 1.55, 1.65, 1.80, 2.0]:
        arrival = 32+distance*(1.28/speed)
        rays = np.broadcast_to(np.arange(len(xx)), arrival.shape)
        values = ndi.map_coordinates(traces, [arrival, rays], order=1)
        for first in (128, 192):
            field = np.where(arrival > first, values, 0).sum(axis=2)
            field[(abs(x) <= 62) & (abs(y) <= 62)] = 0
            j, i = np.unravel_index(field.argmax(), field.shape)
            yield dict(method="envelope", speed_km_s=speed, first=first,
                       centre_mm=[int(x[j, i]+250), int(y[j, i]+250)])


def compare():
    a, b = [s.read_window(ROOT / "environment/assets", k) for k in "AB"]
    diff = s.residual(a, b)
    rows = list(envelopes(diff))
    for mode, first, wave, isotropic in (
            ("post only", 192, b, False),
            ("raw difference", 192, b-a, False),
            ("dispersive, isotropic, all times", 0, diff, True),
            ("dispersive, isotropic", 192, diff, True),
            ("dispersive, directional", 160, diff, False),
            ("dispersive, directional", 192, diff, False),
            ("dispersive, directional", 224, diff, False)):
        u = s.focus(a, wave, first=first, isotropic=isotropic)
        rows.append(dict(method=mode, first=first, centre_mm=s.locate(u)))
    target = json.loads((ROOT / "tests/gt.json").read_text())["centre_mm"]
    for item in rows:
        d = float(np.linalg.norm(np.subtract(item["centre_mm"], target)))
        item.update(error_mm=d, reward=int(d <= 25))
    return {"offset_rc": s.offset(a, b), "controls": rows}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
