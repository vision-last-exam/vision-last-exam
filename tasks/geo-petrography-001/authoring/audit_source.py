"""Independently reconstruct the seeds and reference from the extracted dataset."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"


def audit(read):
    reference = json.loads((ROOT / "tests/gt.json").read_text())
    records = json.loads((ROOT / "solution/derivation.md").read_text().splitlines()[1])
    rows = csv.reader(io.StringIO(read("dataset_composition.csv").decode("utf-8-sig")))
    fractions = {r[2]: r[-8:] for r in rows}
    grid = np.s_[2::4, 2::4]
    for field, phases in (("A", [2, 3, 4, 5]), ("B", [4, 5, 8])):
        record = records[field]
        name = record["rock"]
        hashes = []
        for j, index in enumerate([1, 2, 4, 6]):
            raw = read(f"val/image/{name}_{index}.jpg")
            assert raw == (ASSETS / f"{field}{j}.jpg").read_bytes()
            hashes.append(hashlib.sha256(raw).hexdigest())
        raw = read(f"val/mask/{name}_1.png")
        assert hashes + [hashlib.sha256(raw).hexdigest()] == record["files"]
        im = Image.open(io.BytesIO(raw))
        assert im.mode == "P" and im.size == (1280, 1024)
        mask = np.asarray(im)
        ratios = np.bincount(mask.ravel(), minlength=9)[1:] / mask.size
        assert max(abs(ratios - np.array(fractions[name], float))) < 1e-6
        seeds = np.asarray(Image.open(ASSETS / f"{field}_seeds.png"))
        assert np.all(mask[seeds > 0] == seeds[seeds > 0])
        rebuilt = np.zeros_like(seeds)
        points = []
        far = ndimage.distance_transform_edt(seeds == 0)[grid] >= 14
        output = np.zeros_like(mask[grid])
        for k in phases:
            ids, n = ndimage.label(mask == k, np.ones((3, 3)))
            distance = ndimage.distance_transform_edt(mask == k)
            areas = np.bincount(ids.ravel())
            inside = distance[grid] >= 8
            counts = np.bincount(ids[grid][inside], minlength=n + 1)
            for i in np.flatnonzero((areas >= 850) & (counts >= 14)):
                peak = np.argmax(np.where(ids == i, distance, -1))
                row, col = np.clip(np.unravel_index(peak, mask.shape), 2, [1021, 1277])
                points.append([k, int(col), int(row), int(areas[i])])
                rebuilt[row-2:row+3, col-2:col+3] = k
            selected = np.unique(ids[seeds == k])
            output[far & inside & np.isin(ids[grid], selected)] = k
        assert sorted(points) == sorted(record["seeds"])
        assert np.array_equal(rebuilt, seeds)
        assert ["".join(map(str, row)) for row in output] == reference[field]
        print(field, len(points), "seeds,", output.size, "positions,", np.count_nonzero(output), "scored")


if __name__ == "__main__":
    audit(lambda path: (Path(sys.argv[1]) / path).read_bytes())
