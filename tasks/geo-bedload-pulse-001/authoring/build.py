"""Measure the first-second throughgoing pulse using every complete gate passage."""

import io, json, csv, sys, zipfile
from pathlib import Path
from collections import defaultdict
from scipy.io import loadmat
from PIL import Image
import numpy as np


def extract(d, out):
    root = out / "assets"
    root.mkdir(parents=True)
    z = zipfile.ZipFile(d / "LFRrotIma5et1p5mm41pcent.zip")
    s = loadmat(d / "LFRtrackData-05-19_fr0-865_GT.mat")["trackData"].ravel()
    assert len(s) == 866
    groups = defaultdict(list)
    for t, rows in enumerate(s):
        for row in rows:
            key = int(row[3])
            groups[key].append([t, *map(float, row[:2])])
    assert len(groups) == 141
    trace = {}
    data = []
    for label, p in groups.items():
        v = np.array(p)
        assert np.all(np.diff(v[:, 0]) == 1)
        if v[0, 1] <= 917 or v[-1, 1] >= 102:
            continue
        i, j = [np.flatnonzero(v[:, 1] < gate)[0] for gate in (917, 102)]
        if v[i, 0] >= 130:
            continue
        item = [[int(t), round(x), round(y)] for t, x, y in v[[i, j]]]
        trace[label] = item
        data.append({t: x for t, x, y in p[i:j]})
    assert len(data) == 12
    for j, key in enumerate(["in", "out"]):
        with (root / (key + ".csv")).open("w", newline="") as stream:
            w = csv.writer(stream, lineterminator="\n")
            w.writerow(["frame", "x", "y"])
            w.writerows(sorted(r[j] for r in trace.values()))
    samples = [sorted(r[t] for r in data if t in r) for t in range(13, 313, 13)]
    assert sum(map(len, samples)) == 172
    (out / "gt.json").write_text(json.dumps({"positions": samples}, indent=1) + "\n")
    (out / "cohort.json").write_text(json.dumps(trace, indent=1) + "\n")
    for start in range(0, 325, 25):
        images = []
        for t in range(start, start + 25):
            name = "rotIma5et1p5mm41pcent" + str(232000 + t) + ".tif"
            frame = Image.open(io.BytesIO(z.read(name))).convert("L")
            assert frame.size == (1019, 100)
            images.append(np.asarray(frame)[28:])
        sheet = np.concatenate(images)
        Image.fromarray(sheet).save(
            root / f"strip_{start:03d}.webp", quality=92, method=5
        )
    print(
        len(samples),
        list(map(len, samples)),
        sum(f.stat().st_size for f in root.iterdir()),
    )


if __name__ == "__main__":
    extract(*map(Path, sys.argv[1:]))
