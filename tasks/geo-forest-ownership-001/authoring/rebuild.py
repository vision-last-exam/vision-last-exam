"""Rebuild the public slices, private annotations and landmark-assisted oracle input."""

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import laspy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "9395980682dd05af61baae5c7380307e68f11eae99a18b45bbb0aa71cbed6ca9"
WIDTH, HEIGHT, DEPTH, N_TREES = 800, 512, 381, 115
AREA = WIDTH * HEIGHT


def save(path, array):
    if not cv2.imwrite(str(path), array, [cv2.IMWRITE_PNG_COMPRESSION, 6]):
        raise OSError(path)


def private(path, array):
    packed = np.pad(array, (0, -len(array) % 2048)).reshape(-1, 2048)
    save(path, packed)


def source(path):
    with path.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == SOURCE
    las = laspy.read(path)
    assert np.allclose(las.header.scales, 0.001)
    ids = np.asarray(las.treeID, dtype=int)
    keep = ids != 0
    xyz = np.stack((las.X[keep], las.Y[keep], las.Z[keep]), axis=1)
    xyz = (xyz - xyz.min(axis=0)) // 100
    assert tuple(xyz.max(axis=0)) == (780, 486, 380)
    signal = np.asarray(las.intensity[keep], dtype=np.int64)
    trees, labels = np.unique(ids[keep], return_inverse=True)
    assert len(trees) == N_TREES
    pos = (xyz[:, 2] * HEIGHT + xyz[:, 1]) * WIDTH + xyz[:, 0]
    order = np.argsort(pos, kind="stable")
    p, idx, n = np.unique(pos[order], return_index=True, return_counts=True)
    assert n.max() == 88
    intensity = np.add.reduceat(signal[order], idx) // (13 * n)
    assert intensity.min() > 0 and intensity.max() <= 255
    return p, n.astype("u1"), intensity.astype("u1"), labels[order].astype("u1") + 1


def write_slices(out, p, n, intensity):
    out.mkdir(parents=True, exist_ok=True)
    limits = p.searchsorted(np.arange(DEPTH + 1) * AREA)
    for z in range(DEPTH):
        section = slice(limits[z], limits[z + 1])
        image = np.zeros((2, AREA), dtype=np.uint8)
        image[:, p[section] % AREA] = [intensity[section], n[section]]
        save(out / f"layer{z:03d}.png", image.reshape(-1, WIDTH))


def certificate(n, labels):
    start = np.cumsum(n, dtype=np.int64) - n
    lo = np.minimum.reduceat(labels, start)
    hi = np.maximum.reduceat(labels, start)
    mixed = np.flatnonzero(lo != hi)
    lost = np.zeros(N_TREES + 1, dtype=int)
    added = np.zeros_like(lost)
    for i in mixed:
        t, c = np.unique(labels[start[i] : start[i] + n[i]], return_counts=True)
        lost[t] += c
        added[t] += n[i] - c
    count = np.bincount(labels)
    lower = (count - lost)[1:] / (count + added)[1:]
    print(
        f"mixed cells {len(mixed)}, returns {n[mixed].sum()}, worst conservative IoU bound {lower.min():.6f}"
    )
    assert lower.min() > 0.97
    return np.where(lo == hi, lo, 0)


def anchors(p, pure, step):
    # Choose every step-th pure occupied cell within each expert instance.
    # Start halfway into each stratum, always keeping one for very small trees.
    pieces = []
    for t in range(1, N_TREES + 1):
        cells = np.flatnonzero(pure == t)
        pieces.append(cells[min(len(cells) - 1, step // 2) :: step])
    i = np.sort(np.concatenate(pieces))
    return np.column_stack(
        (p[i] % WIDTH, p[i] // WIDTH % HEIGHT, p[i] // AREA, pure[i])
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("las", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    out = args.output
    p, n, intensity, labels = source(args.las)
    pure = certificate(n, labels)
    write_slices(out / "environment/assets", p, n, intensity)
    masks = out / "tests/gt_masks"
    masks.mkdir(parents=True, exist_ok=True)
    private(masks / "counts.png", n)
    private(masks / "trees.png", labels)
    gt = {"cells": len(n), "returns": len(labels), "trees": N_TREES}
    print(gt)
    (out / "tests/gt.json").write_text(json.dumps(gt, indent=2) + "\n")
    (out / "solution").mkdir(exist_ok=True)
    landmarks = anchors(p, pure, 32)
    print("private reference landmarks", len(landmarks))
    np.savetxt(out / "solution/landmarks.tsv", landmarks, fmt="%d", delimiter="\t")


if __name__ == "__main__":
    main()
