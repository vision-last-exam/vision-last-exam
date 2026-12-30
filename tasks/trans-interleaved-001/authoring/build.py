"""Rebuild from the unmodified detached PDS image, outside the answer sandbox."""

import hashlib
import json
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SHA256 = "e65a220df60d5ca39688e84db45fed1571a267674757b41b5e0319d64cc95f90"


def build(raw_path, dest, seed):
    raw = raw_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Wrong raw observation")
    # PDS LBL specifies unsigned bytes, 16128 lines of 1648 samples, B/G/R.
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(42, 3, 128, 1648)
    out = dest / "environment" / "assets"
    out.mkdir(parents=True, exist_ok=True)
    (dest / "tests").mkdir(exist_ok=True)
    rng = random.Random(178152)
    lost = []
    for t in range(20):
        lost.append(rng.choice([1, 2] if lost and lost[-1] == 2 else [0, 1, 2]))
    ids = [(t, c) for t in range(20) for c in range(3) if c != lost[t]]
    random.Random(seed).shuffle(ids)
    record = [[0] * 3 for _ in range(20)]
    # Tie crop choices to the surviving original observations, independent of relabelling.
    default = list((t, c) for t in range(20) for c in range(3) if c != lost[t])
    random.Random(46842057).shuffle(default)
    offsets = dict(
        zip(
            default,
            (np.random.default_rng(324287).integers(-12, 13, len(ids)) * 16).tolist(),
        )
    )
    pivots = [next(item for item in default if item[1] == c) for c in range(3)]
    starts = []
    for i, (t, c) in enumerate(ids, 1):
        offset = offsets[t, c]
        starts.append(offset)
        if (t, c) in pivots:
            print("reference", i, offset)
        dst = out / f"p{i:02}.png"
        Image.fromarray(frames[11 + t - c, c, :, 302 + offset : 1326 + offset]).save(
            dst, compress_level=0
        )
        os.utime(dst, (1609459200, 1609459200))
        record[t][c] = i
    (dest / "tests/gt.json").write_text(
        json.dumps({"slots": record, "offsets": starts}, indent=2) + "\n"
    )


if __name__ == "__main__":
    build(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        int(sys.argv[3]) if len(sys.argv) > 3 else 46842057,
    )
