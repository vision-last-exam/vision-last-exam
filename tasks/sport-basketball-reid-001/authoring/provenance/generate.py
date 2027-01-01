import json
from pathlib import Path

import numpy as np
from PIL import Image

P = Path("sport-basketball-reid-001")
out = P / "environment" / "assets"
a = np.loadtxt("raw/UVY/basketball_V04/gt/gt.txt", delimiter=",")
rng = np.random.default_rng(42726)
trials = []
g = {}
selected = [(109, 15), (199, 15), (298, 21), (397, 24), (604, 21)]
for i, (start, step) in enumerate(selected, 1):
    name = f"clip_{i:02d}"
    frames = []
    outg = {}
    anchor = {}
    n = 0
    for j, f in enumerate(range(start, start + step * 5, step)):
        b = a[(a[:, 0] == f) & (a[:, 7] == 1)]
        if start in (298, 397):
            b = b[b[:, 1] != 6]
        im = Image.open(f"frames/f{(f - 1) // 3 + 1:04d}.jpg").convert("RGB")
        order = rng.permutation(len(b))
        proposals = []
        mapping = {}
        for k, ix in enumerate(order):
            _, identity, x, y, w, h, *_ = b[ix]
            label = chr(65 + k)
            l, t, r, bb = map(round, [x, y + h * 0.25, x + w, y + h])
            crop = im.crop((l, t, r, bb))
            assert min(crop.size) >= 10 and crop.size[1] >= 18
            # Player's head and its upper-neck margin are cropped away. Handle overlapping
            # player heads if they enter this body's crop, but preserve original pixels elsewhere.
            for z in a[(a[:, 0] == f) & np.isin(a[:, 7], [1, 4])]:
                if z[1] == identity:
                    continue
                hx, hy, hw, hh = z[2:6]
                c0 = max(l, round(hx + 0.20 * hw))
                c1 = min(r, round(hx + 0.80 * hw))
                d0 = max(t, round(hy))
                d1 = min(bb, round(hy + 0.22 * hh))
                if c1 > c0 and d1 > d0:
                    from PIL import ImageDraw

                    ImageDraw.Draw(crop).rectangle(
                        (c0 - l, d0 - t, c1 - l - 1, d1 - t - 1), fill=(127, 127, 127)
                    )
            fname = f"{name}_{j}_{label}.png"
            crop.save(out / fname)
            proposals.append(
                {
                    "label": label,
                    "location_xy": [float(x + w / 2), float(y + h * 0.8)],
                    "crop": fname,
                }
            )
            mapping[int(identity)] = label
        frames.append({"proposals": proposals})
        if j == 0:
            anchor = mapping
        else:
            outg[f"frame_{j}"] = {
                label: mapping[identity] for identity, label in anchor.items()
            }
    trials.append({"id": name, "frames": frames})
    g[name] = outg
(out / "proposals.json").write_text(json.dumps({"trials": trials}, indent=2) + "\n")
(P / "tests" / "gt.json").write_text(json.dumps({"clips": g}, indent=2) + "\n")
