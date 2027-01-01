"""Re-read the unabridged CTF recordings and compare rotations against explicit ideal twin operators."""

from pathlib import Path
from zipfile import ZipFile
import numpy as np
import sys, json, itertools
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import label


def array(z, name, n):
    (key,) = [f for f in z.namelist() if f.endswith("/SA540_surface_" + name + ".ctf")]
    with z.open(key) as data:
        for line in data:
            if line.startswith(b"Phase\tX\tY"):
                break
        a = np.loadtxt(data, usecols=(0, 5, 6, 7))
    assert len(a) == n * n
    return a.reshape(n, n, 4)


def verify(root, out):
    m = json.loads((out / "registration.json").read_text())
    T = np.array(m["affine"])
    s = R.from_quat(m["stage_xyzw"])
    z = ZipFile(next(root.glob("*.zip")))
    hot = array(z, "true-austenite", 349)
    commercial = array(z, "reconstructed", 1166)
    y, x = np.mgrid[55:294, 55:294].reshape(2, -1)
    true = hot[y, x]
    r = R.from_euler("ZXZ", true[:, 1:], degrees=True)
    uv = np.c_[x, y, np.ones(len(x))] @ T
    axes = np.array([[1, 1, 1], [1, 1, -1], [1, -1, 1], [-1, 1, 1]]) / np.sqrt(3)
    twins = R.from_rotvec(axes * np.pi / 3)
    ideal = R.create_group("O")
    bank = np.vstack([(g * twins).as_quat() for g in ideal])
    tree = cKDTree(np.vstack([bank, -bank]))

    def metric(dx, dy):
        i, j = np.rint((uv + np.array([dx, dy])) / 0.3).astype(int).T
        data = commercial[j, i]
        good = (true[:, 0] == 1) & (data[:, 0] == 3)
        d = r.inv() * s * R.from_euler("ZXZ", data[:, 1:], degrees=True)
        dist = tree.query(d.as_quat())[0]
        return np.where(good, 4 * np.arcsin(dist / 2) * 180 / np.pi, 999)

    def rank(dist, theta):
        cc, n = label((dist <= theta).reshape(239, 239))
        size = np.bincount(cc.ravel())[1:]
        order = np.argsort(-size)[:5] + 1
        return [
            [
                int(size[p - 1]),
                float(x[cc.ravel() == p].mean()),
                float(y[cc.ravel() == p].mean()),
            ]
            for p in order
        ]

    dist = metric(0, 0)
    print(
        "valid",
        sum(dist < 999),
        "twin-related",
        sum(dist <= 5),
        "near cutoff",
        sum(abs(dist - 5) < 0.05),
        flush=True,
    )
    goldfile = (
        (out / "gt.json")
        if (out / "gt.json").is_file()
        else out.parent / "tests/gt.json"
    )
    gt = json.loads(goldfile.read_text())
    best = rank(dist, 5)
    print("independent", best[:3], flush=True)
    assert np.allclose(best, m["largest"][:5])

    ref = (dist <= 5).reshape(239, 239)
    saved = np.array([list(x) for x in gt["mask"]]) == "1"
    assert np.array_equal(ref, saved)

    def dice(q):
        return round(float(2 * (q & ref).sum() / (q.sum() + ref.sum())), 6)

    print("components", label(ref)[1])
    from scipy.ndimage import shift

    for offset in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (0, 2), (2, 0)]:
        print(
            "hot shift",
            offset,
            dice(shift(ref, offset, order=0, mode="constant", cval=0)),
        )
    for theta in [4, 4.5, 5, 5.5, 6]:
        print("threshold", theta, dice((dist <= theta).reshape(239, 239)))
    for radius in [0.25, 0.5, 1.0]:
        perturbations = []
        for dx, dy in [(radius, 0), (-radius, 0), (0, radius), (0, -radius)]:
            other = (metric(dx, dy) <= 5).reshape(239, 239)
            perturbations.append(dice(other))
        print("cold shift", radius, perturbations)
    from PIL import Image

    base = out.parent / "environment/assets"
    if not base.is_dir():
        base = out / "assets"
    with Image.open(base / "survey.png") as im:
        samples = np.asarray(im)
    yy, xx = np.mgrid[:349, :349]
    keep = (xx % 4 == 0) & (yy % 4 == 0) & (hot[..., 0] == 1)
    assert np.array_equal(samples[:, :349] > 0, keep)
    aa = R.from_euler("ZXZ", hot[..., 1:][keep], degrees=True)
    raw = np.stack(np.hsplit(samples, 3), axis=2).astype(float)
    bb = R.from_euler("ZXZ", (raw[keep] - 1) / 100, degrees=True)
    worst = np.degrees((aa.inv() * bb).magnitude()).max()
    print("sample count and maximum angle quantization error", int(keep.sum()), worst)
    assert worst < 0.016


if __name__ == "__main__":
    verify(
        Path(sys.argv[1]),
        Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent,
    )
