"""Video-only sensitivity of fixed nominal increments. Run both modes separately.

python optical_repeatability.py /path/to/videos calibration > calibration.json
python optical_repeatability.py /path/to/videos questions > questions.json
"""

import argparse
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import sys

import av
import numpy as np
from scipy import ndimage as nd

ML = np.pi * (6.5 / 2) ** 2 / 10
LIMIT = 18.0
STRIPS = [(7, 57), (7, 28), (36, 57), (16, 48), (22, 42)]


def video(root, meta):
    """Decode only the green video plane and reproduce build.py registration."""
    path = root / meta["filename"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError(f"Source checksum mismatch: {path}")
    step = (meta["base_y"] - meta["lip_y"]) / 160
    grid = np.meshgrid(
        meta["lip_y"] + step * np.arange(160),
        meta["center_x"] + step * np.arange(-32, 32),
        indexing="ij",
    )
    with av.open(str(path)) as container:
        container.streams.video[0].thread_count = 1
        v = np.stack(
            [
                nd.map_coordinates(f.to_ndarray(format="rgb24")[:, :, 1], grid, order=1)
                for f in container.decode(video=0)
            ]
        )
    if len(v) != meta["frames"]:
        raise ValueError(f"Frame count mismatch: {path}")
    return v


def local_edge(v, t):
    """Alternative, local leading-edge estimate, with no trajectory prior."""
    y = np.arange(24, 136)[:, None]  # keep two band widths clear of the ends
    k = np.arange(12)
    edges = []
    for j in range(t - 6, t + 7):
        x = v[j - 4 : j + 5, :, 7:57].astype(float)
        p = nd.gaussian_filter1d(np.median(x.std(axis=0), axis=1), 2)
        below = p[y + k].mean(axis=1)
        above = p[y - k - 1].mean(axis=1)
        edges.append(y[np.argmax(np.log1p(below) - np.log1p(above)), 0])
    return np.median(edges)


def compare(a, b, full, omitted, edges):
    # Compare unrounded quantities; no target values are loaded or emitted.
    ref = full[a] - full[b]

    def max_delta(left, right):
        return ML * np.max(np.abs(np.subtract.outer(left, right) - ref))

    jitter = max_delta(full[a - 1 : a + 2], full[b - 1 : b + 2])
    drop = max_delta(omitted[:, a], omitted[:, b])
    both = max_delta(omitted[:, a - 1 : a + 2], omitted[:, b - 1 : b + 2])
    return dict(
        drop_ml=drop,
        drop_plus_rows_ml=drop + 2 * ML,
        jitter_ml=jitter,
        drop_jitter_plus_rows_ml=both + 2 * ML,
        local_edge_ml=abs(edges[a] - edges[b] - ref) * ML,
    )


def summary(records):
    out = {}
    for key in next(iter(records.values())):
        x = {label: r[key] for label, r in records.items()}
        out[key] = dict(
            median=np.median(list(x.values())),
            maximum=max(x.values()),
            worst=max(x, key=x.get),
            above_limit=[k for k, v in x.items() if v > LIMIT],
        )
    return out


def run(args):
    sys.path.insert(0, str(args.authoring))
    from optical import direct

    cfg = json.loads((args.authoring / "captures.json").read_text())
    calibration = args.mode == "calibration"
    refs = cfg["reference"]
    table = {}
    if calibration:
        if len(refs) != 20 or len(set(map(tuple, refs))) != 20:
            raise ValueError("Expected 20 distinct calibration centres")
        for cam, t in refs:
            table.setdefault(cam, []).append(t)
        if len(table) != 7:
            raise ValueError("Expected seven calibration recordings")
    else:
        # Use only the recording id and two prescribed frame indices.
        for n, row in enumerate(cfg["questions"]):
            cam, a, b = row[:3]
            table[cam] = (n, a, b)
        if len(table) != 12 or set(table).intersection(k for k, _ in refs):
            raise ValueError("Expected 12 recordings disjoint from calibration")

    primary, stress = {}, {}
    for cam, times in sorted(table.items()):
        v = video(args.videos, cfg["camera"][str(cam)])
        z = np.stack([direct(v[:, :, lo:hi]) for lo, hi in STRIPS])
        full = np.median(z, axis=0)
        omitted = np.stack(
            [np.median(np.delete(z, j, axis=0), axis=0) for j in range(len(STRIPS))]
        )
        edges = {}

        def measure(a, b):
            if not 10 <= a < b < len(v) - 10:
                raise ValueError("Incomplete local window")
            for t in (a, b):
                if t not in edges:
                    edges[t] = local_edge(v, t)
            return compare(a, b, full, omitted, edges)

        if calibration:
            for a, b in combinations(sorted(times), 2):
                primary[f"c{cam}/{a}-{b}"] = measure(a, b)
            # Separate extrapolation check: cross every percentage in schedule.py.
            for p, q in product((30, 34, 38, 42), (70, 66, 62)):
                a, b = (round((len(v) - 1) * pct / 100) for pct in (p, q))
                stress[f"c{cam}/{a}-{b}"] = measure(a, b)
        else:
            n, a, b = times
            primary[f"q{n:02d}"] = measure(a, b)
    result = dict(
        mode=args.mode,
        ml_per_row=ML,
        limit_ml=LIMIT,
        summary=summary(primary),
        pairs=primary,
    )
    if calibration:
        result["grid"] = dict(summary=summary(stress), pairs=stress)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("videos", type=Path)
    parser.add_argument("mode", choices=("calibration", "questions"))
    parser.add_argument(
        "--authoring", type=Path, default=Path(__file__).resolve().parent
    )
    print(
        json.dumps(run(parser.parse_args()), indent=2, sort_keys=True, allow_nan=False)
    )
