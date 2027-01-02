"""Rebuild from the authors' MATLAB v7.3 files and export the control records."""
import argparse
import hashlib
import json
from pathlib import Path

import h5py
import numpy as np
from PIL import Image

FILE = "251x251p_chirp160_Specimen2.mat"
ORDER = np.random.default_rng(15640329).permutation(4)


def read(file):
    with h5py.File(file, "r") as src:
        dt = 1e6 * np.diff(src["time"][:].ravel())[0]
        # MATLAB Data(row, column, time) is exposed by h5py with axes reversed.
        velocity = src["Data"][:].astype("f").transpose(0, 2, 1)
    # Raw orientation. Rotate each measurement so propagation is left to right.
    tiles = [np.rot90(velocity, q, axes=(1, 2))[:, 102:149, 164:211] for q in range(4)]
    return np.stack(tiles)[ORDER], dt


def build(source, dest):
    dest.mkdir(exist_ok=True, parents=True)
    field, dt = read(source / FILE)
    assert abs(dt - .78125) < 1e-6 and field.shape == (4, 1024, 47, 47)
    scale = 32760 / np.max(np.abs(field))
    gray = (32768 + np.rint(field * scale).astype("i4")).astype(np.uint16)
    for letter, tile in zip("ABCD", gray):
        stack = tile.reshape(32, 32, 47, 47).transpose(0, 2, 1, 3).reshape(1504, 1504)
        Image.fromarray(stack).save(dest / (letter + ".png"), compress_level=5)
        print(letter, hashlib.sha256(stack.astype("<u2").tobytes()).hexdigest())
    # The manufacturing sections in Specimen2_251x251.png give S, W, E, N.
    key = ["ABCD"[list(ORDER).index("ESWN".index(side))] for side in "SWEN"]
    (dest / "gt.json").write_text(json.dumps({"order": key}, indent=2) + "\n", encoding="utf-8")
    for s in ("50kHz", "100kHz"):
        f = source / ("251x251p_" + s + "_Specimen2.mat")
        if f.is_file():
            data, dt = read(f)
            np.savez(dest / (s + ".npz"), v=data, dt=dt)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("originals", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    build(args.originals, args.output)
