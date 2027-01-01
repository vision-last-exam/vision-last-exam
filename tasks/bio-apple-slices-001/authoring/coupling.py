"""Release the inventory constraint between fruits, retaining it within each fruit."""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.optimize import Bounds, LinearConstraint, milp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import solver as s


def separately(distance):
    choices, gaps, left, right = s.candidates(distance)
    out = {}
    for fruit in range(6):
        ids = np.flatnonzero(gaps // 3 == fruit)
        m = len(ids)
        rows = np.r_[gaps[ids] % 3, left[ids]+3, right[ids]+3]
        matrix = coo_matrix((np.ones(3*m), (rows, np.tile(np.arange(m), 3))),
                            shape=(39, m)).tocsc()
        rules = [LinearConstraint(matrix, np.r_[np.ones(3), np.zeros(36)], 1)]
        fit = milp(choices[:, ids].min(axis=0), bounds=Bounds(0, 1),
                   integrality=np.ones(m), constraints=rules, options={"mip_rel_gap": 1e-9})
        assert fit.success
        for k in ids[fit.x > .5]:
            u, v = divmod(int(choices[:, k].argmin()), 4)
            out[s.offset(s.GAPS[gaps[k]], 1)] = [s.LOOSE[left[k]], u]
            out[s.offset(s.GAPS[gaps[k]], 2)] = [s.LOOSE[right[k]], v]
    return out


if __name__ == "__main__":
    c, g = s.channels(s.read_images(ROOT / "environment" / "assets"))
    d = (c+g)/2
    single, joint = separately(d), s.optimize(d)
    gt = json.loads((ROOT/"tests"/"gt.json").read_text())
    result = {}
    # Additive image terms cancel exactly in a complete assignment.
    # These variants test whether a few easy matches dominate the relaxed fit.
    runs = [("per_fruit", single), ("all_fruits", joint)]
    for name, offsets in (("mean", d.mean((1, 2))), ("best_rotation_mean", d.min(2).mean(1)),
                          ("best_rotation_median", np.median(d.min(2), axis=1))):
        runs.append(("per_fruit_" + name, separately(d-offsets[:, None, None]-offsets[None, :, None])))
    for label, answer in runs:
        counts = Counter(v[0] for v in answer.values())
        result[label] = dict(correct=sum(answer[k]==gt[k] for k in gt), unique=len(counts),
                             collisions={k:v for k,v in counts.items() if v>1}, assignment=answer)
    print(json.dumps(result, indent=2))
