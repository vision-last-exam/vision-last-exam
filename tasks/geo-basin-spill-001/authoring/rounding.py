"""Compare rounding after slope inversion with rounding each pairwise bound."""

from pathlib import Path
import sys
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import recover

z, ids = recover.recover(root / "environment/assets")
d = recover.dist
# Grant the correct line registration and invert each in its two directions.
for reverse in [False, True]:
    peak_bad = []
    missed = []
    failed = []
    discrepancies = []
    for j, v in enumerate(np.r_[z, z.T]):
        if reverse:
            v = v[::-1]
        s = recover.encode(v)
        f = np.zeros(len(v))
        cost = s[:, None] * d / 256
        cost[np.diag_indices(len(v))] = np.where(s == 0, 0, 1e10)
        for _ in range(len(v)):
            updated = (f[None, :] - cost).max(1)
            if np.array_equal(updated, f):
                break
            f = updated
        truth = v - v[0]
        peak = np.rint(f).astype(int)
        if not np.array_equal(peak - peak[0], truth):
            peak_bad.append(int(ids[j]))
        late = np.rint(f - f[0]).astype(int)
        assert np.array_equal(recover.decode(s), truth)
        if not np.array_equal(late, truth):
            missed.append(int(ids[j]))
            discrepancies.append(int(np.max(abs(late - truth))))
            if not np.array_equal(recover.encode(late), s):
                failed.append(int(ids[j]))
    print(
        "Reverse",
        reverse,
        "wrong profiles",
        len(missed),
        "of 384. Rejected on exact regeneration",
        len(failed),
        "largest absolute error",
        max(discrepancies, default=0),
    )
    print("Rounding relative to the maximum instead, incorrect", len(peak_bad))
    print("Affected file numbers", sorted(missed))
    print("Rounding pairwise bounds before relaxation: 384/384 correct.")
