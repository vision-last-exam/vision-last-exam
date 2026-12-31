"""Recompute alternative optical readings without modifying the verifier."""

import json
from pathlib import Path
from math import pi
from statistics import median

A = Path(__file__).resolve().parent


def read(name):
    return json.loads((A / name).read_text())


def main():
    data = read("readouts.json")
    ids = sorted(data)
    ref = [data[q]["independent_ml"] for q in ids]
    delta = [
        median((a - b) * pi * 3.25**2 / 10 for a, b in data[q]["rows"]) for q in ids
    ]
    tube = read("tube_estimator.json")["items"]
    predictions = {
        "oracle": [tube[q]["predicted_ml"] for q in ids],
        "centroid": read("audit.json")["prediction_ml"],
    }
    for trial in read("blind/runs.json")["trials"]:
        report = read(f"blind/{trial}/report.json")
        if report["valid_format"]:
            predictions[trial] = [report["items"][q]["predicted_ml"] for q in ids]
    for method, truth in [("coarse check", ref), ("median change", delta)]:
        for name, values in predictions.items():
            errors = [abs(a - b) for a, b in zip(values, truth, strict=True)]
            print(
                method,
                name,
                sum(d <= 18 for d in errors),
                round(max(errors), 3),
                f"q{errors.index(max(errors)):02d}",
            )


if __name__ == "__main__":
    main()
