"""Test other measured directions before reading their programmed values.

With two arguments extract from the original MAT files. With one argument
read that cache and the task PNGs, then report both frequency estimates.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    ('reverseA', 'HumanHand_04_Distal.mat', '6b55a030c49e4db9e2f7f975223049bb'),
    ('reverseB', 'HumanHand_02_Proximal.mat', 'e949a888284d955bf5df9c0ed10b1be5'),
    ('slowA', 'HumanHand_01_Distal.mat', 'be2a7c1fd0bce4812a6f87bcbe118ea9'),
    ('slowB', 'HumanHand_01_Proximal.mat', '533c79562603e4f5961cfa34960f737b'),
]


def extract(src, out):
    import h5py
    out.mkdir(exist_ok=True, parents=True)
    for key, name, checksum in SOURCES:
        file = src / name
        assert hashlib.md5(file.read_bytes()).hexdigest() == checksum
        with h5py.File(file, "r") as h:
            assert h["fs"][0, 0] == 125000
            p = h["measurementLocations"][...].T * 1000
            ref = h["ref"][...].astype("f")
            y = h["y"][...].astype("f")
        start = np.argmax(ref > -.09, axis=1)
        missing = np.argwhere(~(ref > -.09).any(axis=1))
        indices = start[:, None, :] + np.arange(22500)[None, :, None]
        samples = np.take_along_axis(y, indices, axis=1)
        np.savez(out / (key + '.npz'), points=p, wave=samples.mean(0), missing=missing)


def from_cache(path):
    from scipy.signal import resample_poly
    with np.load(path) as z:
        points = z["points"]
        missing = z["missing"].tolist()
        vel = resample_poly(z["wave"], 1, 25, axis=0)
    points -= points.mean(axis=0)
    basis = np.linalg.eigh(points.T @ points)[1][:, ::-1]
    basis[:, 0] *= np.sign(basis[1, 0])
    basis[:, 1] *= np.sign(basis[0, 1])
    x, y = np.rint((points @ basis)[:, :2]).astype(int).T
    assert len(set(zip(x, y))) == len(x)
    order = np.lexsort((x, y))
    pix = np.clip(32768 + np.rint(vel * 1e6), 1, 65535).astype("uint16")
    series = (x[order], y[order], (pix[:, order].astype(float) - 32768) * 1e-6)
    return series, missing


def symmetric_velocity(x, y, raw):
    from scipy.signal import butter, sosfiltfilt
    from compute import arrival
    # Use the same moving axis as the submitted solver.
    t = np.arange(len(raw)) / 5
    filt = butter(2, [80, 850], fs=5000, btype="bandpass", output="sos")
    v = sosfiltfilt(filt, raw, axis=0)
    envelope = abs(v) / np.maximum(1e-5, np.median(abs(v), axis=0))
    weights = np.clip(envelope - 2, 0, 6) ** 2
    weights /= weights.sum(0).clip(1) ** .6
    _, vx, t0 = arrival(t, x, weights)
    dx = x[None, :] - ((t - t0) * vx)[:, None]
    line = np.polyfit(x, y, 1, w=(weights * (abs(dx) < 14)).sum(0))
    side = y - np.polyval(line, x)
    # Even spatial weight, signed velocity, no lateral moment.
    scaled = np.clip(-raw / np.maximum(1e-5, np.median(abs(raw), axis=0)), -8, 8)
    window = np.exp(-.5 * ((dx / 14)**2 + (side / 14)**2))
    signal = (scaled * window).sum(1)
    return abs(np.fft.rfft(signal, n=10000)), 2000 * abs(vx) / np.ptp(x)


def check(out):
    sys.path.insert(0, str(ROOT / "solution"))
    from compute import identify, read
    inputs = {"released": [read(ROOT / "environment/assets", key) for key in "AB"]}
    missing = {}
    for name in ("reverse", "slow"):
        inputs[name] = []
        for key in "AB":
            data, missing[name + key] = from_cache(out / (name + key + ".npz"))
            inputs[name].append(data)
    scores = {}
    for name, pair in inputs.items():
        field, _ = identify(pair)
        (a, low), (b, low2) = [symmetric_velocity(*x) for x in pair]
        # Evaluate the symmetric return at twice each candidate stroke frequency.
        i = np.arange(len(a) // 2)
        mask = i / 2 >= max(low, low2)
        energy = a[2 * i] * b[2 * i]
        f = int(i[mask][np.argmax(energy[mask])]) / 2
        scores[name] = dict(original=field, symmetric_hz=f)
    return dict(records=scores, missing_triggers=missing)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        extract(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        print(json.dumps(check(Path(sys.argv[1])), indent=2))
