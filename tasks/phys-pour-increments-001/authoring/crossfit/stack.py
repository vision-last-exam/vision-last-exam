"""Calibrate a single convex combination on synchronous pairs alone."""

import numpy as np
from scipy.optimize import minimize

import independent
import baseline_vision
import baseline_ridge
import vision
import ridge


def weights(clips, audio):
    """A simultaneous visual and acoustic measurement implies zero change."""
    assert len(clips) == len(audio) == 20
    n = len(audio)
    scale = np.pi * 3.25**2 / 10

    def leave_one_out(optical, spectral):
        y = np.array([optical(v) for v in clips])
        x = (500 / np.array([spectral(w) for w in audio])) ** 2
        errors = []
        for j in range(n):
            use = np.arange(n) != j
            model = np.polyfit(x[use], y[use], 1)
            errors.append((y[j] - np.polyval(model, x[j])) * scale)
        return errors

    dual = []
    for j in range(n):
        use = np.arange(n) != j
        dual.append(
            independent.estimate(
                np.concatenate([clips[use], clips[j : j + 1]]),
                audio[use],
                audio[j : j + 1],
            )[0]
        )
    errors = np.column_stack(
        [
            leave_one_out(baseline_vision.estimate, baseline_ridge.ridge),
            leave_one_out(vision.estimate, ridge.ridge),
            dual,
        ]
    )
    result = minimize(
        lambda w: np.mean((errors @ w) ** 2),
        np.full(3, 1 / 3),
        method="SLSQP",
        bounds=[(0, 1)] * 3,
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
        tol=1e-10,
    )
    if not result.success:
        raise RuntimeError(result.message)
    return result.x
