"""Sensitivity to view interpretation, timing, scale, averaging and flow window."""

from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import pick, order, measure, read, motion


def audit(root):
    q, g, x = read(root)
    gt = "IFHBGDACKEJL"
    for w in [19, 15, 23, 27]:
        v = motion(x, w)
        for freegain in [True, False]:
            print("window", w, "variable gain", freegain, flush=True)
            for mode in ("both", "parallel", "transverse", "none"):
                z = measure(q, g, v, 8, 4, mode, freegain)
                ((a, p), j), (b, r) = pick(z)
                print(
                    mode,
                    "common",
                    158 + 4 * j,
                    round(a, 5),
                    p,
                    "independent",
                    round(b, 5),
                    r,
                )
                if mode == "both" and w == 19 and freegain:
                    alt = []
                    for i, c in enumerate(r):
                        k = ord(c) - 65
                        cost = z.min(1)
                        cost[i, k] = 1e6
                        alt.append(order(cost))
                        print(
                            i + 1,
                            c,
                            "plan midpoint",
                            158 + 4 * int(np.argmin(z[i, :, k])),
                            "rms",
                            round(np.min(z[i, :, k]), 5),
                        )
                    print("runner-up", min(alt))
            hits = np.zeros(2, dtype=int)
            for band in [3, 8, 13, 22]:
                for smooth in [1, 4, 9, 15]:
                    m = measure(q, g, v, band, smooth, "both", freegain)
                    ((a, p), j), (b, r) = pick(m)
                    hits += np.array([p == gt, r == gt])
            print(
                "16 central band and smoothing settings, exact (common / independent)",
                *hits,
            )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    audit(root)
    from infer import geometry, finalscore, orient, linear_sum_assignment
    import numpy as np

    q, g, x = read(root)
    z = measure(q, g, motion(x))
    _, (error, labels) = pick(z)
    a, h = geometry(root)
    for sc in [0.46, 0.47, 0.48, 0.49, 0.50, 0.51, 0.52, 0.53, 0.54]:
        r = finalscore(a, h, sc)
        scores = r[:, :, 0]
        _, col = linear_sum_assignment(-scores)
        print("geometry", sc, col + 1, orient(labels, col), flush=True)
        if sc == 0.50:
            for ii, m in enumerate(scores):
                u = np.argsort(-m)[:2]
                print("peak", ii + 1, u + 1, m[u].round(4), r[ii, u[0], 1:])
    for m in [1, 2, 3]:
        s = finalscore(a, h, 0.50, m)[:, :, 0]
        print("variant", m, linear_sum_assignment(-s)[1] + 1, flush=True)
