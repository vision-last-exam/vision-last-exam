"""Rebuild from a read-only cache of Internet Archive JP2s, without a solver."""

import argparse
import hashlib
import json
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.optimize import linear_sum_assignment


ITEM = "handbookofmathem00abra"
URL = f"https://archive.org/download/{ITEM}/{ITEM}_jp2.zip/{ITEM}_jp2%2F{ITEM}_" + "{:04d}.jp2"
# Leaf -> SHA256, five native (left, top) crop origins, first to last.
RECORDS = {
    161: ("03720faedb793833c78c8b2d4151ffd9191824e2b368e16f7a0f261d8a01581d",
          [(1591, 492), (1590, 1065), (1590, 1635), (1591, 2204), (1592, 2774)]),
    163: ("8220cdd96e071e9632eb4dcd15eeb85a2ae2e9c1db99b59c1dd5cdb87cf0c693",
          [(1604, 466), (1603, 1034), (1602, 1603), (1601, 2171), (1601, 2739)]),
    164: ("8bd8d82acd5fd2f4f75176b988a1bfb1cc8a4a6e70799495ab9a7839c4ba5278",
          [(1720, 545), (1719, 1113), (1718, 1681), (1717, 2249), (1717, 2817)]),
    165: ("4e74227be0c4dee273c60122ae673042f1de2891cb916d6a85e7e5801f93a6a1",
          [(1610, 520), (1609, 1088), (1608, 1656), (1608, 2224), (1609, 2792)]),
}


def originals(cache):
    result = []
    for leaf, (digest, origins) in RECORDS.items():
        path = cache / f"{leaf:04d}.jp2"
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Cache must contain the pinned member from {URL.format(leaf)}")
        with Image.open(path) as image:
            gray = np.asarray(image.convert("L"))
        for x, y in origins:
            crop = gray[y:y+534, x:x+96].copy()
            crop[:, :6] = crop[:, 85:] = 255  # clear aperture edges
            result.append(np.clip((170.0 - crop) / 135, 0, 1))
    return np.stack(result)


def schedule(n):
    """Rows are distinct films, columns are slots, entries are exposure numbers."""
    rng = np.random.default_rng(179406)
    for _ in range(1000):
        rows = np.arange(n)[:, None]
        for slot in range(1, 4):
            used = np.eye(n, dtype=bool)
            for a, b in combinations(rows.T, 2):
                used[a, b] = used[b, a] = True
            for _ in range(25):
                cost = rng.random((n, n)) + 100 * used[rows].any(axis=1)
                trial = linear_sum_assignment(cost)[1]
                if cost[np.arange(n), trial].max() > 1:
                    break
                extended = np.column_stack([rows, trial])
                pairs = {tuple(sorted(p)) for row in extended for p in combinations(row, 2)}
                if len(pairs) == n * slot * (slot + 1) // 2:
                    rows = extended
                    break
            if rows.shape[1] != slot + 1:
                break
        if rows.shape[1] == 4:
            return rows
    raise RuntimeError("No admissible schedule")


def build(cache, out):
    if (out / "environment/assets").exists() or (out / "tests/gt.json").exists():
        raise ValueError("Use a fresh output directory; will not overwrite assets or GT")
    raw = originals(cache)
    n = len(raw)
    rng = np.random.default_rng(179406)
    record = rng.permutation(n)
    labels = np.random.default_rng(839511).permutation(n)
    slots = schedule(n)
    # Independent exposure log, recorded before rendering. Each row's first
    # appearance gives it a public name even though no film is shown alone.
    ledger = labels[slots]
    truth = {f"P{row[0]+1:02d}": (row[1:] + 1).tolist() for row in ledger}
    (out / "tests").mkdir(parents=True, exist_ok=True)
    (out / "tests/gt.json").write_text(json.dumps(truth, sort_keys=True, indent=2) + "\n")

    # Oblique rays through pin-registered, neutral-density film positives.
    # Clear aperture edges prevent any wrapped ink entering the exposure.
    order = record[np.argsort(slots, axis=0)]
    layers = np.stack([np.roll(raw[ids], shift, axis=2)
                       for ids, shift in zip(order.T, (-1, 0, 1, 2), strict=True)])
    print("Core multiplicity 0..4:", np.bincount((layers > 0.5).sum(0).ravel()))
    transmission = np.exp(-0.68 * layers.sum(0))
    light = gaussian_filter(transmission, (0, 0.55, 0.55))
    exposed = 3 + 248 * light + rng.normal(0, 1.35, light.shape)
    assets = out / "environment/assets"
    assets.mkdir(parents=True)
    for label, values in zip(labels, exposed, strict=True):
        codes = np.clip(np.rint(values), 0, 255).astype("uint8")
        Image.fromarray(codes).save(assets / f"P{label+1:02d}.png")
    print("PNG bytes:", sum(p.stat().st_size for p in assets.iterdir()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(args.cache, args.out)
