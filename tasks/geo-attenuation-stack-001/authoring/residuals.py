"""Report nonzero bins and test whether any one legal edit improves all six panels' L1 total."""

import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

from audit import addresses, decode, read, ROOT


def stats(sheets, output=None):
    v = read(sheets)
    targets = decode()
    incident = addresses()
    deltas = [np.bincount(r[v], minlength=t.size) - t.ravel() for t, r in zip(targets, incident)]
    # The change of L1 for a single insertion is -1 on a deficit and +1
    # elsewhere; conversely for a deletion on a surplus.
    benefits = np.zeros(v.size, dtype=int)
    for d, r in zip(deltas, incident):
        benefits += np.where(v, d[r] > 0, d[r] < 0)
    best_gain = int(2 * benefits.max() - 6)
    report = dict(
        occupied=int(v.sum()),
        wrong=int(sum(np.count_nonzero(d) for d in deltas)),
        residual=int(sum(abs(d).sum() for d in deltas)),
        max_abs=int(max(abs(d).max() for d in deltas)),
        deficits=int(sum((d < 0).sum() for d in deltas)),
        surpluses=int(sum((d > 0).sum() for d in deltas)),
        exact_after_one_flip=bool(sum(abs(d).sum() for d in deltas) == best_gain),
        best_single_flip_l1_decrease=best_gain,
    )
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
        view = Image.new("RGB", (1220, 1320), "#17212d")
        draw = ImageDraw.Draw(view)
        for i, (target, delta) in enumerate(zip(targets, deltas)):
            w = target.shape[1]
            m = delta.reshape(64, w)
            q = (
                Image.fromarray((target * 3).astype(np.uint8))
                .resize((6 * w, 384), Image.Resampling.NEAREST)
                .convert("RGB")
            )
            pen = ImageDraw.Draw(q)
            for y, x in np.argwhere(m):
                pen.rectangle(
                    (6 * x, 6 * y, 6 * x + 5, 6 * y + 5), fill="#ff6738" if m[y, x] > 0 else "#00d9ef"
                )
            x = 16 if i < 3 else 433
            y = i % 3 * 430 + 14
            view.paste(q, (x, y + 24))
            draw.text(
                (x, y), f"{'ABCDEF'[i]}    {np.count_nonzero(m)} / {m.size} bins differ", fill="white"
            )
        draw.text(
            (16, 1295),
            "Cyan: too little      Orange: too much      Gray: reference count (all changes marked)",
            fill="white",
        )
        view.save(output / "residuals.png")
    return report


if __name__ == "__main__":
    for f in sorted((ROOT / "authoring/blind").glob("answer-*.json")):
        dest = Path(sys.argv[1]) / f.stem if len(sys.argv) > 1 else None
        print(f.name, stats(json.loads(f.read_text())["sheets"], dest))
