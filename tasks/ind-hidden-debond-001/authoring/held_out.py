"""Replay the pre-existing estimator on the next physical strike.

Supply the directory with the extracted SecondImpact archive. The two
reference windows come from the packaged images. Only a prefix of the
external velocity field is used.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
SRC = TASK / "solution" / "solver.py"
MEDIA = TASK / "environment" / "assets"
N = 1152 + 8 * 448 * 483 * 483


def sha(path, n):
    result = hashlib.sha256()
    with path.open("rb") as src:
        while n > 0:
            data = src.read(min(n, 1 << 22))
            if not data:
                raise ValueError("Short file " + str(path))
            result.update(data)
            n -= len(data)
    return result.hexdigest()


def field(folder, record, prefix):
    path = folder / "first_448.bin" if prefix else folder / record["file"]
    for item, file in [("xyz", "coordinates.h5"), ("time", "time.h5")]:
        f = path.with_name(file)
        assert sha(f, f.stat().st_size) == record[item]
    assert sha(path, N) == record["first448_with_header"]
    # Verified contiguous layouts of these three HDF5 datasets.
    xy = np.fromfile(path.with_name("coordinates.h5"), "<f8", offset=1152)
    y, x = np.mgrid[9:492, 9:492]
    np.testing.assert_allclose(xy.reshape(2, 483, 483) * 1000, [x, y], atol=1e-6)
    t = np.fromfile(path.with_name("time.h5"), "<f8", offset=1144)
    np.testing.assert_allclose(t[:448] * 1280000, np.arange(448), atol=1e-7)
    raw = np.memmap(path, dtype="<f8", mode="r", offset=1152, shape=(448, 483, 483))
    q = np.rint(raw[:, 179:304, 179:304] * 256000 + 32768)
    assert 0 <= q.min() and q.max() <= 65535
    return (q.astype(np.float32) - 32768) / 256000


def inspect(solver, before, after):
    focus = solver.focus(before, solver.residual(before, after))
    centre = solver.locate(focus)
    row, col = np.mgrid[-241:242, -241:242]
    inside = (np.abs(row) <= 62) & (np.abs(col) <= 62)

    def peak(a):
        r, c = np.unravel_index(np.argmax(np.where(inside, 0, a)), a.shape)
        return [int(c) + 9, int(r) + 9]

    return dict(centre=centre, raw_peak=peak(focus),
                smooth_peak=peak(ndimage.gaussian_filter(focus, 2 * np.pi / .575)))


def replay(folder, prefix):
    record = json.loads((HERE / "second_source.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(SRC.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == record["solver_sha256_lf"]
    spec = importlib.util.spec_from_file_location("original", SRC)
    solver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(solver)
    a, b = [solver.read_window(MEDIA, key) for key in "AB"]
    c = field(folder, record, prefix)
    pairs = {"development_A_B": (a, b), "next_strike_B_C": (b, c),
             "combined_damage_A_C": (a, c)}
    result = {key: inspect(solver, *pair) for key, pair in pairs.items()}
    for name, answers in result.items():
        point = np.asarray(record["first_mm" if name == "development_A_B" else "next_mm"])
        for key, xy in list(answers.items()):
            distance = float(np.linalg.norm(np.asarray(xy) - point))
            answers[key] = {"xy_mm": xy, "error_mm": distance,
                            "reward": int(distance <= 25)}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--prefix", action="store_true")
    args = parser.parse_args()
    print(json.dumps(replay(args.folder, args.prefix), indent=2))
