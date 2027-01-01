"""Run after detach.py using the annotation file from generate.py."""

import hashlib
import json
from pathlib import Path

import numpy as np


def build(task, annotations):
    assets = task / "environment/assets"
    data = json.loads((assets / "proposals.json").read_bytes())
    answer = json.loads((task / "tests/gt.json").read_bytes())
    assert (
        hashlib.sha256(annotations.read_bytes()).hexdigest()
        == "bb5bd76ca1b3937b77e4e26270abdb1763e84d91b33461a48d254b0428d3c0d0"
    )
    rows = np.loadtxt(annotations, delimiter=",")
    rng = np.random.default_rng(42726)
    ids = {}
    aliases = {}
    detached = {}
    schedule = [(109, 15), (199, 15), (298, 21), (397, 24), (604, 21)]
    for i, (start, stride) in enumerate(schedule, 1):
        clip = f"clip_{i:02d}"
        for j in range(5):
            selected = rows[(rows[:, 0] == start + j * stride) & (rows[:, 7] == 1)]
            if i in (3, 4):
                selected = selected[selected[:, 1] != 6]
            order = rng.permutation(len(selected))
            key = answer["clips"][clip][f"frame_{j}"]["snapshot"] if j else clip
            frame = (data["snapshots"] if j else data["anchors"])[key]
            supplied = []
            names = {}
            aliases[key] = {}
            for proposal, index in zip(frame["proposals"], order, strict=True):
                old = proposal["label"]
                _, number, x, y, w, h, *_ = selected[index]
                if proposal["location_xy"] is None:
                    crop = assets / proposal["crop"]
                    label = "U" + hashlib.sha256(crop.read_bytes()).hexdigest()[:10]
                    assert label not in detached
                    filename = label + ".png"
                    crop.rename(assets / filename)
                    detached[label] = {
                        "label": label,
                        "crop": filename,
                        "location_xy": None,
                    }
                else:
                    assert np.allclose(
                        proposal["location_xy"], [x + w / 2, y + 0.8 * h]
                    )
                    label = old
                    supplied.append(proposal)
                names[label] = int(number)
                aliases[key][old] = label
            if j == 0:
                ids[clip] = names
            else:
                record = answer["clips"][clip][f"frame_{j}"]
                mapping = {
                    aliases[clip][k]: aliases[key][v]
                    for k, v in record["players"].items()
                }
                assert all(ids[clip][k] == names[v] for k, v in mapping.items())
                record["players"] = mapping
            frame["proposals"] = supplied
    data["unplaced"] = [detached[k] for k in sorted(detached)]
    first = {v: k for k, v in ids["clip_01"].items()}
    answer["roster"] = {
        k: {s: first[v] for s, v in ids[k].items()}
        for k in ("clip_02", "clip_03", "clip_04", "clip_05")
    }
    for path, obj in [
        (assets / "proposals.json", data),
        (task / "tests/gt.json", answer),
    ]:
        path.write_bytes((json.dumps(obj, indent=2) + "\n").encode())


if __name__ == "__main__":
    build(Path("sport-basketball-reid-001"), Path("raw/UVY/basketball_V04/gt/gt.txt"))
