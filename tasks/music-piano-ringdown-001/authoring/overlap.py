"""Bound the effect of flat-field rounding on each repeat's subpixel shift."""

import json
from pathlib import Path
import sys
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import decode as d  # noqa: E402
import register  # noqa: E402


def analyze():
    raw, _ = d.scans(root / "environment/assets")
    screens, xy = register.estimate(raw)
    y = raw.ravel() / 4095
    # Relax a common shift to ANY common 3x3 convolution, with a DC term.
    basis = register.components(screens).reshape(9, 16, -1)
    common = np.column_stack([basis.sum(1).T, np.ones(len(y))])
    resid = common @ np.linalg.lstsq(common, y, rcond=None)[0] - y
    # Relax independent registration to arbitrary signed weights per
    # repeat and neighbor. In this larger class, the horizontal and
    # vertical first moments recover dx and dy for each physical shift.
    M = basis.reshape(144, -1).T
    L = np.array([[0, 0, 0, -1, 1, -1, 1, -1, 1], [0, -1, 1, 0, 0, -1, -1, 1, 1]])
    moments = np.kron(L, np.eye(16))
    R = moments @ np.linalg.pinv(M)
    residual = np.max(abs(R @ M - moments))
    norms = np.linalg.norm(R, ord=1, axis=1)
    one = norms / (2 * 4095)
    est = (R @ y).reshape(2, 16).T
    return dict(
        shared_kernel_rmse_levels=float(np.sqrt(np.mean(resid**2)) * 4095),
        shared_kernel_rank=int(np.linalg.matrix_rank(common)),
        separate_weights_rank=int(np.linalg.matrix_rank(M)),
        moment_reconstruction_max_error=float(residual),
        largest_shift_difference_from_fit=float(np.max(np.abs(est - xy))),
        max_shift_interval_width_pitch=float(2 * one.max() + 2 * 16 * residual),
        maximum_flat_residual_levels=float(
            abs(register.transmit(screens, xy).sum(0) * 4095 - raw).max()
        ),
    )


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
