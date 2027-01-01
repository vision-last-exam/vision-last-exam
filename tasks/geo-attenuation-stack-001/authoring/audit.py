"""Recompute target images from the PNGs and integer ray addresses alone."""

from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solve import solve


def decode():
    targets = []
    for tag in "ABCDEF":
        a = np.asarray(Image.open(ROOT / f"environment/assets/{tag}.png"))
        m = a[::8, ::8]
        assert not (m % 3).any() and np.array_equal(a, m.repeat(8, 0).repeat(8, 1))
        targets.append(m.astype(int) // 3)
    return targets


def addresses():
    z, y, x = np.indices((64, 64, 64), dtype=np.int32).reshape(3, -1)
    return (y * 64 + x, z * 64 + x, z * 64 + y, z * 127 + x + y, y * 127 + x + z, x * 127 + y + z)


def reproduce(volume, targets):
    reports = {}
    for k, idx, ref in zip("ABCDEF", addresses(), targets):
        got = np.bincount(idx[volume], minlength=ref.size)
        delta = np.abs(ref.ravel() - got)
        reports[k] = {
            "absolute": int(delta.sum()),
            "different": int((delta != 0).sum()),
            "maximum": int(delta.max()),
        }
    return reports


def read(sheets):
    return np.frombuffer("".join(sheets).encode("ascii"), np.uint8) == 49


def summary(rows):
    return (
        sum(r["different"] for r in rows.values()),
        sum(r["absolute"] for r in rows.values()),
        max(r["maximum"] for r in rows.values()),
    )


if __name__ == "__main__":
    targets = decode()
    assert {int(t.sum()) for t in targets} == {72818}
    mask = read(solve()["sheets"])
    assert summary(reproduce(mask, targets)) == (0, 0, 0)
    print("Independent source witness:", int(mask.sum()), "all six projections exact")
    rays = addresses()
    allowed = np.logical_and.reduce([a.ravel()[r] > 0 for a, r in zip(targets, rays)])
    # Give a control the total material count and every support exclusion,
    # then select the sites on the brightest rays. This ignores coupling.
    weights = sum(a.ravel()[r] for a, r in zip(targets, rays))
    baseline = np.zeros(len(mask), bool)
    baseline[np.argsort(weights * allowed)[-72818:]] = True
    print("Support and count control", allowed.sum(), summary(reproduce(baseline, targets)))
    for file in sorted((ROOT / "authoring/blind").glob("answer-*.json")):
        pred = read(json.loads(file.read_text())["sheets"])
        result = json.loads(file.with_name(file.name.replace("answer-", "grading-")).read_text())
        views = reproduce(pred, targets)
        assert views == result["views"] and int(pred.sum()) == result["material"]
        print(file.name, int(pred.sum()), summary(views), [v["different"] for v in views.values()])
