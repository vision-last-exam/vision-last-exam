"""Export one matched reading panel and its stock pages for review."""
from pathlib import Path
from PIL import Image
import csv
import json
import sys

BASE = Path(__file__).resolve().parents[1]
ASSETS = BASE / 'environment/assets'
sys.path.insert(0, str(BASE / "solution"))
from collate import register
pages = {i: sheet for ids, sheet, *_ in register() for i in ids}

sales, band = map(int, sys.argv[1:3])
out = Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
marks = json.loads((ASSETS / 'index.json').read_text())[str(sales)] + [875]
start = max(0, marks[band - 1] - 20)
end = min(875, marks[band] + 10)
with Image.open(ASSETS / f"sales_{sales}.jpg") as img:
    box = (0, round(img.height*start/875), img.width, round(img.height*end/875))
    img.crop(box).save(out / f"sale-{sales}-{band}.png")
with open(BASE / "authoring/evidence.tsv", newline="") as f:
    sheets = set()
    for r in csv.DictReader(f, delimiter="\t"):
        if (int(r["sales"]), int(r["panel"])) == (sales, band):
            sheet = pages[int(r["stock_ids"].split(",")[0])]
            print(r["position"], "stock page", sheet, r)
            sheets.add(sheet)
for sheet in sheets:
    with Image.open(ASSETS / f"stock_{sheet:02}.webp") as img:
        img.save(out / f"register-{sheet}.png")
