"""Sensitivity analysis. Use the delivered clips, without training on labels."""

import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import (
    assignment,
    fit,
    initial,
    inputs,
    read_video,
    signed,
    standardize,
    table,
)


def held(x, r, y, reg):
    # Given the inferred correspondence, refit the player model with
    # both intervals from each target solve excluded in turn.
    n = len(y)
    chronological = np.stack([x[abs(k) - 1, :: int(np.sign(k))] for k in signed(y)])
    predictions = []
    for i in range(n // 2):
        mask = np.arange(n) // 2 != i
        a = r[mask].reshape(-1, r.shape[-1])
        b = chronological[mask].reshape(-1, x.shape[-1])
        w = np.linalg.solve(a.T @ a + len(a) * reg * np.eye(a.shape[1]), a.T @ b)
        predictions.append(standardize(r[~mask] @ w, 0.03))
    p = np.concatenate(predictions).reshape(n, -1)
    c = np.stack([x, x[:, ::-1]], 1).reshape(2 * n, -1)
    return p @ c.T / p.shape[1]


def certify(s, y):
    z = assignment(s)
    assert np.array_equal(z, y)
    rows = np.arange(len(y))
    val = s[rows, y].sum()
    deficits = []
    for i, k in enumerate(y):
        q = s.copy()
        q[i, k] = -1e6
        deficits.append(float(val - q[rows, assignment(q)].sum()))
    assert min(deficits) > 1e-6
    return float(val), min(deficits)


def main():
    path = Path(sys.argv[1])
    logs = json.loads((path / "recorder.json").read_text())["logs"]
    signal = read_video(path / "input.mp4", 2 * len(logs))
    x, r = inputs(signal, logs)
    base = initial(x, logs)
    print(len(base), "distinct initialization patterns")
    ref = None
    for reg in [0.12, 0.23, 0.30, 0.50, 0.70]:
        y = fit(x, r, base, reg)
        out = table(logs, signed(y))
        if ref is None:
            ref = out
        assert ref == out
        score, gap = certify(held(x, r, y, reg), y)
        print(
            f"penalty {reg:.2f}   held-out objective {score:.6f}   assignment gap {gap:.6f}",
            flush=True,
        )
    if len(sys.argv) > 2:
        assert ref == json.loads(Path(sys.argv[2]).read_text())


if __name__ == "__main__":
    main()
