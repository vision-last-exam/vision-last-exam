"""Reconstruct panel pairs and orientation from the supplied pixels alone.
Design-time check: the crop geometry was selected using related descriptors.
Neither the site labels nor any survey measurements enter this calculation.
"""

import importlib.util
import json
from pathlib import Path
import numpy as np

base = Path(__file__).resolve().parent
root = base.parents[1]
spec = importlib.util.spec_from_file_location("oracle", base / "panel_costs.py")
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
solve = oracle.solve


def run():
    far, near, costs = oracle.build(root / "environment/assets")
    matrix = costs.mean(axis=0)
    t, orientation = solve(matrix)
    ind = matrix.min(axis=0).argmin(1)
    y = np.arange(len(far))
    best = matrix[orientation, y, t].sum()
    next_cost = []
    margins = []
    for i, j in zip(y, t):
        altered = matrix.copy()
        altered[:, i, j] = np.inf
        alt, sign = solve(altered)
        next_cost.append(altered[sign, y, alt].sum() - best)
        margins.append(matrix[1 - orientation[i], i, j] - matrix[orientation[i], i, j])
    predicted = {k: (near[t[i]], bool(orientation[i])) for i, k in enumerate(far)}
    # Only the evaluation below opens the answer-bearing file.
    truth = json.loads((base / "records.json").read_bytes())

    def compare(u, v):
        ids = np.array([near[j] == truth[k]["near"] for j, k in zip(u, far)])
        flips = np.array([bool(bit) == truth[k]["flip"] for bit, k in zip(v, far)])
        return int(ids.sum()), int((ids & flips).sum())

    print("Independent / paired and oriented", compare(ind, matrix.argmin(0)[y, ind]))
    print("Individual settings", [compare(*solve(c)) for c in costs])
    print("Combined", compare(t, orientation))
    print("Cost increase to best other pairing", float(min(next_cost)))
    print("Cost increase to best other orientation", float(min(margins)))
    assert (
        compare(t, orientation) == (49, 49) and min(next_cost) > 0 and min(margins) > 0
    )
    return predicted


if __name__ == "__main__":
    run()
