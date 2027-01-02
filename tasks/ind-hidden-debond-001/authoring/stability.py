"""How well localized is the registered echo? No target coordinates enter the fits."""
import json
from pathlib import Path
import sys
import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import solver as s


def study(root):
    a, b = (s.read_window(root, name) for name in "AB")
    k = float(np.median(s.dispersion(a)[round(100000 / s.STEP)]))
    wavelength = 2*np.pi / k
    field = s.focus(a, s.residual(a, b))
    y, x = np.mgrid[-241:242, -241:242]
    outside = (abs(x) > 62) | (abs(y) > 62)
    cases = []
    for mult in (0.75, 1., 1.25):
        smoothed = ndi.gaussian_filter(field, mult*wavelength) * outside
        peak = np.unravel_index(smoothed.argmax(), smoothed.shape)
        for fraction in (0.4, 0.5, 0.6):
            lab, count = ndi.label(smoothed >= fraction * smoothed.max())
            region = lab == lab[peak]
            alternative = smoothed[~region].max()
            cases.append(dict(width_wavelengths=mult, fraction=fraction,
                              centre_mm=[float(250+x[region].mean()), float(250+y[region].mean())],
                              islands=int(count),
                              outside_component_max=float(alternative / smoothed.max())))
    return dict(wave_number_rad_per_mm=k, wavelength_mm=wavelength, variants=cases)


if __name__ == "__main__":
    result = study(ROOT / "environment/assets")
    truth = json.loads((ROOT / "tests/gt.json").read_text())["centre_mm"]
    for row in result["variants"]:
        radius = float(np.linalg.norm(np.subtract(truth, row["centre_mm"])))
        row.update(error_mm=radius, reward=int(radius <= 25))
    print(json.dumps(result, indent=2))
