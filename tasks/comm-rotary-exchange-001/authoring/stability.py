"""Replay the decoded file forward and backward, then add independent displacement noise."""

from pathlib import Path
import sys
import json
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import recover as r  # noqa: E402

key = json.loads((root / "tests/gt.json").read_bytes())["strokes"]
X, Y, W = r.observe(root / "environment/assets/dial.mkv")
q, amp, h, m, perm = r.recover(X, Y, W)
assert r.words(q) == key
a, u, v = r.design(X, Y, W)


def reverse(t):
    return t.reshape(360, 16, *t.shape[1:])[::-1].reshape(t.shape)


back, margin = r.sweep(reverse(a), reverse(u), reverse(v), q[-1], amp, h, perm)
assert np.array_equal(q, back[::-1])
print("Reverse minimum ratio", margin.min(), flush=True)
for i in [0, 1]:
    rng = np.random.default_rng(i)
    # Perturb the measured displacements before taking third differences.
    offsets = rng.normal(0, 0.003, (len(Y), 400))
    perturbed = Y + r.hp(offsets)
    p, _, _, mr, wiring = r.recover(X, perturbed, W)
    print("Perturbed", i, r.words(p) == key, mr.min(), flush=True)
    assert r.words(p) == key and np.array_equal(perm, wiring)
