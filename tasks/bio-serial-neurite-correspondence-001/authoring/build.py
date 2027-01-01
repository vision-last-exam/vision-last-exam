"""Build and audit endpoint correspondences from SNEMI3D training TIFFs."""

import hashlib, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import label, distance_transform_edt, find_objects


def read(p, sha):
    assert hashlib.sha256(p.read_bytes()).hexdigest() == sha
    with Image.open(p) as im:
        arr = []
        for i in range(100):
            im.seek(i)
            arr.append(np.asarray(im).copy())
    return np.stack(arr)


def paths(l):
    # Require a single uninterrupted interior profile. Restrict the search to
    # the instance bounding box but keep one pixel of background on each edge.
    for i, (sl) in enumerate(find_objects(l), 1):
        if sl is None or sl[0] != slice(0, len(l)):
            continue
        if any(s.start == 0 or s.stop == l.shape[k] for k, s in enumerate(sl) if k):
            continue
        m = (
            l[:, sl[1].start - 1 : sl[1].stop + 1, sl[2].start - 1 : sl[2].stop + 1]
            == i
        )
        if not np.all(np.any(m[:-1] & m[1:], axis=(1, 2))):
            continue
        if not all(
            label(a)[1] == 1 and distance_transform_edt(a).max() >= 5 for a in m
        ):
            continue
        yield i, m, sl


def save(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(d, indent=2) + "\n").encode())


def build(raw, labels, t):
    r = read(raw, "7a933c81c882bc111f7098953a6e1d9061c88ea36bcad2c11dbddd95d961af7b")
    l = read(labels, "589a18386dd759d0dbf81d3d0d76a0b59a2bcf5c3b55f0ca96c5eda6839194d0")
    rng = np.random.default_rng(7142003)
    manifest = {}
    gt = {}
    for field, z, x, y in [
        ("northwest", 0, 0, 0),
        ("center", 40, 256, 256),
        ("southeast", 81, 512, 512),
    ]:
        d = t / "environment/assets" / field
        d.mkdir(parents=True, exist_ok=True)
        slab = np.s_[z : z + 19, y : y + 512, x : x + 512]
        lab = l[slab]
        for j, img in enumerate(r[slab]):
            Image.fromarray(img).save(d / f"{j:02d}.png")
        maps = []
        for j in [0, 18]:
            ids = np.unique(lab[j])
            ids = ids[ids != 0]
            lut = np.zeros(int(l.max()) + 1, np.uint16)
            lut[ids] = rng.choice(np.arange(1000, 65000), len(ids), replace=False)
            Image.fromarray(lut[lab[j]]).save(d / f"anchor-{j:02d}.png")
            maps.append(lut)
        rows = {}
        for k, (i, m, sl) in enumerate(paths(lab)):
            dist = distance_transform_edt(m[9])
            v, u = np.unravel_index(dist.argmax(), dist.shape)
            a, b = int(u + sl[2].start - 1), int(v + sl[1].start - 1)
            assert lab[9, b, a] == i
            rows[a, b] = [int(p[i]) for p in maps]
        manifest[field] = {}
        for a, b in sorted(rows):
            q = f"P{len(gt) + 1:03d}"
            manifest[field][q] = [a, b]
            gt[q] = rows[a, b]
        print(field, len(rows))
    save(t / "environment/assets/manifest.json", manifest)
    save(t / "tests/gt.json", gt)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
