"""Find phase and assignment certificates. Only the survey PNGs are read."""
import json
import time

import numpy as np
from scipy.optimize import linear_sum_assignment as lap

from check import M, T, L, R, S, arguments, scores, verify


def search(k, edge, start, forbidden, algo, rounds=65):
    """Dualize agreement of each ring's permutation with the others."""
    v = k.copy()
    shift = k[R, start]
    h = 0.5*(shift.mean(0) - shift)
    if forbidden is not None:
        v[:, :, forbidden[0], forbidden[1]] = -np.inf
    # This fit is just a witness. Its global status is checked separately.
    _, q, p = algo.orient(v, edge, start)
    value, q = algo.path(v[:, :, L, p].sum(2), M*edge)
    best = np.inf
    z = np.eye(M)
    for _ in range(rounds):
        mat = (v + h[:, None]).reshape(-1, M, M)
        matches = np.stack([lap(m, maximize=True)[1] for m in mat])
        raw = mat[np.arange(len(mat))[:, None], L, matches].sum(1)
        bound, phases = algo.path(raw.reshape(T, -1), M*edge)
        if bound < best:
            best = bound
            coef = np.rint(h*S).astype(np.int64)
        chosen = matches.reshape(T, -1, M)[R, phases]
        gradient = z[chosen]
        gradient -= gradient.mean(0)
        norm = (gradient*gradient).sum()
        if norm == 0 or bound <= value + 1e-10:
            break
        h -= gradient * ((bound - value + 0.0005)/norm)
    return coef, np.asarray(p), np.asarray(q)


def main():
    args, algo = arguments(generate=True)
    t0 = time.perf_counter()
    fit = (json.loads(args.fit.read_bytes()) if args.fit else algo.solve(args.assets))
    t1 = time.perf_counter()
    args.proof.mkdir(exist_ok=True, parents=True)
    (args.proof / "fit.json").write_text(json.dumps(fit, indent=2)+"\n", encoding="utf8")
    k, e, q, p, a = scores(args.assets, fit, algo)
    data = {}
    for key, ban in (("all", None), ("other", (a, p[a]))):
        h, pp, qq = search(k, e, q, ban, algo)
        data[key + "_h"] = h
        data[key + "_p"] = pp
        data[key + "_q"] = qq
    np.savez_compressed(args.proof / "phase-dual.npz", **data)
    report = verify(k, e, q, p, a, data)
    print(json.dumps(report, indent=2))
    (args.proof / "phase-report.json").write_text(
        json.dumps(report, indent=2)+"\n", encoding="utf8")
    print("Fit seconds", round(t1-t0, 3), "certificate seconds", round(time.perf_counter()-t1, 3))


if __name__ == "__main__":
    main()
