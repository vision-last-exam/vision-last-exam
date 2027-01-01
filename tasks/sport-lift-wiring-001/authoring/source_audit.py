"""Independent export replay using the release tables and native time series.

Run with the original Dataset.zip and the root of this task as arguments.
Requires NumPy, SciPy and h5py. Nothing is written by this script.
"""
import argparse
import csv
import io
import json
from pathlib import Path
import zipfile

import h5py
import numpy as np
from scipy.stats import rankdata


def bins(vectors):
    magnitude = np.linalg.norm(vectors.astype(float), axis=-1)
    # Average of ranks 1..N, shifted down half a rank.
    return np.floor(100 * (rankdata(magnitude, axis=0) - 0.5) / len(magnitude))


def table(archive, name):
    with archive.open(name) as f:
        return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))


def check(archive, task):
    manifest = json.loads((task / "authoring/draw.json").read_bytes())
    key = json.loads((task / "tests/gt.json").read_bytes())["sensors"]
    records = table(archive, "sets_summary.csv")
    devices = table(archive, "device_summary.csv")
    selected = min(r["set_id"] for r in records
                   if r["lifts_total"] == "5" and r["reference_video_available"] == "True")
    assert selected == manifest["set_id"]
    target = next(r for r in records if r["set_id"] == selected)
    anatomy = {(r["side"], r["joint"]): r["short_code"] for r in devices
               if r["position"] == "distal"}
    order = [anatomy[side, joint] for side in ("left", "right")
             for joint in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")]
    assert len(set(order)) == 12
    csv_path = task / "environment/assets/motion.csv"
    with csv_path.open(encoding="ascii") as f:
        reader = csv.reader(f)
        assert next(reader) == [f"accel_{i}" for i in range(1, 13)]
        data = np.array(list(reader), dtype=int)
    assert data.shape == (6200, 12)
    assert sorted(key) == list(range(1, 13))
    for position, logger in enumerate(key):
        assert manifest["source"][logger - 1] == order[position]
    gaps, persons, sets = [], set(), set()
    for r in records:
        name, subject = r["set_id"], r["participant_id"]
        if subject == target["participant_id"] and name != selected:
            continue
        with h5py.File(io.BytesIO(archive.read("sets/" + name + ".h5")), "r") as h:
            meta = h["metadata"].attrs
            assert meta["imu_fs_hz"] == 100 and subject == meta["participant_id"]
            assert meta["set_id"] == name
            col = h["imu_data/sensor_names"].asstr()[:].tolist()
            v = h["imu_data/accel"][:]
            if name == selected:
                assert v.shape[0] == 6513 and meta["lifts_total"] == 5
                for field in ("accel", "gyro"):
                    a = h["imu_data/" + field][:, :, :][:, [col.index(x) for x in order]]
                    assert np.isfinite(a).all() and np.all(a.std(axis=0) > 0)
                for pos, logger in enumerate(key):
                    t = manifest["starts"][logger - 1]
                    assert 0 <= t <= 313
                    signal = v[t:t + len(data), col.index(order[pos])]
                    np.testing.assert_array_equal(bins(signal), data[:, logger - 1])
                continue
            for side in ("left", "right"):
                leg = v[:, [col.index(anatomy[side, j]) for j in ("hip", "knee")]]
                m = np.linalg.norm(leg.astype(float), axis=-1)
                if not np.isfinite(m).all() or (m.std(axis=0) == 0).any():
                    continue
                rms = np.sqrt(np.mean(np.diff(bins(leg), axis=0) ** 2, axis=0))
                gaps.append(float(rms[1] - rms[0]))
                persons.add(subject)
                sets.add(name)
    print("First eligible set", selected, "export matches", data.size, "wiring entries", len(key))
    print("Independent calibration", len(persons), "lifters", len(sets), "sets",
          sum(x > 0 for x in gaps), "of", len(gaps), "legs with positive shank minus thigh RMS")
    print("RMS gap in percentile bins, minimum / median / maximum", np.percentile(gaps, [0, 50, 100]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("task", type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.archive) as z:
        check(z, args.task)
