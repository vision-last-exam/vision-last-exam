from pathlib import Path
import sys, json
import numpy as np

sys.path.insert(0, str(Path("solution").resolve()))
from solve import tree, model, inside, depthsets, TAGS

base = Path("environment/assets")
L = json.loads(Path("authoring/candidates.json").read_text())
points = {k: model(base, k, 1.4, 1.0)[1][:, :3] for k in TAGS}
D = {i: depthsets(base, i) for i in TAGS}


def overlap(k, h, pose, r=1.0):
    U, u = pose[k]
    V, v = pose[h]
    a = inside(D[k], (points[h] @ V.T + v - u) @ U, r)
    b = inside(D[h], (points[k] @ U.T + u - v) @ V, r)
    return (a + b) / min(len(points[k]), len(points[h])), a, b


def states():
    good = ["LO", "IB", "LH", "MN", "LK", "IN", "JD", "LC", "DN"]
    for tag in ["LB", "HI"]:
        links = []
        for name in good + [tag]:
            m = max(
                [h for h in L if h[2] == name], key=lambda l: l[0] * np.exp(-40 * l[1])
            )
            links.append(m)
        yield tag, links, tree(links)[0]


if __name__ == "__main__":
    for tag, links, pose in states():
        x, y = links[-1][:2]
        print("contact", tag, "fit", x, "adjusted", x * np.exp(-40 * y))
        for margin in [0.75, 1.0, 1.25, 1.5, 2.0]:
            values = []
            for a in "LOHKC":
                for b in "IBNMJD":
                    cf, p, q = overlap(a, b, pose, margin)
                    if p + q:
                        values.append((round(cf, 5), a + b, p, q))
            print(margin, sorted(values, reverse=True)[:5])
