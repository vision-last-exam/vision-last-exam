"""Calibrated checks from actual pixels, including every anonymous triplet, all identities and the full chronology."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from certify import BASE, read
from solve import assemble, decode, metrics, reconstruct, solve_scene, views

visibility = json.loads((BASE / "visible.json").read_text())
gt = json.loads((BASE.parent / "tests/gt.json").read_text())
seq = decode(BASE.parent / "environment/assets/traffic.mp4")
acc = []
reg = []
counts = []
for n, (key, points) in enumerate(read()):
    subset = seq[n * 11 : n * 11 + 11]
    calib = [reconstruct(f, k == 0, reg) for k, f in enumerate(subset)]
    answer = solve_scene(subset)
    assert metrics(answer) == gt[key]
    stats = {}
    assemble(calib, answer[0] * 1.22, stats=stats)
    assert stats["found"] == 1
    counts.append(stats["found"])
    print(key, stats, flush=True)
    raw = np.array(points, float)
    center = (raw.max((0, 1)) + raw.min((0, 1))) / 2
    xy = (raw[::4] - center) * 850 / np.ptp(raw, axis=(0, 1)).max() * [1, -1]
    # Find the scene's reference quarter-turn directly by minimizing pointwise mismatch on ID 01.
    turns = min(range(4), key=lambda j: np.sum((views(xy[0])[j] - answer[2][0]) ** 2))
    for t, (src, detected) in enumerate(zip(xy, answer[2])):
        truth = views(src)[turns]
        assert {k for k, p in zip("PABC", detected) if np.isfinite(p).all()} == set(
            visibility[key][t]
        )
        for k, x in enumerate(detected):
            if np.isfinite(x).all():
                diffs = np.linalg.norm(truth - x, axis=1)
                assert diffs.argmin() == k
                acc.append(diffs[k])
print("feasible leaves", counts)
print("fields 48/48. points", len(acc), "max error", max(acc), "median", np.median(acc))
print(
    "max true residual",
    np.max(reg, 0)[0],
    "min alternative residual",
    np.min(reg, 0)[1],
    "minimum assignment gap",
    np.min(reg, 0)[2],
)
