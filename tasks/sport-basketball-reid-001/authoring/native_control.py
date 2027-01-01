"""Measure the long-gap appearance ambiguity before thumbnail encoding."""

import io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

t = Path(__file__).resolve().parents[1]
native = Path(sys.argv[1])
g = json.loads((t / "tests/gt.json").read_bytes())
tr = json.loads((native / "tests/gt.json").read_bytes())
assets = native / "environment/assets"
public = t / "environment/assets"
raw = {}
compressed = {}
for name, boxes in g["redactions"].items():
    p = Path(name)
    row = g["positioned_sizes"].get(name) or g["overlaps"][p.stem]
    im = Image.open(assets / p.with_suffix(".png")).convert("L")
    assert im.size == (row["width"], row["height"])
    for box in boxes:
        im.paste(80, tuple(box))
    raw[p.stem] = np.array(im)
    f = im.convert("F")
    if row.get("mirrored"):
        f = f.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    x, y = row["phase_x"] / 8, row["phase_y"] / 8
    q = f.resize(
        (79, f.height),
        Image.Resampling[row["kernel_x"].upper()],
        box=(x, 0, f.width - 0.5 + x, f.height),
    )
    q = q.resize(
        (79, 97),
        Image.Resampling[row["kernel_y"].upper()],
        box=(0, y, 79, f.height - 0.5 + y),
    )
    buf = io.BytesIO()
    Image.fromarray(
        np.rint(30 + 0.75 * np.asarray(q)).clip(0, 255).astype("uint8")
    ).save(buf, format="JPEG", quality=94)
    assert buf.getvalue() == (public / name).read_bytes(), name
    im = Image.open(public / name)
    if row.get("mirrored"):
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    compressed[p.stem] = np.clip((np.asarray(im, float) - 30) / 0.75, 0, 255)
print("Re-encoded all", len(raw), "assets byte for byte")
groups = [{}, {}]
for clip, steps in sorted(tr["clips"].items()):
    group = groups[int(clip == "clip_05")]
    for lab in steps["frame_1"]["players"]:
        key = (
            tr["roster"][clip][lab]
            if clip in ("clip_02", "clip_03", "clip_04")
            else lab
        )
        names = group.setdefault(key, [])
        names.append(lab if lab.startswith("U") else f"{clip}_0_{lab}")
        for idx in range(1, 5):
            rec = steps[f"frame_{idx}"]
            stem = rec["players"][lab]
            frame = rec["snapshot"]
            assert frame == g["order"][clip][f"frame_{idx}"]
            names.append(stem if stem.startswith("U") else f"{frame}_{stem}")
assert sorted(
    n for group in groups for files in group.values() for n in files
) == sorted(raw)
for k, row in g["overlaps"].items():
    group = groups[int(row["frame"] in ["clip_05", *g["order"]["clip_05"].values()])]
    assert any(
        k in names
        and (g["final_lineup"][id_] if group is groups[1] else id_) == row["player"]
        for id_, names in group.items()
    ), k


def descriptor(a, bands=4, bins=16):
    h, w = a.shape
    u = (np.arange(w) + 0.5) / w
    a = a[:, (u >= 5 / 24) & (u < 19 / 24)]
    return np.concatenate(
        [
            np.sqrt(np.histogram(z, bins=bins, range=(0, 256))[0] / z.size)
            for z in np.array_split(a, bands)
        ]
    )


for tag, images in [("native", raw), ("encoded", compressed)]:
    for bands, bins in [(4, 16), (4, 8), (4, 32), (3, 16), (5, 16)]:

        def profiles(group):
            return np.stack(
                [
                    np.mean(
                        [descriptor(images[n], bands, bins) for n in files[-5:]], axis=0
                    )
                    for files in group.values()
                ]
            )

        a, b = map(profiles, groups)
        cost = ((a[:, None] - b[None, :]) ** 2).sum(-1)
        i, j = linear_sum_assignment(cost)
        found = {list(groups[1])[y]: list(groups[0])[x] for x, y in zip(i, j)}
        print(
            tag,
            bands,
            bins,
            sorted(k for k in found if found[k] != g["final_lineup"][k]),
        )
