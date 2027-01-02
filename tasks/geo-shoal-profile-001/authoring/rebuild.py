"""Verify source files and rebuild the four public sheets and survey key.

Usage: python rebuild.py /dir/with/both/mat/files /empty/output
"""
from pathlib import Path
import hashlib
import json
import sys

from PIL import Image
import numpy as np
from scipy.io import loadmat


def verify(src, name, expected):
    path = src / name
    digest = hashlib.md5()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(2**20), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f"Unexpected source checksum for {name}")
    return loadmat(path)


def video(src):
    source = verify(src, "Video_Duck.mat", "c3a1ca8f653cfb25dbde68e0354b9fae")
    assert source["TimeStack"].shape == (201, 85, 2048)
    assert source["dt"].item() == 0.5
    assert source["dx"].item() == 5
    x, y = np.meshgrid(np.arange(80, 501, 5), np.arange(0, 1001, 5))
    assert np.array_equal(source["XX"], x)
    assert np.array_equal(source["YY"], y)
    return source["TimeStack"][:, :, :1024].transpose(2, 0, 1).astype("f")


def rebuild(src, out):
    frames = video(src)
    bath = verify(src, "GroundTruth_Duck.mat", "59fae42690cd43070b5760236d18e948")
    assert np.array_equal(bath["xm"].ravel(), np.arange(80,501,10))
    assert np.array_equal(bath["ym"].ravel(), np.arange(0,1001,25))
    assert 0 <= frames.min() and frames.max() <= 255
    out.mkdir(exist_ok=True, parents=True)
    for j, block in enumerate(np.split(np.rint(frames).astype(np.uint8), 4)):
        sheet = block.reshape(16,16,201,85).transpose(0,2,1,3).reshape(3216,1360)
        Image.fromarray(sheet).save(out / f"sea{j}.png", compress_level=5)
    rows = np.r_[2:20:2,22:40:2]
    survey = 0.077 - bath["zi"]
    profile = survey[rows, 20:25].mean(axis=1)
    rmse = bath["rmse"][rows,20:25]
    print("Survey rmse field, median and max", np.median(rmse), rmse.max())
    (out / "gt.json").write_bytes(
        (json.dumps({"depth_m": profile.tolist()}, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    rebuild(Path(sys.argv[1]), Path(sys.argv[2]))
