"""Register the commercial reconstruction. Read the hot reference independently from the same surface."""

from pathlib import Path
from zipfile import ZipFile
import json
import re
import sys

import numpy as np
from PIL import Image


def read(book, part):
    (f,) = [n for n in book.namelist() if n.endswith("/SA540_surface_" + part + ".ctf")]
    data = book.read(f).decode("latin1")
    header, rest = data.split(
        "Phase\tX\tY\tBands\tError\tEuler1\tEuler2\tEuler3\tMAD\tBC\tBS", 1
    )
    x, y = map(int, re.findall(r"[XY]Cells\s+(\d+)", header))
    arr = np.fromstring(rest, sep=" ").reshape(y, x, 11)
    return arr


from scipy.ndimage import label, map_coordinates
from scipy.spatial.transform import Rotation as R
import io, itertools
import alignment as reg


def encode(r, mask, name):
    raw = r.as_euler("ZXZ", degrees=True)
    raw[:, [0, 2]] %= 360
    panel = np.rint(raw.reshape(*mask.shape, 3) * 100) + 1
    panel[~mask] = 0
    Image.fromarray(np.hstack(np.moveaxis(panel, 2, 0)).astype("uint16")).save(name)


def gap(a, b):
    delta = a.inv() * b
    operations = R.from_rotvec(
        np.array(list(itertools.product([1, -1], repeat=3))) * 60 / np.sqrt(3),
        degrees=True,
    )

    def angle(r):
        v = np.sort(abs(r.as_quat()), axis=-1)
        w = np.maximum.reduce(
            (v[:, 3], (v[:, 2] + v[:, 3]) / np.sqrt(2), v.sum(axis=-1) * 0.5)
        )
        return np.rad2deg(2 * np.arccos(w.clip(max=1)))

    return np.minimum.reduce([angle(t * delta) for t in operations])


def check_area(mask):
    lab, n = label(mask[55:294, 55:294])
    result = []
    for k in (np.argsort(-np.bincount(lab.ravel())[1:]) + 1)[:8]:
        y, x = np.where(lab == k)
        result.append([len(y), float(np.mean(x)) + 55, float(np.mean(y)) + 55])
    return result


def produce(z, hot, pub, T, stage, dest):
    d = dest / "assets"
    d.mkdir(parents=True, exist_ok=True)
    y, x = np.mgrid[0:349, 0:349]
    i, j = np.rint(np.c_[x.ravel(), y.ravel(), np.ones(x.size)] @ T / 0.3).astype(int).T
    inside = (i >= 0) & (j >= 0) & (i < 1166) & (j < 1166)
    reco = pub[j.clip(0, 1165), i.clip(0, 1165)].reshape(349, 349, -1)
    valid = (reco[..., 0] == 3) & inside.reshape(y.shape)
    central = (x >= 55) & (x < 294) & (y >= 55) & (y < 294)
    good = hot[..., 0] == 1
    target = reg.ori(hot)
    pred = stage * reg.ori(reco)
    dist = gap(target, pred).reshape(349, 349)
    viable = good & valid
    comps = check_area((dist <= 5) & viable)
    report = {
        "affine": T.tolist(),
        "stage_xyzw": stage.as_quat().tolist(),
        "largest": comps,
        "valid": int((viable & central).sum()),
    }
    print(report, flush=True)
    (dest / "registration.json").write_text(json.dumps(report, indent=2) + "\n")
    target_window = ((dist <= 5) & viable)[55:294, 55:294]
    lines = ["".join("1" if b else "0" for b in row) for row in target_window]
    (dest / "gt.json").write_text(json.dumps({"mask": lines}, indent=1) + "\n")
    encode(reg.ori(pub), pub[..., 0] == 3, d / "reconstruction.png")
    encode(target, (x % 4 == 0) & (y % 4 == 0) & good, d / "survey.png")
    bc = hot[..., 9]
    assert np.max(bc) < 256 and np.min(bc) >= 0
    Image.fromarray(np.uint8(bc)).save(d / "quality.png")
    # Approximate in-plane fit between relief contrast and the backscatter quality map.
    (src,) = [f for f in z.namelist() if f.endswith("/SA540_surface_thermal-etch.PNG")]
    thermal = np.array(Image.open(io.BytesIO(z.read(src))).convert("L"), float)
    assert thermal.shape == (2880, 2880)
    theta = np.deg2rad(1)
    a = 0.98 * np.cos(theta)
    b = 0.98 * np.sin(theta)
    vv, uu = np.mgrid[0:1396, 0:1396] / 4.0 - 0.375
    s = a * (uu - 174) + b * (vv - 174) + 175
    t = -b * (uu - 174) + a * (vv - 174) + 174
    # Remove the original scale patch and out-of-bounds borders. All views share the same target window.
    gray = map_coordinates(
        thermal, [(t + 0.5) * 2880 / 349 - 0.5, (s + 0.5) * 2880 / 349 - 0.5], order=1
    )
    gray[(t > 325) & (s < 125)] = 0
    Image.fromarray(np.uint8(np.round(gray))).save(d / "relief.png")


if __name__ == "__main__":
    source, dest = map(Path, sys.argv[1:])
    z = ZipFile(next(source.glob("*.zip")))
    hot = read(z, "true-austenite")
    cold = read(z, "child")
    pub = read(z, "reconstructed")
    # The calibration uses the exterior only. The supplied hot samples do not set the evaluation region.
    T = reg.calibration(cold, hot)
    _, stage = reg.refine(cold, hot, T)
    produce(z, hot, pub, T, stage, dest)
