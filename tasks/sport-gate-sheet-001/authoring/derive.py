"""Rebuild the physical record and infer its anonymization from the original sensor streams."""
import csv
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt

OFFSETS = np.arange(-150, 151, 10)
HEADER = ["row", "column", *map(str, OFFSETS)]

UP = np.array([0., 0., 1.])
DIRECTIONS = np.array([1, 1, -1, -1, 1, 1, -1])


def read(path, keys):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        it = csv.reader(f)
        names = next(it)
        js = [names.index(k) for k in keys]
        return np.array([[float(r[j]) for j in js] for r in it])


def frames_of_reference(markers):
    origin = markers.mean(1)
    # Least-squares planes through the time-median surveyed corners.
    norm = np.linalg.svd(markers - origin[:, None], full_matrices=False)[2][:, -1]
    norm *= (np.sign(norm[:, 0]) * DIRECTIONS)[:, None]
    right = np.cross(norm, UP)
    right /= np.linalg.norm(right, axis=1, keepdims=True)
    up = np.cross(right, norm)
    return origin, np.stack([norm, right, up], axis=1)


def read_raw(folder):
    label = "flight-13p-trackRATM.csv"
    pos = read(folder / ("mocap_" + label), ["timestamp", "drone_x", "drone_y", "drone_z"])
    markers = read(folder / ("gate_corners_" + label), ["timestamp"] + [
        f"gate{g}_marker{m}_{a}" for g in range(1, 8) for m in range(1, 5) for a in "xyz"])
    assert np.isfinite(pos).all() and np.isfinite(markers).all()
    assert np.array_equal(pos[:, 0], markers[:, 0]) and (np.diff(pos[:, 0]) > 0).all()
    return pos, markers[:, 1:].reshape(-1, 7, 4, 3)


def polygon(markers):
    origin, axes = frames_of_reference(markers)
    local = (markers - origin[:, None]) @ axes.transpose(0, 2, 1)
    angles = np.arctan2(local[:, :, 2], local[:, :, 1])
    return markers[np.arange(7)[:, None], np.argsort(angles, axis=1)]


def survey(markers):
    c, axes = frames_of_reference(markers)
    return [{
        "gate": j + 1, "center": c[j].round(6).tolist(),
        "forward": axes[j, 0].round(8).tolist(), "rim": vertices.round(6).tolist()
    } for j, vertices in enumerate(polygon(markers))]


def passages(pos, markers):
    origin, axes = frames_of_reference(markers)
    hits = []
    for j, (rim, c, frame) in enumerate(zip(polygon(markers), origin, axes)):
        corners = ((rim - c) @ frame.T)[:, 1:]
        edges = np.roll(corners, -1, axis=0) - corners
        local = (pos[:, 1:] - c) @ frame.T
        d = local[:, 0]
        for k in np.flatnonzero((d[:-1] < 0) & (d[1:] >= 0)):
            a = -d[k] / (d[k+1] - d[k])
            pt = local[k, 1:] + a * (local[k+1, 1:] - local[k, 1:])
            rel = pt - corners
            signed = (edges[:, 0]*rel[:, 1] - edges[:, 1]*rel[:, 0])
            if np.all(signed > 0):
                hits.append((pos[k, 0] + a*(pos[k+1, 0] - pos[k, 0]), j))
    times, gates = zip(*sorted(hits))
    assert list(gates) == list(range(7))*8 + [0]
    return np.array(times)


def measured(folder, course):
    pos, corners = read_raw(folder)
    name = "imu_flight-13p-trackRATM.csv"
    imu_path = folder / "ros2bag_dump" / name
    if not imu_path.exists():
        imu_path = folder / name
    imu = read(imu_path, ["timestamp", "gyro_z"])
    assert np.isfinite(imu).all() and (np.diff(imu[:, 0]) > 0).all()
    # Source timestamps are integer microseconds. Subtract the origin first.
    pos[:, 0] -= imu[0, 0]
    imu[:, 0] -= imu[0, 0]
    markers = np.median(corners, axis=0)
    assert survey(markers) == course["gates"]
    t = passages(pos, markers)
    grid = np.arange(0, imu[-1, 0] + 1, 2000)
    rate = np.interp(grid, imu[:, 0], imu[:, 1])
    sos = butter(4, [20, 40], btype="bandpass", fs=500, output="sos")
    signal = sosfiltfilt(sos, rate)
    sample_at = t[:-1, None] + 20000 + 1000*OFFSETS
    assert grid[0] < sample_at.min() and sample_at.max() < grid[-1]
    values = np.rint(1000*np.interp(sample_at, grid, signal)).astype(int)
    print(len(pos), "positions,", len(imu), "gyro samples,", len(t), "passages including finish")
    print("Shortest interval (ms)", np.min(np.diff(t))/1000)
    print("Distinct traces", len(np.unique(values, axis=0)))
    return values.reshape(8, 7, -1), t


def identify(records, sheet):
    # Look up each real snippet before consulting the scoring key.
    with sheet.open(encoding="ascii", newline="") as f:
        rows = csv.reader(f)
        assert next(rows) == HEADER
        raw = [list(map(int, cells)) for cells in rows]
    assert len(raw) == 56
    lookup = {tuple(samples): (i, j) for i, j, *samples in raw}
    assert len(lookup) == 56
    coords = np.array([[lookup[tuple(trace)] for trace in lap] for lap in records])
    ri, ci = coords[:, 0, 0], coords[0, :, 1]
    assert (coords[:, :, 0] == ri[:, None]).all() and (coords[:, :, 1] == ci).all()
    assert sorted(ri) == list(range(1, 9)) and sorted(ci) == list(range(1, 8))
    return {"rows": ri.tolist(), "columns": ci.tolist()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv_raw", type=Path)
    args = ap.parse_args()
    task = Path(__file__).resolve().parents[1]
    assets = task / "environment/assets"
    values, _ = measured(args.csv_raw, json.loads((assets / "course.json").read_bytes()))
    labels = identify(values, assets / "sheet.csv")
    assert labels == json.loads((task / "tests/gt.json").read_bytes())
    print("Every sample agrees. Both orders recovered from measurements.")
