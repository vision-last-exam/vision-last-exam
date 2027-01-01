"""Repeat the eight original phases, then restrict the new fit to each endpoint parity."""
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi

import coarse
from coarse import native as s

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import measure

PHASES = list(product(range(2), repeat=3))


def assess(pair, target, phase=None, **extra):
    r = measure(pair, target)
    old = (abs(r["length_mm"] - r["optimal_mm"]) <= 4*s.PITCH and
           r["min_clearance_mm"] >= 1 - 2*s.PITCH)
    return dict(phase=phase, probe=pair, original_reward=int(old), **extra, **r)


def bounds(rows):
    lengths = [r["length_mm"] for r in rows]
    radii = [r["min_clearance_mm"] for r in rows]
    return dict(n=len(rows), original=sum(r["original_reward"] for r in rows),
                revised=sum(r["reward"] for r in rows),
                length_range_mm=[min(lengths), max(lengths)],
                spread_mm=max(lengths)-min(lengths),
                min_clearance_range_mm=[min(radii), max(radii)])


def length_only(field, target, longest_mm):
    # Is a line of greatest apparent length sufficient by itself?
    near = s.search(field, list(s.groups(field)), longest_mm/s.PITCH - s.UNCERTAINTY)
    sq = np.sum((near[:, 0] - near[:, 1])**2, axis=1)
    return [assess(s.as_xyz(x), target) for x in near[sq == sq.max()]]


def main():
    s.cv.setNumThreads(1)
    target = json.loads((ROOT / "tests/gt.json").read_text())["probe"]
    images = s.photographs(ROOT / "environment/assets")
    raw = s.reconstruct(images)
    older, restored, restricted = [], [], []
    before = coarse.GRID
    for phase in PHASES:
        coarse.GRID = tuple(np.arange(k, n, 2) for k, n in zip(phase, s.SHAPE))
        # Filtering of the projections does not depend on the backprojection lattice.
        # Backproject the selected phase separately to repeat the published control.
        sparse = coarse.reconstruct(images)
        assert np.allclose(sparse, raw[np.ix_(*coarse.GRID)], rtol=1e-5, atol=1e-7)
        a = coarse.pair_search(coarse.distance(*coarse.envelope(sparse)))["probe"]
        older.append(assess(a, target, phase))
        # Stress test with just this one eighth of the native lattice available.
        # Trilinear interpolation in physical coordinates restores the native pitch.
        full = ndi.affine_transform(sparse, np.eye(3)/2, -np.asarray(phase)/2,
                                    output_shape=s.SHAPE, order=1, mode="nearest")
        field = s.centre_distances(*s.envelope(full))
        del full
        b, details = s.fit(field)
        restored.append(assess(b, target, phase, **details))
        del field
        print("phase", phase, "original", older[-1]["original_reward"],
              "interpolated", restored[-1]["reward"], flush=True)
    coarse.GRID = before
    field = s.centre_distances(*s.envelope(raw))
    del raw
    line, info = s.fit(field)
    baseline = assess(line, target, **info)
    for phase in PHASES:
        pair, details = s.fit(field, phase)
        restricted.append(assess(pair, target, phase, **details))
    report = dict(phase_order=["z_up", "y", "x"], native=baseline,
                  native_length_only=length_only(field, target, info["longest_mm"]))
    for name, rows in [("original_stride_two", older), ("interpolated_stride_two", restored),
                       ("native_restricted_endpoints", restricted)]:
        report[name] = {"summary": bounds(rows), "trials": rows}
        print(name, bounds(rows))
    print("native", baseline)
    (HERE / "phases.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
