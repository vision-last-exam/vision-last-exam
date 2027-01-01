"""Check the distributed images, reference atlas and independent calibration from avocado.zip."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import zlib

import cv2 as cv
import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "solution"))
import coarse as solver


def labels(path):
    x = np.stack([cv.imread(str(path / f"segm/slice_{k:06d}.tiff"), -1)
                  for k in range(380)])
    with (path / "volume_info.csv").open(encoding="utf8") as fp:
        counts = next(csv.DictReader(fp))
    for k, name in enumerate(("Peel", "Meat", "Seed", "Air"), 1):
        assert np.count_nonzero(x == k) == int(counts[name])
    return x


def exposures(path):
    return np.stack([cv.imread(str(path / f"log/scan_{4*k:06d}.tiff"), -1)
                     for k in solver.ANGLES])


def verify(folder):
    meta = json.loads((HERE / "source.json").read_text())
    path = folder / meta["name"]
    raw = exposures(path)
    codes = np.rint((raw.astype(float)+.1)*40000)
    assert 0 <= codes.min() and codes.max() <= 65535
    for a, k in zip(codes, solver.ANGLES):
        published = cv.imread(str(ROOT / f"environment/assets/xray_{k:03d}.png"), -1)
        assert published.dtype == np.uint16 and np.array_equal(a, published)
    target = labels(path)[::-1]
    binary = (target == 4)
    bits = np.packbits(binary.ravel()).tobytes()
    # Digest records the locally packed version. The array comparison below
    # also works on systems using a different deflate implementation.
    print("compressed air-mask digest", hashlib.sha256(zlib.compress(bits, 9)).hexdigest())
    print("air voxels", int(binary.sum()))
    with np.load(ROOT / "tests/clearance.npz") as atlas:
        off = atlas["origin_xyz"][::-1]
        stored = atlas["d2"]
    crop = tuple(slice(o, o+n) for o, n in zip(off, stored.shape))
    inner = binary[crop]
    assert inner.sum() == binary.sum()
    r = ndi.distance_transform_edt(np.pad(inner, 1))[1:-1, 1:-1, 1:-1]
    assert np.array_equal(stored, np.rint(r*r))
    print("24 images and every distance verified")


def calibrate(folder):
    path = folder / "Avocado/Training/s08_d06"
    label = labels(path)[np.ix_(*solver.GRID)]
    raw = solver.reconstruct(exposures(path))
    vols, _ = solver.envelope(raw)
    solid = (label == 2) | (label == 3)
    empty = label == 4
    midpoint = []
    for axis in range(3):
        prev = np.roll(empty, 1, axis)
        valid = (solid & prev) | (empty & np.roll(solid, 1, axis))
        valid.swapaxes(0, axis)[0] = False
        midpoint.append(((vols + np.roll(vols, 1, axis))*.5)[valid])
    print("calibration medians, per voxel",
          {"material": float(np.median(vols[solid])),
           "interface": float(np.median(np.concatenate(midpoint)))})


if __name__ == "__main__":
    root = Path(sys.argv[1])
    verify(root)
    calibrate(root)
