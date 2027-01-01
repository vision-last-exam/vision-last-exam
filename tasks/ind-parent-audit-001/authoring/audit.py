"""Test all cells of the central square. Read the full map only for reporting."""

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import load, predict, np, as_mask
from scipy.ndimage import gaussian_filter

root = Path(sys.argv[1])
f = root.parent / "gt.json"
if not f.exists():
    f = root.parents[1] / "tests/gt.json"
full = np.array([list(row) for row in json.loads(f.read_text())["mask"]]) == "1"


def audit(name, mask):
    query = mask[55:294, 55:294]
    size = int(query.sum())
    common = int((query & full).sum())
    dice = 2 * common / (size + full.sum())
    print(
        name,
        "positive",
        size,
        "intersection",
        common,
        "dice",
        round(dice, 6),
        flush=True,
    )


def field(data, edge, thermal):
    p, v, l, k, e, o = data
    return p, v, l, k, e * edge, thermal * o


if __name__ == "__main__":
    base = load(root, 38, True)
    q = predict(base)
    audit("nominal", q)
    audit("nearest", predict(base, 0))
    audit("samples_only", q & base[3])
    audit("all", np.ones_like(q, bool))
    for weight in (50, 100, 400, 1000):
        audit("contrast_" + str(weight), predict(base, weight))
    for w in (0, 0.16, 0.40):
        audit("etch_" + str(w), predict(base, relief=w))
    audit("relief_only", predict(field(base, 0, 1), relief=1))
    # Even an oracle threshold on quality is a weak alternative.
    for name, M in zip(("quality", "thermal"), base[-2:]):
        A = M[55:294, 55:294]
        best = max(
            2 * ((A > v) & full).sum() / ((A > v).sum() + full.sum())
            for v in np.linspace(0, 1, 200)
        )
        print(name, "best single threshold", round(best, 6), flush=True)
    for s in (0, 30, 46):
        b = load(root, s, True)
        audit("registration_" + str(s), predict(b))
    # Measure the effect away from the actual surveyed sites.
    subset = ~base[3][55:294, 55:294]
    pred = q[55:294, 55:294][subset]
    H = full[subset]
    print(
        "unobserved",
        len(pred),
        "dice",
        2 * (H & pred).sum() / (H.sum() + pred.sum()),
        flush=True,
    )
