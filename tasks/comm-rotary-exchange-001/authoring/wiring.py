"""Audit the row-order inference by independent combinatorial optimization."""

import sys
from pathlib import Path
import numpy as np
from scipy.optimize import LinearConstraint, Bounds, milp
from scipy.sparse.csgraph import connected_components

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import recover as r  # noqa: E402


# Close the path with a dummy vertex. Require degree two at every vertex.
# Whenever the relaxation returns disconnected cycles, require at least
# two edges across each new cut. Re-solve to optimality.
def certify(K):
    n = len(K) + 1
    i, j = np.triu_indices(n, 1)
    e = np.eye(n)
    c = -np.pad(K, ((0, 1), (0, 1)))[i, j]
    constraints = [LinearConstraint((e[i] + e[j]).T, 2, 2)]

    def solve():
        while True:
            res = milp(
                c,
                integrality=1,
                bounds=Bounds(0, 1),
                constraints=constraints,
                options={"mip_rel_gap": 0.0},
            )
            assert res.success and res.mip_gap < 1e-8
            matrix = np.zeros((n, n))
            matrix[i, j] = mask = res.x > 0.5
            count, labels = connected_components(matrix, directed=False)
            if count == 1:
                return mask, -res.fun
            for g in range(count):
                cut = (labels[i] == g) ^ (labels[j] == g)
                constraints.append(LinearConstraint(cut, 2, np.inf))

    mask, best = solve()
    constraints.append(LinearConstraint(mask, -np.inf, n - 1))
    _, second = solve()
    return best, second


X, Y, W = r.observe(root / "environment/assets/dial.mkv")
ixs = r.blocks(X)
power = np.mean(X[:, :, 0] ** 2, 1)
loud = np.argsort(power)[-len(X) // 3 :]
order = r.infer_order(X, Y)
for ridge in [0.002, 0.003, 0.004]:
    C = r.process(Y, ixs + [loud], ridge)
    K = C[:-1].mean(0) - 0.8 * C[-1]
    best, second = certify(K)
    score = K[order[1:], order[:-1]].sum()
    print("Ridge, path score, optimum, runner-up", ridge, score, best, second)
    assert abs(score - best) < 1e-7 and best - second > 1e-6
a, u, v = r.design(X, Y, W)
ids = (ixs[0][:, None] * 16 + np.arange(16)).ravel()
for p in [order, order[::-1], np.arange(25)]:
    print("First interval pilot residual", r.align(a[ids], u[ids], v[ids], p.argsort(), True)[0])

# The path objective cannot distinguish reversal. Use the full
# calibration budget on both directions to check the pilot decision.
losses = sorted(r.align(a[ids], u[ids], v[ids], p.argsort())[0] for p in (order, order[::-1]))
print("Full fits in opposite directions", losses)
assert losses[0] < 0.1 < losses[1]
