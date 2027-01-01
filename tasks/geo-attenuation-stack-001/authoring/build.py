"""Use one de-georeferenced crop from FOR-instance as a constructive certificate."""

import hashlib
import json
from pathlib import Path
import sys

import laspy
import numpy as np
from PIL import Image


def build(las, dest):
    assert (
        hashlib.sha256(las.read_bytes()).hexdigest()
        == "e78b32400163088e0c301eb55d5be0cb54aa2c5d10c1a52ad3e9daf7d2717dc6"
    )
    source = laspy.read(las)
    xyz = source.xyz[np.asarray(source.treeID) > 0]
    coords = np.floor((xyz - xyz.min(0)) / 0.24).astype(int) - [12, 80, 48]
    local = coords[((coords >= 0) & (coords < 64)).all(1)]
    voxels = np.unique(local, axis=0)
    assert len(voxels) == 72818
    x, y, z = voxels.T
    assets = dest / "environment/assets"
    for d in (assets, dest / "tests", dest / "solution"):
        d.mkdir(parents=True, exist_ok=True)
    targets = {}
    for key, (r, c) in zip("ABCDEF", [(y, x), (z, x), (z, y), (z, x + y), (y, x + z), (x, y + z)]):
        panel = np.zeros((64, 64 if key in "ABC" else 127), np.uint8)
        np.add.at(panel, (r, c), 1)
        assert int(panel.sum()) == len(voxels) and panel.max() <= 64
        img = np.repeat(np.repeat(3 * panel, 8, 0), 8, 1)
        Image.fromarray(img).save(assets / f"{key}.png")
        targets[key] = panel.tolist()
    (dest / "tests/gt.json").write_text(json.dumps(targets, separators=(",", ":")) + "\n")
    # Archive hit multiplicity at each occupied local site, without absolute coordinates.
    address, hits = np.unique((local @ [1, 64, 4096]), return_counts=True)
    table = np.column_stack([address, hits])
    (dest / "solution/returns.json").write_text(json.dumps(table.tolist(), separators=(",", ":")) + "\n")
    print(len(local), len(voxels))


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
