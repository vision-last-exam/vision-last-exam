"""Test if two dial panels alone determine the anonymous cross-panel grouping.
Also compare recovering correspondences by simply sorting the azimuths."""

import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from certify import BASE, read
from solve import decode, views

frames = decode(BASE.parent / "environment/assets/traffic.mp4")
from collections import Counter

ambiguity = [Counter(), Counter(), Counter()]
straight = [0, 0, 0, 0]
errors = []
sep = []
count = 0
real_residual = []
minjection = []
viewspec = json.loads((BASE / "views.json").read_text())
vis = json.loads((BASE / "visible.json").read_text())
gt = json.loads((BASE.parent / "tests/gt.json").read_text())
for n, (key, points) in enumerate(read()):
    raw = np.array(points, float)
    center = (raw.max((0, 1)) + raw.min((0, 1))) / 2
    full = (raw[::4] - center) * 850 / np.ptp(raw, axis=(0, 1)).max() * [1, -1]
    ids = list(map(int, gt[key][0].split("-")))
    for t in range(11):
        a, obs = frames[n * 11 + ids[t] - 1]
        assert list(a) == viewspec[key]["posts"][t]
        names = "PABC"
        k = [names.index(ch) for ch in vis[key][t]]
        src = views(full[t])[viewspec[key]["turns"][t]][k]
        b = a * np.pi / 12
        sites = 740 * np.column_stack([np.sin(b), -np.cos(b)])
        vectors = src[None] - sites[:, None]
        relative = (
            np.arctan2(vectors[:, :, 1], vectors[:, :, 0]) - b[:, None] - np.pi / 2
        )
        angle = (relative + np.pi) % (2 * np.pi) - np.pi
        errors.extend(np.abs(np.sort(angle, axis=1) - np.sort(obs, axis=1)).ravel())
        sep.append(np.diff(np.sort(angle, axis=1), axis=1).min())
        # Calibrate the raw unit line normals and offsets.
        normals = np.stack([vectors[:, :, 1], -vectors[:, :, 0]], axis=2)
        normals /= np.linalg.norm(normals, axis=2, keepdims=True)
        offsets = (normals * sites[:, None]).sum(2)
        for ijk in itertools.product(range(len(k)), repeat=3):
            A = normals[np.arange(3), ijk]
            y = offsets[np.arange(3), ijk]
            x = np.linalg.lstsq(A, y, rcond=None)[0]
            e = np.linalg.norm(A @ x - y)
            if len(set(ijk)) == 1:
                real_residual.append(e)
                minjection.append(np.linalg.svd(A, compute_uv=False).min())
            else:
                count += 1
                assert e > 4.0
        for h, (j, l) in enumerate(((0, 1), (0, 2), (1, 2))):
            plausible = 0
            for order in itertools.permutations(range(len(k))):
                if t == 0 and order[0] != 0:
                    continue
                valid = True
                for x, y in enumerate(order):
                    M = normals[[j, l], [x, y]]
                    q = offsets[[j, l], [x, y]]
                    if abs(np.linalg.det(M)) < 1e-9:
                        valid = False
                        break
                    trial = np.linalg.solve(M, q)
                    # Both rays face the intersection, which lies in the map square.
                    if np.max(np.abs(trial)) > 500 or np.any(
                        ((trial - sites[[j, l]]) * vectors[[j, l], [x, y]]).sum(1) < 0
                    ):
                        valid = False
                        break
                if valid:
                    plausible += 1
            assert plausible >= 1
            ambiguity[h][plausible] += 1
        ordered = angle.argsort(1)
        for h in range(4):
            if np.array_equal(
                ordered[0], ordered[1][:: (-1 if h & 1 else 1)]
            ) and np.array_equal(ordered[0], ordered[2][:: (-1 if h & 2 else 1)]):
                straight[h] += 1
print(
    "Min physical and displayed ray separation degrees:",
    np.rad2deg(min(sep)),
    3 * np.rad2deg(min(sep)),
)
print("Max decoded ray angular error degrees:", np.rad2deg(max(errors)))
print(
    "Source true triples",
    len(real_residual),
    "max residual",
    max(real_residual),
    "least singular value",
    min(minjection),
)
print("Source mixed triples", count, "all residuals >4 units")
for names, c in zip(
    ["triangle+square", "triangle+diamond", "square+diamond"], ambiguity
):
    print(names, "multiple feasible matchings within map", 88 - c[1], "of 88", dict(c))
print("Same azimuth sort or fixed reversals, complete groups /88", straight)
