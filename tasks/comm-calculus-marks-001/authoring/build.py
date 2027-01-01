"""From the unmodified release files, build two native-resolution views."""

import io
import json
from pathlib import Path
import re
import sys
import zipfile
from PIL import Image

stem = "img_LH_35_13_1_300v"
base, out = map(Path, sys.argv[1:3])
assets = out / "assets"
assets.mkdir(parents=True, exist_ok=True)
image = Image.open(
    io.BytesIO(
        zipfile.ZipFile(base / "source_images.zip").read(
            "source_images/" + stem + ".jpg"
        )
    )
)
assert image.size == (2658, 4280)
for name, box in [("work", (80, 290, 2360, 1220)), ("table", (80, 1120, 2360, 2380))]:
    piece = image.crop(box)
    piece.info.clear()
    piece.save(assets / (name + ".png"))
readings = {}
for line in (base / "annotations.txt").read_text().splitlines():
    if not line.startswith(stem + "_"):
        continue
    key, expr = line.split("\t")
    n = int(key.split("_")[-1].split(".")[0])
    m = re.fullmatch(r"([+-]) \\str \{ (.+) \}", expr)
    if m:
        readings[n] = m[1] + m[2].replace(" ", "").replace("\\", "")
assert len(readings) == 12 and readings[37] == readings[41]
# Two coefficient lists in order of decreasing exponent, from work.png.
columns = [["cce", "r", "t", "w"], ["cee", "s", "v", "mu"]]
second_negative = ["psi", "omega"]
patches = []
for row, ids in enumerate([[20, 27, 37, 44], [18, None, 41, 45]]):
    for power, i in zip([3, 2, 1, 0], ids):
        if i not in readings:
            continue
        expected = "-" + columns[row][3 - power] + second_negative[row]
        if readings[i] != expected:
            patches.append(
                dict(power=power, row=row + 1, written=readings[i], corrected=expected)
            )
assert len(patches) == 1

# The project's \zaehlstu macro records a tally and \umrahm an enclosure.
# Read every overbraced group in the comparison, including those without a match.
bands = {
    3: [[15, 16], [21, 22]],
    2: [[26, 28], [31, 32]],
    1: [[36, 38], [40, 42]],
    0: [[46], [47]],
}
marked = {}
for line in (base / "annotations.txt").read_text().splitlines():
    if not line.startswith(stem + "_"):
        continue
    key, expr = line.split("\t")
    n = int(key.split("_")[-1].split(".")[0])
    if not expr.startswith((r"\overbrace", r"+ \overbrace")):
        continue
    vals = []
    for z in re.finditer(
        r"\\zaehlstu \{ \\umrahm \{ ([+\-~ abce^{}0-9]+?) \} \} \{ I \}", expr
    ):
        t = z[1].replace(" ", "").replace("~", "")
        sign = (
            t[0]
            if t[0] in "+-"
            else ("-" if expr[: z.start()].rstrip().endswith("-") else "+")
        )
        literal = t.lstrip("+-")
        literal = re.sub(r"([a-z])\^\{(\d)\}", lambda m: m[1] * int(m[2]), literal)
        assert re.fullmatch("[abce]+", literal)
        vals.append(sign + "".join(sorted(literal)))
    marked[n] = vals
assert sorted(marked) == sorted(
    n for pair in bands.values() for row in pair for n in row
)
links = []
for d, (u, l) in bands.items():
    lower = [(j, t) for j, n in enumerate(l, 1) for t in marked[n]]
    for i, n in enumerate(u, 1):
        for s in marked[n]:
            j, t = next((j, t) for j, t in lower if s[1:] == t[1:] and s[0] != t[0])
            links.append([d, i, j, s])
            lower.remove((j, t))
    assert not lower
assert len(links) == 7
result = {**patches[0], "links": links}
(out / "gt.json").write_text(json.dumps(result, indent=1) + "\n")
(out / "marked_groups.json").write_text(json.dumps(marked, indent=1) + "\n")
print(result)
