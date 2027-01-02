"""Compare visible calibration residuals with the error after camera C cuts out."""

import json
import runpy
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
solver = runpy.run_path(str(root / "solution/solve.py"))
sample = solver["sample"]
prefix = np.r_[7:46, 59:90]
target = np.arange(102, 207, 8)


def rms(errors):
    return np.sqrt(np.mean(np.sum(errors**2, axis=1)))


def project(tracks, lag, train, query):
    # Use the same camera model as solve(), allowing a subset of prefix frames.
    a, b, c = tracks

    def inputs(times):
        return np.column_stack([sample(v, times - lag) for v in (a, b)])

    pairs = np.column_stack([inputs(train), sample(c, train)])
    xy = (np.vstack([pairs, solver["posts"]]) - 600) / 500
    x, y = xy[:, :4], xy[:, 4:]
    m = np.c_[np.ones(len(x)), x]
    design = np.c_[np.kron(m, np.eye(2)), -x.repeat(2, axis=0) * y.reshape(-1, 1)]
    coef = np.linalg.lstsq(design, y.ravel(), rcond=None)[0]
    q = (inputs(query) - 600) / 500
    num = np.c_[np.ones(len(q)), q] @ coef[:10].reshape(5, 2)
    return 600 + 500 * num / (1 + q @ coef[10:])[:, None]


def calibration_error(tracks, lag):
    # Only the projection fit is split. Detections, timing and posts are shared.
    errors = []
    c = tracks[2]
    for fold in range(7):
        omit = np.arange(len(prefix)) % 7 == fold
        test = prefix[omit & np.isfinite(c[prefix, 0])]
        errors.extend(project(tracks, lag, prefix[~omit], test) - c[test])
    return rms(np.array(errors))


def main():
    raw, b, c = solver["read_tracks"](root / "environment/assets")
    fill = solver["fill_gap"]
    a = fill(raw, b)
    ta, tb, tc = map(solver["contact"], (a, b, c))
    fitted = tc - (ta + tb) / 2
    variants = [
        ("reference", a, fitted),
        ("uniform bridge", fill(raw, b, project=False), fitted),
        ("linear outer flights", fill(raw, b, order=1), fitted),
        ("straight gap", raw, fitted),
        ("three-frame lag", a, 3.0),
    ]
    truth = np.array(json.loads((root / "tests/gt.json").read_text())["trail"])
    print("Method                  Lag     Prefix RMS   Target RMS (px)")
    for name, path, lag in variants:
        tracks = (path, b, c)
        pred = solver["solve"](tracks, lag)
        assert np.array_equal(pred, np.rint(project(tracks, lag, prefix, target)))
        visible = calibration_error(tracks, lag)
        print(f"{name:22} {lag:5.3f} {visible:12.2f} {rms(pred - truth):12.2f}")


if __name__ == "__main__":
    main()
