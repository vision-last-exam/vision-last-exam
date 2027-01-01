"""Rebuild the anonymous IMU export and wiring key from the original recording.

Run on the author side with numpy and h5py. This does not read either video,
any estimate, or the grader. See README.md for the separate video transfer.
"""
import argparse
import csv
import json
from pathlib import Path

import h5py
import numpy as np


def percentile_bin(x):
    # Midpoint of the empirical mass assigned to each distinct value.
    ref = np.sort(x)
    l = ref.searchsorted(x, side="left")
    r = ref.searchsorted(x, side="right")
    return (50 * (l + r)) // len(ref)


def derive(h5_path, manifest, out):
    slots = [side + joint + "D" for side in "LR" for joint in "SEWHKA"]
    codes, starts = manifest["source"], manifest["starts"]
    assert sorted(codes) == sorted(slots) and len(starts) == len(slots)
    assert all(type(n) is int and 0 <= n <= 313 for n in starts)
    with h5py.File(h5_path, "r") as f:
        meta = f["metadata"].attrs
        assert meta["set_id"] == manifest["set_id"]
        assert meta["imu_fs_hz"] == 100 and meta["lifts_total"] == 5
        imu = f["imu_data"]
        names = imu["sensor_names"].asstr()[:].tolist()
        assert len(set(names)) == len(names)
        n = len(imu["time_s"]) - 313
        np.testing.assert_allclose(imu["time_s"][:], np.arange(n + 313) / 100)
        columns = []
        header = []
        for i, (code, start) in enumerate(zip(codes, starts), 1):
            sensor = names.index(code)
            v = imu["accel"][:, sensor, :].astype(np.float64)
            assert np.isfinite(v).all() and (v.std(0) > 0).all()
            v = v[start:start + n]
            magnitude = np.sqrt((v * v).sum(axis=1))
            columns.append(percentile_bin(magnitude))
            header.append(f"accel_{i}")
    out.mkdir(parents=True, exist_ok=True)
    with (out / "motion.csv").open("w", encoding="ascii", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(zip(*columns))
    truth = {"sensors": [codes.index(k) + 1 for k in slots]}
    (out / "gt.json").write_bytes((json.dumps(truth) + "\n").encode())
    print(f"{manifest['set_id']} | {len(codes)} modules | {n} samples each")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("h5", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--draw", type=Path, default=Path(__file__).with_name("draw.json"))
    args = p.parse_args()
    derive(args.h5, json.loads(args.draw.read_bytes()), args.out)
