"""Optimum path versus alternatives with a physically different hinge state."""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from recover import DEG, density, fit_path, get_inputs


def prefix(scores):
    s = np.arange(-22, 23)
    grid = np.arange(len(DEG))[:, None] + s
    penalty = np.where(
        (grid >= 0) & (grid < len(DEG)), 0.001 * s**2 + 0.045 * abs(s), np.inf
    )
    idx = grid.clip(0, len(DEG) - 1)
    result = [scores[0]]
    for row in scores[1:]:
        result.append(row + np.max(result[-1][idx] - penalty, 1))
    return np.asarray(result)


def analyze(key, take, rig, root):
    S = density(rig, get_inputs(root, key, take))
    rows = []
    for k in [0, 1]:
        e = S[:, k]
        path = fit_path(e, smooth=0)
        conditional = prefix(e) + prefix(e[::-1])[::-1] - e
        best = conditional.max(1)
        assert np.ptp(best) < 1e-7
        assert (
            np.max(
                abs(conditional[np.arange(len(e)), (path - DEG[0]).astype(int)] - best)
            )
            < 1e-7
        )
        far = abs(DEG[None, :] - path[:, None]) >= 20
        alternative = np.where(far, conditional, -np.inf).max(axis=1)
        diff = best - alternative
        for f in take["query_frames"]:
            rows.append(
                [
                    key,
                    "clear" if k == 0 else "black",
                    f,
                    float(diff[f]),
                    float(diff[f - 2 : f + 3].min()),
                ]
            )
    return rows


if __name__ == "__main__":
    assets = ROOT / "environment/assets"
    rig = json.loads((assets / "rig.json").read_text())
    takes = json.loads((assets / "takes.json").read_text())
    out = [
        row for key, take in takes.items() for row in analyze(key, take, rig, assets)
    ]
    print(
        json.dumps(
            {
                "checkpoints_x_channels": len(out),
                "angular_separation_deg": 20,
                "min_center_gap": min(row[3] for row in out),
                "median_center_gap": float(np.median([row[3] for row in out])),
                "min_gap_in_scored_windows": min(row[4] for row in out),
                "smallest_ten_center_gaps": sorted(out, key=lambda r: r[3])[:10],
            },
            indent=2,
        )
    )
