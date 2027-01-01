"""Run after archive.py, with the same UVY gt.txt as input."""

import hashlib
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.sparse.csgraph import connected_components


def occlusion(box, others, identity):
    l, t, r, bb = box
    mask = []
    sources = []
    for z in others:
        if z[1] == identity:
            continue
        hx, hy, hw, hh = z[2:6]
        x0 = max(l, round(hx + 0.20 * hw))
        x1 = min(r, round(hx + 0.80 * hw))
        y0 = max(t, round(hy))
        y1 = min(bb, round(hy + 0.22 * hh))
        if x1 > x0 and y1 > y0:
            mask.append([x0 - l, y0 - t, x1 - l, y1 - t])
            sources.append(int(z[1]))
    return mask, sources


def assemble(task, source):
    assert (
        hashlib.sha256(source.read_bytes()).hexdigest()
        == "bb5bd76ca1b3937b77e4e26270abdb1763e84d91b33461a48d254b0428d3c0d0"
    )
    meta = np.loadtxt(source, delimiter=",")
    rng = np.random.default_rng(42726)
    assets = task / "environment/assets"
    public = json.loads((assets / "proposals.json").read_bytes())
    path = task / "tests/gt.json"
    old = json.loads(path.read_bytes())
    suppliers = {}
    orders, evidence, masks = {}, {}, {}
    for i, (start, stride) in enumerate(
        [(109, 15), (199, 15), (298, 21), (397, 24), (604, 21)], 1
    ):
        clip = f"clip_{i:02d}"
        orders[clip] = {}
        for j in range(5):
            rows = meta[(meta[:, 0] == start + j * stride) & (meta[:, 7] == 1)]
            if i in (3, 4):
                rows = rows[rows[:, 1] != 6]
            rows = rows[rng.permutation(len(rows))]
            opening = list(old["clips"][clip]["frame_1"]["players"])
            if j:
                record = old["clips"][clip][f"frame_{j}"]
                key = record["snapshot"]
                orders[clip][f"frame_{j}"] = key
                labels = {v: k for k, v in record["players"].items()}
            else:
                key = clip
                labels = {k: k for k in opening}
                identities = dict(zip(rows[:, 1], opening, strict=True))
            items = (public["anchors"] | public["snapshots"])[key]["proposals"]
            origins = {}
            boxes, names = [], []
            for row in rows:
                _, ident, x, y, w, h, *_ = row
                name = identities[ident]
                label = next(k for k, v in labels.items() if v == name)
                if label.startswith("U"):
                    item = next(t for t in public["unplaced"] if t["label"] == label)
                else:
                    item = next(t for t in items if t["label"] == label)
                    assert np.allclose(item["location_xy"], [x + w / 2, y + 0.8 * h])
                box = list(map(round, [x, y + h * 0.25, x + w, y + h]))
                with Image.open(assets / item["crop"]) as image:
                    assert image.size == (box[2] - box[0], box[3] - box[1])
                other = meta[
                    (meta[:, 0] == start + j * stride) & np.isin(meta[:, 7], [1, 4])
                ]
                filename = Path(item["crop"]).with_suffix(".jpg").name
                masks[filename], ids = occlusion(box, other, ident)
                origins[filename] = ids
                boxes.append(box)
                names.append(label)
            graph = np.zeros((len(rows), len(rows)))
            for k, l in combinations(range(len(rows)), 2):
                a, b = boxes[k], boxes[l]
                dx, dy = [min(a[t + 2], b[t + 2]) - max(a[t], b[t]) for t in (0, 1)]
                if min(dx, dy) >= 5 and dx * dy >= 100:
                    graph[k, l] = 1
            _, components = connected_components(graph, directed=False)
            for k, (filename, ids) in enumerate(origins.items()):
                known = {
                    int(row[1]): old["roster"]
                    .get(clip, {})
                    .get(labels[names[i]], labels[names[i]])
                    for i, row in enumerate(rows)
                    if components[i] == components[k]
                }
                suppliers[filename] = sorted(
                    {
                        known.get(z, "outside")
                        for z, (x, y, u, v) in zip(ids, masks[filename])
                        if (u - x) * (v - y) > 8
                    }
                )
            for k, name in enumerate(names):
                if not name.startswith("U"):
                    continue
                parents = [
                    l
                    for l, x in enumerate(names)
                    if components[k] == components[l] and not x.startswith("U")
                ]
                assert len(parents) == 1, (key, k, parents)
                parent = parents[0]

                def identity(label):
                    local = labels[label]
                    return old["roster"].get(clip, {}).get(local, local)

                evidence[name] = dict(
                    frame=key,
                    root=names[parent],
                    player=identity(name),
                    partner=identity(names[parent]),
                    dx=boxes[k][0] - boxes[parent][0],
                    dy=boxes[k][1] - boxes[parent][1],
                )
    assert len(evidence) == 77
    path.write_bytes(
        (
            json.dumps(
                dict(
                    mask_owners=dict(sorted(suppliers.items())),
                    redactions=dict(sorted(masks.items())),
                    order=orders,
                    overlaps=evidence,
                    final_lineup=old["roster"]["clip_05"],
                ),
                indent=2,
            )
            + "\n"
        ).encode()
    )


if __name__ == "__main__":
    assemble(Path(sys.argv[1]), Path(sys.argv[2]))
