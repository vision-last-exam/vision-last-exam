"""Check the competing far cuts for a given near tag, conditional on its receipt.
Pass a tag as argv[1]. No paint, answer key, pilot file or private match table is loaded.
"""

import runpy, sys, csv, json, itertools
import numpy as np, cv2 as cv
from pathlib import Path
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

t = Path(__file__).resolve().parents[1]
sol = runpy.run_path(str(t / "solution/solve.py"))
pair, segment = sol["pair"], sol["segment"]


def compare(A, B, i, jjs, count=7, sd=240, rho=0.08, taper=85):
    idx = np.argsort(cdist(A[[i], :2], A[:, :2])[0])[: count + 1]
    f = A[idx]
    L, aa, bb, r, g = pair(f, B)
    slope = np.median(np.vstack([A, B])[:, 4:6], axis=0)
    dn = cdist(f[:, 4:6], B[:, 4:6])
    dxy = (B[None, :, :2] - f[:, None, :2]) * 4
    z = B[:, 2] - f[:, 2, None]
    var = np.linalg.norm(dxy + slope * z[:, :, None], axis=2)
    C = (dn / rho) ** 2 + (r / taper) ** 2 + (var / sd) ** 2
    vals = []
    for j in jjs:
        # forced first pair. penalise transverse intersections at depths shared with the chosen log
        H = np.zeros_like(C)
        for t in [0.05, 0.25, 0.50, 0.75, 0.95]:
            y = (1 - t) * A[i, 2] + t * B[j, 2]
            f1 = (y - f[:, 2, None]) / z
            xy = f[:, None, :2] * 4 + f1[:, :, None] * dxy
            rr = f[:, 3, None] * (1 - f1) + f1 * B[:, 3]
            D = np.linalg.norm(xy - xy[0, j], axis=2)
            H = np.maximum(
                H, np.where((f1 >= 0) & (f1 <= 1), 4 * (rr + rr[0, j]) - D, 0)
            )
        W = C + (H / 55) ** 2
        W[:, j] = 1e6
        W[0, :] = 1e6
        W[0, j] = C[0, j]
        W = np.column_stack([W, np.full((len(W), len(W)), 15.0)])
        W[0, len(B) :] = 1e6
        ids = linear_sum_assignment(W)[1]
        vals.append((W[np.arange(len(W)), ids].sum(), idx, ids))
    return vals


def test(t, tag):
    folder = t / "environment/assets"
    with (folder / "tags.csv").open() as f:
        tags = {k: (int(x), int(y)) for k, x, y in list(csv.reader(f))[1:]}
    near, far = [cv.imread(str(folder / (k + ".png")), -1) for k in ["near", "far"]]
    out = []
    for opt in itertools.product([5, 7, 9], [5, 7], [12, 15]):
        A, B = [segment(z, *opt) for z in [near, far]]
        i = cdist(np.array([tags[tag]]), A[:, :2]).argmin()
        L = pair(A[[i]], B)[0][0]
        J = np.where((L >= 4530) & (L <= 4690))[0]

        def center(x):
            return [int(round(q)) for q in x[:2]]

        for k, sd, rho in itertools.product(
            [3, 6, 10], [180, 240, 320], [0.06, 0.08, 0.12]
        ):
            vals = compare(A, B, i, J, k, sd, rho)
            row = {
                "detector": list(opt),
                "neighbors": k,
                "displacement": sd,
                "normal": rho,
                "candidates": len(J),
            }
            rank = np.argsort([v[0] for v in vals])
            row["best"] = center(B[J[rank[0]]])
            row["gap"] = float(vals[rank[1]][0] - vals[rank[0]][0])
            if opt == (5, 5, 12) and (k, sd, rho) == (6, 240, 0.08):
                row["details"] = [
                    dict(
                        position=center(B[J[j]]),
                        length=float(L[J[j]]),
                        cost=float(vals[j][0]),
                        matches=[
                            (center(A[g]), center(B[h]) if h < len(B) else None)
                            for g, h in zip(*vals[j][1:])
                        ],
                    )
                    for j in rank
                ]
            out.append(row)
    return out


if __name__ == "__main__":
    print(json.dumps(test(t, sys.argv[1]), indent=1))
