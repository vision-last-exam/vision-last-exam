"""Check phase-free assignment bounds using fixed PNG-derived geometry."""
import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment as lap

if not __debug__:
    raise RuntimeError("Do not disable certificate assertions")

M, N, T = 22, 180, 11
L = np.arange(M)
R = np.arange(T)
S = 1 << 33


def scores(assets, fit, algo):
    g = fit["geometry"]
    geo = g["traces_per_cm"], g["centre_column"], g["centre_y_cm"], g["radial_bias_cm"]
    straight, rings = algo.load(assets)
    periods = [algo.closure(a, r)[0] for a, r in zip(rings, algo.RADII)]
    delay = algo.estimate_delay(straight, rings)[0]
    assert periods == g["periods"] and delay == g["timing_offset"]
    y, z = algo.features(straight, rings, delay, 50, 350, 5, False)
    turns = np.stack([a[np.rint(algo.ANG*p/N).astype(int)] for a, p in zip(z, periods)])
    edge = algo.neighbours(turns, 0.4)
    k = algo.similarities(y, turns, geo, 7).astype(np.float64)
    q = np.array(g["starting_deg"]) * N / 360
    assert np.array_equal(q, q.astype(int)) and q.min() >= 0 and q.max() < N
    p = np.searchsorted(algo.GRID, fit["y_cm"])
    assert np.array_equal(np.sort(p), L) and np.array_equal(algo.GRID[p], fit["y_cm"])
    a = int(np.flatnonzero(algo.GRID[p] == 285)[0])
    assert a + 1 == fit["line"]
    return k, edge, q.astype(int), p, a


def upper_tables(k):
    """Provide integer assignment bounds for every layer/phase in one batch."""
    shape = k.shape[:-2]
    h = k.reshape(-1, M, M)
    ids = np.arange(len(h))
    perm = np.stack([lap(a, maximize=True)[1] for a in h])
    # For each source column, weight possible moves relative to its current row.
    ordered = h[ids[:, None], np.argsort(perm, axis=1)]
    gains = ordered - ordered[:, L, L][:, :, None]
    prices = np.zeros((len(h), M), dtype=np.int64)
    for _ in range(M):
        t = (gains + prices[:, :, None]).max(1)
        if np.array_equal(t, prices):
            break
        prices = t
    rows = (h - prices[:, None, :]).max(2)
    assert (rows[:, :, None] + prices[:, None, :] >= h).all()
    upper = rows.sum(1) + prices.sum(1)
    witness = h[ids[:, None], L, perm].sum(1)
    assert (upper == witness).all()
    return upper.reshape(shape), perm.reshape(*shape, M)



def verify_case(k, e, coeff, p, q, ban):
    assert coeff.shape == (T, M, M) and coeff.dtype == np.int64
    assert coeff.min() >= -4*S and coeff.max() <= 4*S
    assert k.shape == (T, N, M, M) and e.shape == (T-1, N, N)
    assert np.abs(k).max() < 1 and np.abs(e).max() < 1
    assert np.array_equal(np.sort(p), L) and q.shape == (T,)
    assert (q >= 0).all() and (q < N).all()
    assert ban is None or p[ban[0]] != ban[1]
    # Products by S, a power of two, are exact. Round before multiplying
    # by the number of lines or rings. All later arithmetic is integer.
    den = S*T*M
    delta = T*coeff - coeff.sum(0)
    assert not np.any(delta.sum(0))
    lower = int(np.floor(k[R, q][:, L, p]*S).astype(np.int64).sum())*T
    lower += int(np.floor(e[R[:-1], q[:-1], q[1:]]*S).astype(np.int64).sum())*M*T
    votes = np.ceil(k*S).astype(np.int64)*T
    edges = np.ceil(e*S).astype(np.int64)*M*T
    prices = votes + delta[:, None]
    # A legal matrix entry is bounded by 11*T*S in absolute value,
    # even for the final sum over rings. The forbidden value loses to
    # any legal assignment. Bound all intermediates of the price updates.
    assert 500 > (2*M-1)*11 and 8*M*M*500*T*S < 2**62
    excluded = -500*S*T
    if ban is not None:
        prices[:, :, ban[0], ban[1]] = excluded
    unary, _ = upper_tables(prices)
    # Suffix[r,b] includes the current ring, with its phase fixed at b.
    suffix = unary.copy()
    for r in range(T-2, -1, -1):
        suffix[r] += (edges[r] + suffix[r+1, None, :]).max(1)

    leaves = []
    pruned = 0
    largest_other = -2**62
    best_up = None

    def visit(prefix, bound_so_far):
        nonlocal pruned, largest_other
        r = len(prefix)
        score = suffix[r] + bound_so_far
        if r:
            score = score + edges[r-1, prefix[-1]]
        skip = score < lower
        if skip.any():
            largest_other = max(largest_other, int(score[skip].max()))
            pruned += int(skip.sum()) * N**(T-r-1)
        for x in np.flatnonzero(~skip):
            trail = prefix + [int(x)]
            if r+1 == T:
                leaves.append(trail)
                if len(leaves) > 100000:
                    raise RuntimeError("Dual too loose to check within the search budget")
            else:
                visit(trail, int(score[x]-suffix[r, x]+unary[r, x]))

    visit([], 0)
    assert pruned + len(leaves) == N**T
    for trail in leaves:
        path = np.array(trail)
        pooled = votes[R, path].sum(0)
        adj = int(edges[R[:-1], path[:-1], path[1:]].sum())
        if ban is not None:
            pooled[ban] = excluded
        if np.array_equal(path, q):
            # All permutations different from p omit at least one pair.
            best_up = int(pooled[L, p].sum()) + adj
            rivals = np.tile(pooled, (M, 1, 1))
            rivals[L, L, p] = excluded
            upper = int(upper_tables(rivals)[0].max()) + adj
        else:
            upper = int(upper_tables(pooled[None])[0][0]) + adj
        largest_other = max(largest_other, upper)
    assert best_up is not None and best_up >= lower
    assert largest_other < lower, "A rival remains above the witness lower bound"
    return dict(
        permutation_zero_based=p.tolist(), phase_bins_zero_based=q.tolist(),
        lower_numerator=lower, upper_numerator=best_up,
        lower_mean=lower/den, upper_mean=best_up/den,
        relaxation_upper_mean=int(suffix[0].max())/den,
        pruned_paths=pruned, checked_paths=len(leaves),
        all_other_solutions_upper=largest_other/den,
        all_other_solutions_upper_numerator=largest_other,
    )


def verify(k, e, q, p, a, data):
    reports = []
    for label, ban in (("all", None), ("other", (a, p[a]))):
        report = verify_case(k, e, data[label+"_h"], data[label+"_p"], data[label+"_q"], ban)
        report["line"] = report["permutation_zero_based"].index(int(p[a])) + 1
        reports.append(report)
    first, second = reports
    assert first["line"] == a + 1 and second["line"] != a + 1
    assert first["permutation_zero_based"] == p.tolist()
    assert first["phase_bins_zero_based"] == q.tolist()
    gap = first["lower_numerator"] - second["upper_numerator"]
    assert gap > 0
    return dict(
        scope="Fixed geometry, timing and score tensors. Each of 11 rings chooses one of 180 starting angles.",
        phase_paths=N**T, mean_denominator=S*T*M, optimum=first,
        best_other_line=second, guaranteed_gap_numerator=gap, guaranteed_gap=gap/(S*T*M)
    )


def arguments(generate=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--solver", type=Path,
                        default=Path(__file__).resolve().parents[1]/"solution"/"solve.py")
    if generate:
        parser.add_argument("--fit", type=Path, help="Reuse a solver JSON diagnostic")
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("radar_solver", args.solver)
    algo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(algo)
    return args, algo


def main():
    args, algo = arguments()
    fit = json.loads((args.proof/"fit.json").read_bytes())
    with np.load(args.proof/"phase-dual.npz", allow_pickle=False) as data:
        print(json.dumps(verify(*scores(args.assets, fit, algo), data), indent=2))


if __name__ == "__main__":
    main()
