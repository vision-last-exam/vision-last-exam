"""Recreate the public velocity maps from the two unmodified laser scans."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


FILES = {
    "A": ("HumanHand_04_Proximal.mat", "0deec2391989963ec9324e5692e180b9"),
    "B": ("HumanHand_02_Distal.mat", "b71fe5ebddc9a04d776d8ffebb497292"),
}


def extract(root, key):
    import h5py
    name, md5 = FILES[key]
    file = root / name
    if hashlib.md5(file.read_bytes()).hexdigest() != md5:
        raise ValueError(name)
    with h5py.File(file, "r") as data:
        assert data["fs"][0, 0] == 125000
        points = data["measurementLocations"][...].T * 1000
        y = data["y"][...].astype("f")
        ref = data["ref"][...].astype("f")
    start = np.argmax(ref > -.09, axis=1)
    # B, repetition 2, site 70 (zero-based) has a flat reference. The
    # first-crossing convention leaves this trace at sample zero.
    missing = np.argwhere(~(ref > -.09).any(axis=1)).tolist()
    assert missing == ([[1, 70]] if key == "B" else [])
    index = start[:, None, :] + np.arange(22500)[None, :, None]
    raw = np.take_along_axis(y, index, axis=1)
    return points, raw


def laser(root, key, repetition=None):
    from scipy.signal import resample_poly
    points, raw = extract(root, key)
    wave = raw.mean(0) if repetition is None else raw[repetition]
    vel = resample_poly(wave, 1, 25, axis=0)
    points -= points.mean(axis=0)
    basis = np.linalg.eigh(points.T @ points)[1][:, ::-1]
    # Orient the long axis toward the fingertip and fix the transverse sign.
    basis[:, 0] *= np.sign(basis[1, 0])
    basis[:, 1] *= np.sign(basis[0, 1])
    x, y = np.rint((points @ basis)[:, :2]).astype(int).T
    return x, y, np.clip(32768 + np.rint(vel * 1e6), 1, 65535).astype("uint16")


def rebuild(source, target):
    target.mkdir(exist_ok=True, parents=True)
    for key in FILES:
        x, y, vel = laser(source, key)
        assert len(set(zip(x, y))) == 298
        frames = np.zeros((900, 151, 230), dtype=np.uint16)
        frames[:, y + 70, x + 110] = vel
        for i, block in enumerate(np.split(frames, 5)):
            sheet = block.reshape(12, 15, 151, 230).transpose(0, 2, 1, 3)
            Image.fromarray(sheet.reshape(1812, 3450)).save(
                target / f"{key}{i}.png", compress_level=5)
    # Signed speeds come from the controller conditions in the filenames.
    # The README specifies transverse speed in m/s and peak-to-peak width in m.
    key = {"A": -4, "B": 2, "hz": 2.5 / (2 * .02)}
    (target / "gt.json").write_bytes((json.dumps(key, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    rebuild(Path(sys.argv[1]), Path(sys.argv[2]))
