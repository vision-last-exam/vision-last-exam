"""Re-evaluate published answers and test transverse flow assumptions."""
import json
import runpy
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
sys.path.insert(0, str(TASK / "solution"))
from compute import read, fit, lumen


def curve(p, gt):
    errors = [np.sqrt(np.mean((np.roll(gt, j)-p)**2)) for j in range(20)]
    j = int(np.argmin(errors))
    rms = errors[j]
    return {"reward": int(2*rms <= gt.std()), "best_shift": j,
            "rmse": float(rms), "mean": float(p.mean()),
            "relative_rmse": float(rms/gt.std()),
            "shape_rmse_after_removing_bias": float(np.std(np.roll(gt, j)-p))}


def analyze(m, r, q):
    h = fit(m, r)
    result = dict(oracle=curve(h, q), threshold_ml_s=float(q.std()/2))
    ablate = {"no_phase_lift": curve(fit(m, r, lift=False), q),
              "first_half": curve(fit(m, r, sections=slice(40)), q),
              "second_half": curve(fit(m, r, sections=slice(40, 80)), q),
              "perfect_mean_only": curve(np.full(20, q.mean()), q)}
    result["ablations"] = ablate
    tests = {}
    for pad in (1, 2, 3):
        for threshold in (90, 115, 140):
            tests[f"{threshold}.{pad}"] = curve(fit(m, r, threshold, pad), q)
    result["moment_variants"] = tests
    # A direct sum, or infer axial flux by dividing by a geometric slope.
    # The latter three are tube-specific physical approximations.
    u = (r.astype("f")/2047.5 - 1)*5
    opts = [u, np.unwrap(u, axis=0, period=10), np.unwrap(u, axis=3, period=10)]
    comparisons = {}
    for t in (80, 115, 150):
        mask = np.stack([lumen(im, t) for im in m])
        for pad, neighbors in ((0, 0), (1, 4), (2, 4), (1, 8), (2, 8)):
            b = mask
            if pad:
                b = np.stack([ndi.binary_dilation(im, iterations=pad, structure=ndi.generate_binary_structure(2, neighbors//4)) for im in mask])
            x = b.sum(1) @ np.arange(64) / b.sum((1, 2))
            for method, v in zip(("raw", "time", "column"), opts):
                s = -np.sum(v*b, (2, 3)) * (0.01*.34375*.375)
                slope = np.gradient(x)
                tangent = np.gradient(ndi.gaussian_filter1d(x, 3))
                predictions = {
                    "direct": s.mean(1),
                    "endpoint": s.sum(1)/(x[-1]-x[0]),
                    "tangent_fit": s @ slope / (slope@slope),
                    "median_ratio": np.median(s/tangent, 1),
                }
                for method2, p in predictions.items():
                    name = f"{method2}:{method}:{t}:{pad}:{neighbors}"
                    comparisons[name] = round(curve(p, q)["rmse"], 6)
    result["controls_rmse"] = comparisons
    return result


def report():
    q = np.array(json.loads((TASK/"tests"/"gt.json").read_text())["flow_ml_s"])
    readout = analyze(*read(TASK/"environment"/"assets"), q)
    grade = runpy.run_path(str(TASK/"tests"/"evaluate.py"))["grade"]
    calib = json.loads((HERE/"calibration.json").read_text())
    raw = calib["unscaled_mean_ml_s"]
    cases = {"published_mean": q, "250_ml_min": q*((250/60)/q.mean()),
             "uncalibrated_scan": q*(raw/q.mean())}
    estimates = {}
    for trial in json.loads((HERE/"runs.json").read_text())["trials"]:
        f = HERE/trial["answer"]
        p = np.array(json.loads(f.read_text())["flow_ml_s"])
        estimates[f.name] = {key: curve(p, ref) for key, ref in cases.items()}
        assert grade(f)[0] == estimates[f.name]["published_mean"]["reward"] == trial["reward"]
    p = np.asarray(calib["transfer"]["estimate_ml_s"])
    readout["transfer"] = curve(p, q)
    readout["trials"] = estimates
    return readout


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
