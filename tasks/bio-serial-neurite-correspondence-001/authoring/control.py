from pathlib import Path
import json
from PIL import Image
import numpy as np
from propagate import flows, major, predict_votes, labels_at

t = Path(__file__).resolve().parents[1]
d = t / "environment/assets"
manifest = json.loads((d / "manifest.json").read_bytes())
gt = json.loads((t / "tests/gt.json").read_bytes())
for field, pts in manifest.items():
    raw = [np.array(Image.open(d / field / f"{i:02d}.png")) for i in range(19)]
    masks = [
        (i, np.array(Image.open(d / field / f"anchor-{i:02d}.png"))) for i in [0, 18]
    ]
    xy = np.array(list(pts.values()))
    truth = np.array([gt[p] for p in pts])
    direct = np.stack([labels_at(m, xy) for _, m in masks], axis=1)
    pred = major(predict_votes(flows(raw), masks, 9, xy))[0].T
    for tag, a in [("fixed", direct), ("flow", pred)]:
        print(
            field,
            tag,
            len(pts),
            np.sum(np.all(a == truth, axis=1)),
            np.sum(a == truth),
            [q for q, row in zip(pts, a == truth) if not row.all()],
            flush=True,
        )
