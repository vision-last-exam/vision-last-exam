"""Run at the task root. Use the 'full' argument to recompute the raw proposals."""

from pathlib import Path
import sys, json, itertools, numpy as np

sys.path.insert(0, str(Path("solution").resolve()))
from solve import tree, links, attach

base = Path("environment/assets")
truth = json.loads(Path("tests/gt.json").read_text())["span"]


def err(y):
    return round(float(np.linalg.norm(y - truth)), 3)


def test(L, pen=40, cut=0.012):
    out, used, gap = attach(L, base, pen=pen, cut=cut)
    info = [(k, err(p), round(float(h), 2)) for w, p, k, h, q in out[:3]]
    print(
        "pen,cut,span error,estimated centroid gap",
        pen,
        cut,
        info,
        "core",
        round(float(gap), 2),
        "joins",
        " ".join(k for k, x in used),
        flush=True,
    )


def diagnostic(L):
    for pen in (0, 20, 40, 80, 120):
        q, used = tree(L, pen)
        print(
            "pairwise",
            pen,
            q["A"][1].round(2),
            err(q["A"][1]),
            " ".join(k for k, x in used),
        )
    for cut in (0.001, 0.002, 0.005, 0.008, 0.012, 0.02, 0.04):
        test(L, cut=cut)
    for pen in (0, 20, 80, 120):
        test(L, pen=pen)
    for n in (1, 2, 4, 6):
        limited = [row for i, row in enumerate(L) if i % 8 < n]
        print("number of orientation proposals", n)
        test(limited)
    free = L[:216]
    anchors = [L[216 + 624 * i : 216 + 624 * (i + 1)] for i in range(3)]
    for r in (1, 2):
        for i in itertools.combinations(range(3), r):
            print("spacing", tuple([2.05, 1.9, 2.2][k] for k in i))
            test(free + sum([anchors[k] for k in i], []))


if __name__ == "__main__":
    if "full" in sys.argv:
        L = links(base)
    else:
        L = json.loads(Path("authoring/candidates.json").read_text())
    assert len(L) == 2088
    diagnostic(L)
