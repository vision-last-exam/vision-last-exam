"""Stress tests. The cohort pairing and source x values are audit-only."""

from infer import observations, candidates, build, fit, snapshots
from pathlib import Path
import json, sys, numpy as np


def audit(root):
    x, ent, ext = observations(root)
    truth = json.loads((root.parent / "gt.json").read_text())["positions"]
    pairs = json.loads((root.parent / "cohort.json").read_text())

    def report(name, res):
        if (
            res is None
            or any(len(r) != len(y) for r, y in zip(res, truth))
            or len(res) != 24
        ):
            print("audit", name, "infeasible")
            return
        err = np.abs(np.hstack([np.array(sorted(a)) - b for a, b in zip(res, truth)]))
        print(
            "audit",
            name,
            len(err),
            round(float(err.mean()), 5),
            round(float(np.sqrt((err**2).mean())), 5),
            round(float(err.max()), 3),
            int((err > 20).sum()),
            flush=True,
        )

    clock = range(13, 313, 13)
    for method, p in [
        ("fifo", list(zip(ent, ext))),
        ("perfect_endpoints", list(pairs.values())),
    ]:
        report(
            method,
            [
                [
                    a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])
                    for a, b in p
                    if a[0] <= t < b[0]
                ]
                for t in clock
            ],
        )
    det = candidates(x)
    report(
        "top_rims",
        [
            [row[0] for row in sorted(det[t], key=lambda row: -row[2])[: len(y)]]
            for t, y in zip(clock, truth)
        ],
    )
    z = build(det, ent, ext, 1.25)
    for method, pars in [
        ("nominal", {}),
        ("low_curve", {"k": 0.8}),
        ("high_curve", {"k": 1.25}),
        ("low_share", {"double": 1.5}),
        ("high_share", {"double": 3}),
        ("no_curve", {"k": 0.0}),
        ("no_rim_score", {"cost": 0.0}),
    ]:
        m = fit(z, **pars)
        report(method, None if m is None else snapshots(m))
    for method, kw in [
        ("loose", {"q": 6}),
        ("tight", {"q": 8}),
        ("r9.75", {"radius": 9.75}),
        ("r10.25", {"radius": 10.25}),
    ]:
        zz = build(candidates(x, **kw), ent, ext, 1.25)
        m = fit(zz)
        report(method, None if m is None else snapshots(m))


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
