from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from scipy.stats import rankdata
import sys, json, itertools

root = Path(sys.argv[1])


def records(root):
    images = []
    for i in range(1, 7):
        stack = [
            np.asarray(Image.open(p).convert("L"))
            for p in sorted(root.glob(f"V{i}_*.webp"))
        ]
        images.append(np.stack(stack[:-1]))
    labels = sorted(p.stem for p in root.glob("*.csv"))
    y = np.stack([np.loadtxt(root / (k + ".csv")) for k in labels])
    return images, labels, y


def likeness(series, y, trim=0, shift=0, rank=True):
    a = []
    for z in series:
        k = len(z)
        dt = 250 * (np.arange(k - trim) - k) + 8000 + shift
        field = np.stack([-y[:, j : j + 250].mean(1) for j in dt])
        v = np.column_stack((field, z[: k - trim]))
        if rank:
            v = rankdata(v, axis=0)
        a.append(np.nan_to_num(np.corrcoef(v.T)[-1, :-1]))
    return np.stack(a)


def assign(a, names):
    i, j = linear_sum_assignment(-a)
    return "".join(names[k] for k in j), float(a[i, j].sum())


def evidence(series, y, rank=True):
    return np.array(
        [
            likeness(series, y, t, h, rank)
            for t, h in itertools.product(range(4), (-175, -100, -25, 0, 50))
        ]
    )


def summarize(q, labels, y):
    value = [a.mean((1, 2)) for a in q]
    mat = evidence(value, y).mean(0)
    link, score = assign(mat, labels)
    print("rank agreement", mat.round(3), "sum", score)
    # The two optical readings are explained by relative frames in derivation.md.
    # Neither event classification supplies an electrical identifier.
    faster = 6
    double = 5
    return {"links": link, "catch": link[faster - 1], "restart": link[double - 1]}


if __name__ == "__main__":
    result = json.dumps(summarize(*records(root)))
    print(result)
    if "--write" in sys.argv:
        (root / "answer.json").write_text(result + "\n")
