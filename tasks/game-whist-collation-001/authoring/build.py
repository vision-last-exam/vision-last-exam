"""Re-extract all public images from the archived PDF at native scale."""
from hashlib import sha256
from pathlib import Path
import os
import random
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SOURCE = "7465091b1077209ba0f3b40fbcf10d158d79e7ff1bc90ecbd8ed8ecafea18c55"


def generate(pdf, output):
    if sha256(pdf.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("Wrong edition")
    output.mkdir(parents=True, exist_ok=True)
    xy = iter(tuple(map(int, s.split())) for s in (HERE/"coordinates.txt").read_text().splitlines())
    rng = random.Random(984221606)
    labels = [list(range(1, 36))] + [rng.sample(range(1, 36), 35) for _ in range(7)]
    # Write in lexical order independently of the archival sequence.
    crops = []
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        for page in range(177, 321):
            subprocess.run(["pdftoppm", "-gray", "-r", "600", "-f", str(page),
                            "-l", str(page), "-singlefile", str(pdf), tmp+"/page"], check=True)
            d, j = divmod(page-177, 4)
            with Image.open(tmp+"/page.pgm") as im:
                if d and j == 0:
                    x, y = next(xy)
                    crops.append(f"R{d:02}")
                    im.crop((x, y, x+1868, y+124)).save(Path(tmp)/f"R{d:02}.png")
                count = (2, 4, 4, 3)[j]
                for t in range(2):
                    s = t*4+j
                    label = chr(65+s)+f"{labels[s][d-1]:02}" if d else f"k{t}{j}"
                    out = Image.new("L", (704, count*872), 255)
                    for i in range(count):
                        x, y = next(xy)
                        a = im.crop((x-352, y-436, x+352, y+436))
                        # Cross-shaped crop around cards, letters and leader.
                        for u in (0, 492):
                            for v in (0, 711):
                                ImageDraw.Draw(a).rectangle((u, v, u+211, v+160), fill=255)
                        out.paste(a, (0, i*872))
                    crops.append(label)
                    out.save(Path(tmp)/f"{label}.png")
        assert next(xy, None) is None and len(set(crops)) == 323
        for label in sorted(crops):
            dest = output/f"{label}.png"
            dest.write_bytes((Path(tmp)/dest.name).read_bytes())
            os.utime(dest, (1704067200, 1704067200))


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
