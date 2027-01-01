"""Check coverage against the fieldwork key without reusing the builder.
Run on the directory containing the release downloads.
"""

import json
from pathlib import Path
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

folder = Path(__file__).resolve().parent
data = Path(sys.argv[1])
manifest = json.loads((folder / "source_order.json").read_text())
ids = {value: key for key, value in manifest["objects"].items()}
key = zipfile.ZipFile(next(data.glob("SMO5a*.docx")))
source = ET.fromstring(key.read("word/document.xml"))
notes = [
    re.sub(r"\s+", "", p).replace("-", "_")
    for p in map(lambda e: "".join(e.itertext()), source.findall(".//{*}p"))
]
z = zipfile.ZipFile(next(data.glob("SMO2*.zip")))
names = z.namelist()
assert len(names) == 29
codes = {}
for name in names:
    label = Path(name).stem.replace("-", "_")
    matches = [n for n in notes if label in n]
    assert len(matches) == 1
    if not label.startswith("O3_"):
        codes[name] = int(label.split("_")[0][1:])
assert sorted(codes) == sorted(manifest["fields"]) and len(codes) == 23
truth = "".join(ids[codes[f]] for f in manifest["fields"])
assert truth == json.loads((folder.parent / "tests/gt.json").read_text())["objects"]
print(len(names), len(codes), truth)

doc = ET.fromstring(
    zipfile.ZipFile(next(data.glob("SMO4*.docx"))).read("word/document.xml")
)
captions = [
    s for p in doc.findall(".//{*}p") if "CC BY 4.0" in (s := "".join(p.itertext()))
]
assert len(captions) == 10 and all("Myrin" in c for c in captions)
print("Museum attribution checked", len(captions))
