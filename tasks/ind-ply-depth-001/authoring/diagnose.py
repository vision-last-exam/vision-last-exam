"""Run on the public scans. Optional argument is a directory made by rebuild.py."""
import json
import sys
from pathlib import Path

import numpy as np

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "solution"))
from compute import ranked, scans, wavenumber_ratio

PUBLIC = TASK / "environment" / "assets"


def row(z):
    return {"A_to_D": np.asarray(z).round(6).tolist(), "order": "".join(ranked(z))}


def diagnose(aux=None):
    v = scans(PUBLIC)
    r, c = np.indices((47, 47))
    distance = np.hypot(r - 23, c - 23.5)
    answer = dict(primary=row(wavenumber_ratio(v)))
    names = ["velocity", "temporal_diff", "vertical_gradient", "horizontal_gradient"]
    signals = [v, np.diff(v, axis=1), np.gradient(v, axis=2), np.gradient(v, axis=3)]
    results = []
    for name, seq in zip(names, signals):
        for radius in (3, 5, 10, 50):
            z = abs(seq[:, :, distance < radius])
            for label, val in [
                ("peak", z.max((1, 2))),
                ("median", np.median(z, (1, 2))),
                ("mean", z.mean((1, 2))),
                ("rms", np.sqrt((z**2).mean((1, 2)))),
                ("p95", np.quantile(z, .95, axis=(1, 2))),
            ]:
                results.append({"signal": name, "r_pixels": radius, "summary": label,
                                "order_descending": "".join(ranked(val))})
    answer["simple_ordering"] = results
    answer["file_size_ascending"] = "".join(
        f.stem for f in sorted(PUBLIC.glob("*.png"), key=lambda f: f.stat().st_size))
    answer["khz"] = {f"{b}-{b+10}": row(wavenumber_ratio(v, b, b + 10)) for b in range(10, 131, 10)}
    answer["full_drive_band"] = row(wavenumber_ratio(v, 5, 251))
    answer["early_late"] = [row(wavenumber_ratio(a * np.hanning(a.shape[1])[None, :, None, None]))
                             for a in np.split(v, 2, axis=1)]
    answer["geometry"] = [dict(radius_px=r, annulus=list(ref), **row(wavenumber_ratio(v, radius=r, ref=ref)))
                          for r in (4, 5, 6) for ref in ((8, 13), (9, 14), (10, 15))]
    if aux is not None:
        answer["other_acquisitions"] = {}
        for nominal in (50, 100):
            with np.load(Path(aux) / f"{nominal}kHz.npz") as q:
                val = wavenumber_ratio(q["v"], nominal * .5, nominal * 1.5, dt=float(q["dt"]))
                answer["other_acquisitions"][f"{nominal}kHz"] = row(val)
    return answer


if __name__ == "__main__":
    print(json.dumps(diagnose(*sys.argv[1:]), indent=2))
