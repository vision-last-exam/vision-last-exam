"""Usage: build_assets.py <Monimet MC107 2018 zip from 10.5281/zenodo.7500220> <assets dir>
Selects six consecutive half-hourly frames, crops the caption, resizes to 1296 px wide and drops metadata."""
import io
import sys
import zipfile
from pathlib import Path

from PIL import Image

z = zipfile.ZipFile(sys.argv[1])
for i, t in enumerate(("1201", "1231", "1301", "1331", "1401", "1431"), 1):
    name = next(n for n in z.namelist() if f"_20180519_{t}" in n and n.endswith(".jpg"))
    im = Image.open(io.BytesIO(z.read(name))).convert("RGB")
    im = im.crop((0, 56, im.width, im.height))
    im = im.resize((1296, round(im.height * 1296 / im.width)), Image.BICUBIC)
    Image.frombytes("RGB", im.size, im.tobytes()).save(Path(sys.argv[2]) / f"image_{i}.png")
