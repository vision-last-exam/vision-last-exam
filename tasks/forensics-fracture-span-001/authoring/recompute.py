"""Run from the task root with the extracted KJ directory as argument."""

from pathlib import Path
import sys, json, itertools
import numpy as np, cv2 as cv

from scipy.spatial.distance import cdist

m = json.loads(Path("authoring/map.json").read_text())


def scan(f):
    h, b = f.read_bytes().split(b"end_header\n", 1)
    n = int(h.split(b"element vertex ")[1].splitlines()[0])
    dat = np.frombuffer(b, dtype=[("p", "3f4"), ("c", "3u1")], count=n)
    return dat["p"].astype(float)


def depth(p, k=2, n=480, step=0.5):
    q = (p.astype(float) - 0.5 * (p.min(0).astype(float) + p.max(0))) / step + (
        n - 1
    ) / 2
    x, y = np.rint(q[:, [(k + 1) % 3, (k + 2) % 3]]).astype(int).T
    z = np.rint((q[:, k] - (n - 1) / 2) * step * 200 + 32768).astype(np.uint16)
    front = np.full((n, n), 65535, np.uint16)
    back = np.zeros((n, n), np.uint16)
    np.minimum.at(front, (y, x), z)
    np.maximum.at(back, (y, x), z)
    front[front == 65535] = 0
    return front, back


root = Path(sys.argv[1])
keys = sorted(m)
pts = {i: scan(root / m[i]) for i in keys}


def basis(p):
    _, m = np.linalg.eigh(np.cov(p.T))
    v = m[:, ::-1].T.copy()
    skew = (((p - p.mean(0)) @ v.T) ** 3).sum(0)
    v[skew < 0] *= -1
    if np.linalg.det(v) < 0:
        v[2] *= -1
    return v


def midpoint(a):
    return 0.5 * (a.min(0) + a.max(0))


rot = {k: basis(p) for k, p in pts.items()}
marks = {k: rot[k].T @ midpoint(p @ rot[k].T) for k, p in pts.items()}
for a, k in itertools.product(keys, range(3)):
    for side, img in zip(["lo", "hi"], depth(pts[a] @ rot[a].T, k)):
        path = Path("environment/assets") / f"{a}_{'xyz'[k]}_{side}.png"
        assert np.array_equal(cv.imread(str(path), cv.IMREAD_UNCHANGED), img)
print("All 90 depth maps match the original vertices in their own frames.")
centres = np.stack([pts[k].mean(0) for k in keys])
ij = np.unravel_index(cdist(centres, centres).argmax(), (15, 15))
assert set(keys[i] for i in ij) == {"M", "A"}
target = rot["M"] @ (marks["A"] - marks["M"])
print("Vector between box centres", target)
assert json.loads(Path("tests/gt.json").read_text())["span"] == target.round(5).tolist()

directions = json.loads(Path("environment/assets/directions.json").read_text())
assert set(directions) == set(keys) - set("MN")
for k in directions:
    assert directions[k] == (0.05 * np.rint(rot[k][:, 2] / 0.05)).round(6).tolist()
print("All retained direction components match the source registration after rounding.")
