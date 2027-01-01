from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import facets, solve, rank
import numpy as np
from PIL import Image


def typology(root, fs, ranking):
    # Width in the reconstructed tangent plane and silhouettes perpendicular to the long axis.
    shapes = {}
    for k, _, h, *_ in fs:
        if k in shapes:
            continue
        z = np.asarray(Image.open(root / f"F{k:03}_z_hi.png"))
        visible = (z > 0).reshape(172, 2, 172).any(1)
        w, l = (np.ptp(np.nonzero(visible), axis=1) + 1) * h
        shapes[k] = (float(w), float(l))

    def eligible(scut=12.0):
        groups = [[], []]
        for score, row in ranking:
            i, j = row[-2:]
            u, v = row[:2]
            if fs[i][1][0] != "x" or fs[j][1][0] != "x":
                continue
            w = max(shapes[u][0], shapes[v][0])
            length = shapes[u][1] + shapes[v][1]
            if length < 2 * w:
                continue
            groups[int(w < scut)].append((score, (u, v), w))
        pairs = []
        for s, p, w in groups[0][:5]:
            for t, q, z in groups[1][:5]:
                if set(p) & set(q):
                    continue
                pairs.append((float(s + t), sorted([p, q]), [w, z]))
        return sorted(pairs, reverse=True)

    return eligible


root = Path(sys.argv[1])
for steps in (2.0, 1.5, 3.0, 4.0):
    A = facets(root, eps=steps * np.sqrt(2) / 255)
    A = [f for f in A if f[1].startswith("x")]
    data = solve(A)
    picked, ranking = rank(data, A)
    filt = typology(root, A, ranking)
    print(steps, len(A), len(data), picked, flush=True)
    for w in (9, 10, 11, 12, 13):
        print(w, [(round(s, 2), p) for s, p, q in filt(w)[:2]])
