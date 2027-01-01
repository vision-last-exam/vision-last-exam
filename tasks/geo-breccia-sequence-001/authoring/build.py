"""Rebuild from the full extracted U1557D series of comparison plates."""

import hashlib
import json
from pathlib import Path
import re
import sys

from PIL import Image
import numpy as np


def index(root):
    items = [
        p
        for p in root.rglob("390-U1557D-*R-*.jpg")
        if re.fullmatch(r"390-U1557D-\d+R-\d+\.jpg", p.name)
    ]
    return sorted(
        items, key=lambda p: hashlib.sha256(("plate|" + p.stem).encode()).hexdigest()
    )


def intervals(image):
    # The plate's vertical plot spans 0 to 1.5 m across 5,760 rows.
    outer = image.convert("L").crop((574, 1648, 1148, 7408))
    gray = np.asarray(outer)
    keep = (gray[:, 4:-4] < 14).sum(1) < 9
    edges = np.flatnonzero(np.diff(np.r_[False, keep, False].astype(int)))
    for start, end in edges.reshape(-1, 2):
        n = (end - start) // 704
        for i in range(n):
            y = int((start + end - n * 704) // 2 + i * 704)
            # White specimen tags can cover almost the entire circumference.
            if ((gray[y : y + 704] > 227).mean(1) > 0.65).sum() < 20:
                yield y + 1648


def main(root, out):
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=False)
    paths = index(root)
    assert len(paths) == 64
    book = {}
    wanted = []
    for i, path in enumerate(paths, 1):
        with Image.open(path) as image:
            assert image.size == (2000, 7600)
            w = image.crop((574, 1648, 1148, 7408)).convert("L")
            w.resize((287, 2880), Image.Resampling.LANCZOS).save(
                assets / f"core_{i:02}.webp", quality=75, method=5
            )
            book[i] = path.name
            if path.name.split("-")[2] not in ("5R", "6R"):
                continue
            runs = list(intervals(image))
            if len(runs) < 2:
                continue
            for y in runs:
                a = (
                    image.crop((1268, y, 1555, y + 704))
                    .convert("L")
                    .resize((144, 352), Image.Resampling.LANCZOS)
                )
                key = hashlib.sha256(f"half|{path.name}|{y}".encode()).hexdigest()
                r = int(key[-1], 16) % 2
                if r:
                    a = a.transpose(Image.Transpose.ROTATE_180)
                wanted.append((key, i, y, r, a))
    assert len(wanted) == 18
    trays = {}
    trace = []
    for j, (_, i, y, r, a) in enumerate(sorted(wanted), 1):
        a.save(assets / f"face_{j}.png")
        trays.setdefault(i, []).append((y, j, r))
        trace.append([book[i], y, y + 703, r])
    rows = [
        [i, *[v for y, j, r in sorted(lst) for v in (j, r)]]
        for i, lst in sorted(trays.items())
    ]
    (out / "gt.json").write_text(json.dumps({"trays": rows}) + "\n")
    (out / "source_rows.json").write_text(json.dumps(book, indent=1) + "\n")
    (out / "windows.json").write_text(json.dumps(trace, indent=1) + "\n")
    print(rows, trace, sum(p.stat().st_size for p in assets.iterdir()))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
