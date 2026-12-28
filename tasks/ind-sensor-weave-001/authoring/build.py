"""Reproduce PNGs, filters and lane table from one unprocessed RAF exposure."""
import hashlib
import json
from pathlib import Path
import random
import sys
from urllib.request import urlopen

import numpy as np
from PIL import Image
import rawpy

URL = ("https://raw.pixls.us/getfile.php/1178/nice/"
       "Fujifilm%20-%20X-T20%20-%2014bit%2014bit%20compressed%20%283%3A2%29.RAF")
SHA = "a23045101b2912e64f154100d646c228c0d16585d21e95e0d1a006e537f7784c"
ANCHORS = [(6, 5), (5, 5), (7, 5)]


def main(cache, out):
    cache.mkdir(exist_ok=True, parents=True)
    path = cache/"1178.RAF"
    if not path.exists():
        with urlopen(URL, timeout=180) as r:
            data = r.read()
        assert hashlib.sha256(data).hexdigest() == SHA
        path.write_bytes(data)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA
    with rawpy.imread(str(path)) as raw:
        mosaic = raw.raw_image_visible.copy()
        cfa = raw.raw_colors_visible[:12, :12].copy()
        assert mosaic.shape == (4028, 6032) and raw.color_desc == b"RGBG"
        assert [cfa[y, x] for x, y in ANCHORS] == [0, 1, 2]
    targets = [(x, y) for y in range(12) for x in range(12) if (x, y) not in ANCHORS]
    rng = random.Random(10964872)
    rng.shuffle(targets)
    log = {}
    images = out/"environment/assets"
    for sub in (images, out/"tests", out/"authoring"):
        sub.mkdir(exist_ok=True, parents=True)
    # Each lane has a different read window and a bidirectional row serializer.
    for i, (x, y) in enumerate(ANCHORS + targets):
        label = "RGB"[i] if i < 3 else f"L{i-2:03}"
        a, b, d, f, g = ([0]*5 if i < 3 else
                         [rng.randint(-5, 5), rng.randint(-5, 5), rng.randint(-3, 3),
                          rng.randrange(2), rng.randrange(2)])
        index = np.arange(240)
        rows = 528 + y + 12*(index+d)
        cols = 240 + x + 12*(index[None, :] + np.array([a, b])[:, None])
        for j, flip in enumerate([f, g]):
            if flip:
                cols[j] = cols[j, ::-1]
        pixels = mosaic[rows[:, None], cols[index % 2]]
        Image.fromarray(pixels).save(images/f"{label}.png")
        log[label] = dict(x=x, y=y, band="RGB"[cfa[y, x]], first_row=int(rows[0]),
                          even_first=int(cols[0, 0]), odd_first=int(cols[1, 0]),
                          even_last=int(cols[0, -1]), odd_last=int(cols[1, -1]))
    # Derive labels from the raw addresses used in each serialized record.
    truth = {}
    for label, v in log.items():
        if label.startswith("L"):
            x, y = v["x"], v["y"]
            left = [(min(v[k+"_first"], v[k+"_last"])-240-x)//12 for k in ("even", "odd")]
            flips = [int(v[k+"_first"] > v[k+"_last"]) for k in ("even", "odd")]
            truth[label] = [x, y, *left, (v["first_row"]-528-y)//12, *flips]
    (out/"tests/gt.json").write_text(json.dumps(truth,indent=2)+"\n")
    (out/"authoring/addresses.json").write_text(json.dumps(log,indent=2)+"\n")
    print(mosaic.shape, len(truth), sum(p.stat().st_size for p in images.glob("*.png")))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
