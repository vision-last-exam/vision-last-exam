"""Re-identify each cut in the full plate set without using the build algorithm or crop log."""

from pathlib import Path
import io, sys, json
import numpy as np
from PIL import Image

task = Path(__file__).resolve().parents[1]
assets = task / "environment/assets"
series = json.loads((task / "authoring/source_rows.json").read_text())
assert len(set(series.values())) == 64
matches = []
targets = []
for i in range(1, 19):
    t = np.array(Image.open(assets / f"face_{i}.png"))
    for flag, q in enumerate([t, t[::-1, ::-1]]):
        targets.append((i, flag, q))
for k, name in series.items():
    (p,) = Path(sys.argv[1]).rglob(name)
    src = Image.open(p)
    strip = (
        src.crop((574, 1648, 1148, 7408))
        .convert("L")
        .resize((287, 2880), Image.Resampling.LANCZOS)
    )
    f = io.BytesIO()
    strip.save(f, "WEBP", quality=75, method=5)
    given = np.asarray(Image.open(assets / f"core_{int(k):02}.webp"))
    ref = np.asarray(Image.open(io.BytesIO(f.getvalue())))
    assert np.array_equal(given, ref)
    face = src.crop((1268, 1648, 1555, 7408)).convert("L")
    proj = np.asarray(face).mean(1)
    seg = np.lib.stride_tricks.sliding_window_view(proj, 704)
    for i, flag, target in targets:
        # No assumption on the crop phase. Rank every row start by coarse intensity.
        x = target.mean(1)[5:-5:7]
        loss = np.mean(((seg[:, 10:-10:14] + seg[:, 11:-9:14]) / 2 - x) ** 2, axis=1)
        for j in np.argsort(loss)[:3]:
            out = face.crop((0, int(j), 287, int(j) + 704)).resize(
                (144, 352), Image.Resampling.LANCZOS
            )
            if np.array_equal(np.asarray(out), target):
                matches.append((int(k), int(j) + 1648, i, flag))
print("Exact matches", sorted(matches))
assert len(matches) == 18
d = {}
for n, y, i, r in sorted(matches):
    d.setdefault(n, [n]).extend([i, r])
assert sorted(d.values()) == sorted(
    json.loads((task / "tests/gt.json").read_text())["trays"]
)
