"""Audit seam ambiguity, ray subsampling and the calibration-only baselines."""

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import recover

warnings.filterwarnings("ignore", message="Mean of empty slice")
ws = root / "environment/assets"
gt = json.loads((root / "tests/gt.json").read_text())
true = np.array(gt["volumes"]) - 1
assert true[0, 6, 0] == 41
raw = np.stack(
    [np.asarray(Image.open(ws / f"s{i:03}.png"), float) for i in range(1, 221)]
)
raw[raw == 0] = np.nan
raw = (raw - 128) / 2
print("Distinct PNG sizes", len({p.stat().st_size for p in ws.glob("*.png")}))
target = np.roll(true, -1, axis=2).flatten()[np.argsort(true.flatten())]
for width in [1, 3, 5]:
    s = recover.close(raw, len(raw), width)
    rows, assigned = recover.linear_sum_assignment(-s)
    ranks = np.argsort(np.argsort(-s, axis=1), axis=1)[rows, target]
    print(
        "Support",
        width,
        "greedy",
        sum(s.argmax(1) == target),
        "global",
        sum(assigned == target),
        "worst rank",
        ranks.max() + 1,
    )
    assert np.all(assigned == target)
profiles = np.array(json.loads((ws / "flights.json").read_text()))
print(
    "No-pixel flight hits (first, ensemble centre, highest mean speed)",
    [
        q == gt["flight"] - 1
        for q in (
            0,
            int(np.linalg.norm(profiles - profiles.mean(0), axis=(1, 2)).argmin()),
            int(np.linalg.norm(profiles, axis=2).mean(1).argmax()),
        )
    ],
)
for stride in (1, 2, 3):
    answer = recover.reconstruct(ws, stride=stride)
    print(
        "Wind fit stride",
        stride,
        "sectors",
        int(np.sum(np.asarray(answer["volumes"]) - 1 == true)),
        "of 220",
        "flight",
        answer["flight"] == gt["flight"],
    )
    assert answer == gt
