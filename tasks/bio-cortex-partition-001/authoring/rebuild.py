"""Rebuild from the SNEMI3D release. The only inputs are the published TIFFs."""

import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path

import cv2
import numpy as np
import scipy.ndimage as ndi
import tifffile

URL = "https://zenodo.org/records/7142003/files/snemi.zip"
DIGEST = "59b72d89e14ddd4b63c4ded7af92df55c30df70f73fc9fe1ce12ad0d3f1d316f"
SEED = 0x0DA22E2C5769D9788E10CB71E2002993
QUERY = (2, 38)


def read_volume(archive):
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
            raise ValueError("wrong source archive")
    with zipfile.ZipFile(archive) as z:
        for name in ("image/train-input.tif", "seg/train-labels.tif"):
            data = tifffile.imread(io.BytesIO(z.read(name)))
            assert data.shape == (100, 1024, 1024)
            yield data[30:71].copy()


def interior(section):
    # Remove zero, the frame and all pixels adjacent to another label.
    a = np.pad(section, 1)
    return (
        (section > 0)
        & (a[2:, 1:-1] == section)
        & (a[:-2, 1:-1] == section)
        & (a[1:-1, 2:] == section)
        & (a[1:-1, :-2] == section)
    )


def clearance(mask):
    d = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    return np.rint(d * d).astype(np.int32)


def components(labels, depth2):
    # Insert a bridge layer between sections. A bridge only joins two
    # core pixels with the same original annotation at the same (x, y).
    core = depth2 >= 25
    stack = np.zeros((2 * len(labels) - 1, *labels.shape[1:]), bool)
    stack[::2] = core
    stack[1::2] = core[:-1] & core[1:] & (labels[:-1] == labels[1:])
    cc, n = ndi.label(stack)
    ids = np.arange(1, n + 1)
    hi = ndi.maximum(labels, cc[::2], ids)
    lo = ndi.minimum(labels, cc[::2], ids)
    assert np.all((hi == lo) & (lo > 0))
    return cc[::2].copy()


def candidates(labels, depth2):
    cc = components(labels, depth2)
    points = {}
    for z in QUERY:
        profiles, _ = ndi.label(cc[z] != 0)
        for k, part in enumerate(ndi.find_objects(profiles), 1):
            depth = np.where(profiles[part] == k, depth2[z][part], 0)
            if depth.max() < 81:
                continue
            row, col = np.unravel_index(depth.argmax(), depth.shape)
            y, x = int(row + part[0].start), int(col + part[1].start)
            points.setdefault(int(cc[z, y, x]), []).append([x, y, z])

    keep = []
    seen = set()
    for group in points.values():
        if {p[2] for p in group} != set(QUERY):
            continue
        cell = {int(labels[z, y, x]) for x, y, z in group}
        assert len(cell) == 1 and not cell & seen
        keep.extend(group)
        seen.update(cell)
    rng = np.random.default_rng(SEED)
    rng.shuffle(keep)
    return keep


def ground_truth(labels, points):
    # Use only the published IDs at the probe locations.
    by_id = {}
    for k, (x, y, z) in enumerate(points, 1):
        by_id.setdefault(int(labels[z, y, x]), []).append(k)
    return sorted(by_id.values())


def local_barriers(labels, depth2):
    # A single negative contact per pair of overlapping plane profiles
    # belonging to different processes. No probe IDs or positive links.
    result = []
    for z in range(len(labels) - 1):
        a, b = labels[z : z + 2]
        overlap = np.minimum(depth2[z], depth2[z + 1])
        y, x = np.nonzero((overlap >= 25) & (a != b))
        left, _ = ndi.label(depth2[z] > 0)
        right, n = ndi.label(depth2[z + 1] > 0)
        keys = left[y, x] * (n + 1) + right[y, x]
        for key in np.unique(keys):
            choices = np.flatnonzero(keys == key)
            v = choices[overlap[y[choices], x[choices]].argmax()]
            result.append([int(x[v]), int(y[v]), z])
    return result


def write_image(path, image):
    ok = cv2.imwrite(str(path), image, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    if not ok:
        raise OSError(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    images, labels = read_volume(args.archive)
    assets = args.output / "environment" / "assets"
    tests = args.output / "tests"
    masks = args.output / "solution" / "interiors"
    for folder in (assets, tests, masks):
        folder.mkdir(parents=True, exist_ok=True)
    depth2 = np.empty(labels.shape, np.int32)
    cv2.setNumThreads(1)
    for z, (im, section) in enumerate(zip(images, labels)):
        mask = interior(section)
        depth2[z] = clearance(mask)
        write_image(assets / f"s{z:02}.png", im)
        write_image(masks / f"m{z:02}.png", mask.astype(np.uint8) * 255)

    probes = candidates(labels, depth2)
    truth = ground_truth(labels, probes)
    barriers = local_barriers(labels, depth2)
    print(len(truth), "processes,", len(probes), "probes,", len(barriers), "barriers")
    (assets / "probes.json").write_text(json.dumps(probes) + "\n")
    (tests / "gt.json").write_text(json.dumps({"groups": truth}) + "\n")
    (masks.parent / "barriers.json").write_text(json.dumps(barriers) + "\n")


if __name__ == "__main__":
    main()
