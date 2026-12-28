"""Offline builder. Give the download directory and an empty output directory."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

SCAN = "sub-02_ses-test_dwi.nii.gz"
HASHES = {
    SCAN: "d3c2a50b0a0943af7c5409ac6b6ef6bef1db1b993c3debbb2cfd93b97fb086b2",
    "dwi.bval": "4b15b7c6463627808d623350ee271c72c9784bea0867c12133f5bda7564eee08",
    "dwi.bvec": "c32acef3cf9cf6df85a30e96b7cfca0ddd0da872b3e0c080d6b6d341a47d91ee",
    "legalcode.txt": "a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499",
}
NOTICE = """MRI data and acquisition directions

Gorgolewski KJ, Storkey A, Bastin ME, Whittle IR, Wardlaw JM, Pernet CR.
A test-retest fMRI dataset for motor, language and spatial attention functions.
OpenNeuro ds000114 v1.0.2, https://doi.org/10.18112/openneuro.ds000114.v1.0.2
Associated paper: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3641991/
License: CC0-1.0 as declared in the dataset description at
https://github.com/OpenNeuroDatasets/ds000114/blob/6299834614e9ae7df1e2fc5922545331b5c7f022/dataset_description.json

Changes: used sub-02 test-session diffusion volumes only; discarded baseline
images, cropped to central brain, tiled slices, rescaled gray values uniformly,
stripped headers, relabeled and reordered volumes, and expressed the recorded
axes in a rotated basis. No source endorsement is implied.

https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt

"""


def build(src, out):
    for name, digest in HASHES.items():
        if hashlib.sha256((src / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"wrong input: {name}")
    data = gzip.decompress((src / SCAN).read_bytes())
    assert tuple(np.frombuffer(data, "<i2", 4, 42)) == (128, 128, 72, 71)
    assert tuple(np.frombuffer(data, "<i2", 2, 70)) == (4, 16)
    assert tuple(np.frombuffer(data, "<f4", 3, 108)) == (352, 1, 0)
    scan = np.frombuffer(data, "<i2", offset=352).reshape(128, 128, 72, 71, order="F")
    crop = scan[40:88, 32:96, 28:52, :]
    assert np.array_equal(np.loadtxt(src / "dwi.bval"), [0] * 7 + [1000] * 64)
    bvec = np.loadtxt(src / "dwi.bvec").T * 1000
    assert np.allclose(bvec, bvec.round())
    # Integer-scaled proper rotation; does not change angles.
    frame = np.array([[-36, -86, -12], [-54, 12, 76], [-68, 36, -54]])
    assert np.array_equal(frame @ frame.T, 94**2 * np.eye(3))
    axes = bvec.round().astype(int) @ frame.T

    calibration = [18, 27, 62]
    rng = np.random.default_rng(136886403275349207947964208355909869354)
    order = rng.permutation(sorted(set(range(7, 71)) - set(calibration)))
    labels = [f"c{i}" for i in range(1, 4)] + [f"q{i:02d}" for i in range(1, 62)]
    print("Zero-based NIfTI volumes in c1..c3, q01..q61 order:")
    print(calibration + order.tolist())
    media = out / "environment" / "assets"
    media.mkdir(parents=True, exist_ok=True)
    (out / "tests").mkdir(exist_ok=True)
    truth = {}
    pixels = hashlib.sha256()
    for name, index in zip(labels, calibration + order.tolist(), strict=True):
        slices = crop[:, :, :, index].transpose(2, 1, 0)
        assert 0 <= slices.min() and slices.max() < 1024
        sheet = slices.reshape(4, 6, 64, 48).transpose(0, 2, 1, 3).reshape(256, 288)
        values = sheet.astype(np.uint16) * 64
        pixels.update(values.astype("<u2").tobytes())
        Image.fromarray(values).save(media / f"{name}.png")
        if name.startswith("c"):
            print(name, axes[index].tolist())
        else:
            truth[name] = axes[index].tolist()
    print("Decoded pixels (little-endian uint16, label order):", pixels.hexdigest())
    (out / "tests" / "gt.json").write_text(json.dumps(truth) + "\n")
    (out / "NOTICE").write_bytes(NOTICE.encode() + (src / "legalcode.txt").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(args.source, args.destination)
