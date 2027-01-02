"""Frozen two-stage check for a new, compatible OGW-format acquisition.

Predict reads no strike coordinates. Seal the output, then score using the
physical strike coordinate from the independent acquisition log. Input
directories must contain the same verified HDF5 layout as OGW #4.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
SIG = "0f25e1c9442c207f9a6f53e6760ece3d38bbddf96de1839526730ef3a52420ed"
N = 1152 + 8 * 448 * 483 * 483


def digest(path, n=None):
    h = hashlib.sha256()
    with path.open('rb') as f:
        size = path.stat().st_size if n is None else n
        while size:
            x = f.read(min(size, 8 << 20))
            if not x:
                raise ValueError("incomplete acquisition")
            h.update(x)
            size -= len(x)
    return h.hexdigest()


def module(path):
    s = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    return mod


def window(path, replay):
    prefix = path.name == "first_448.bin"
    if not prefix and path.name != "data_z.h5":
        raise ValueError("Expected OGW data_z.h5 or the exact first_448.bin prefix")
    # Use the same reader as the public re-evaluation, including the checks
    # on all coordinates, timestamps and exact 16-bit quantisation.
    rec = dict(file=path.name, first448_with_header=digest(path, N),
               xyz=digest(path.with_name('coordinates.h5')),
               time=digest(path.with_name('time.h5')))
    raw = replay.field(path.parent, rec, prefix)
    if raw.shape != (448, 125, 125) or not np.isfinite(raw).all():
        raise ValueError('invalid velocity crop')
    return raw, rec


def predict(before, after):
    code = TASK / "solution" / "solver.py"
    if hashlib.sha256(code.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != SIG:
        raise ValueError("solver has changed")
    solver = module(code)
    replay = module(TASK / 'authoring' / 'held_out.py')
    a, rec_a = window(before, replay)
    b, rec_b = window(after, replay)
    if rec_a['first448_with_header'] == rec_b['first448_with_header']:
        raise ValueError('recordings must be distinct')
    return dict(solver=SIG, before=rec_a, after=rec_b,
                predicted=replay.inspect(solver, a, b), threshold_mm=25)


def score(f, strike):
    d = json.loads(f.read_text(encoding='utf8'))
    if d['solver'] != SIG or d['threshold_mm'] != 25:
        raise ValueError('wrong protocol')
    if not all(map(math.isfinite, strike)):
        raise ValueError('invalid measurement')
    delta = math.dist(d['predicted']['centre'], strike)
    return dict(prediction_sha256=digest(f), error_mm=delta, reward=int(delta <= 25))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('enable validation by running Python without -O')
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(required=True, dest='command')
    pre = sp.add_parser('predict')
    for key in ('before', 'after', 'output'):
        pre.add_argument(key, type=Path)
    test = sp.add_parser('score')
    test.add_argument('file', type=Path)
    test.add_argument('strike', nargs=2, type=float)
    a = p.parse_args()
    if a.command == 'predict':
        result = predict(a.before, a.after)
        with a.output.open('x', encoding='utf8', newline='\n') as f:
            json.dump(result, f, indent=2, allow_nan=False)
            f.write('\n')
        print(digest(a.output))
    else:
        print(json.dumps(score(a.file, a.strike), allow_nan=False))
