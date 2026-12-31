"""Build bidirectional skyline films from a measured North Dakota grid."""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image


def field(path):
    import rasterio
    from rasterio.windows import Window

    with rasterio.open(path) as tile:
        # 192 x 192 crossings. 15 columns and 10 rows are nearly equal at latitude 47.5 N
        raw = tile.read(1, window=Window(5406 - 1440, 5406 - 960, 2880, 1920))
    z = raw[4::10, 7::15]
    return np.rint(z * 10).astype(int)


def film(line):
    # Natural sites are point samples along an equal-pitch section.
    gap = np.abs(np.subtract.outer(np.arange(192), np.arange(192)))
    limit = np.max((line[None, :] - line[:, None]) / np.maximum(1, gap), axis=1)
    h = np.rint(256 * limit).astype(int)
    assert max(h) < 192 * 256
    # The beam slope changes continuously over one detector row.
    occ = np.clip(h[None, :] - 256 * np.arange(191, -1, -1)[:, None], 0, 256)
    return (256 - occ).astype("uint16")


def build(src, dest, seed=193541):
    assert (
        hashlib.md5(src.read_bytes()).hexdigest() == "f764f8edc688d858349a6a7f57315d8d"
    )
    z = field(src)
    assert z[0, -1] < z[0, 0] < z[-1, -1] < z[-1, 0]
    rng = np.random.default_rng(seed)
    lines = np.r_[z, z.T]
    out = dest / "environment/assets"
    out.mkdir(exist_ok=True, parents=True)
    (dest / "tests").mkdir(exist_ok=True)
    for i, j in enumerate(rng.permutation(384)):
        arr = film(lines[j, :: rng.choice([1, -1])])
        arr = np.roll(arr, rng.integers(192), axis=1)
        Image.fromarray(arr * 255).save(out / f"line{i:03}.png", compress_level=0)
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp) / "flood"
        subprocess.run(
            [
                "c++",
                "-O3",
                "-std=c++17",
                str(Path(__file__).with_name("ground.cpp")),
                "-o",
                exe,
            ],
            check=True,
        )
        s = "192\n" + " ".join(map(str, z.ravel())) + "\n"
        d = subprocess.run([exe], input=s, check=True, text=True, capture_output=True)
        delta = np.fromstring(d.stdout, sep=" ", dtype=int).reshape(-1, 3)
        best = delta[:, 2].max()
        points = delta[delta[:, 2] == best, :2].tolist()
    (dest / "tests/gt.json").write_text(
        json.dumps(dict(sites=points, gain=int(best))) + "\n"
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]), *map(int, sys.argv[3:]))
