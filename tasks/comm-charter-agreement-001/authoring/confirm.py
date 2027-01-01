"""Check TEI word expansions against ALTO and character-level tags against each target token."""

from pathlib import Path
from PIL import Image
import xml.etree.ElementTree as ET
from collections import Counter
import json, zipfile, sys, re, io

task = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1])
inputs = task / "environment/assets"
read = lambda f: json.loads(f.read_text())
observed = read(task / "solution/readings.json")
names = read(task / "authoring/sources.json")
idx = read(inputs / "index.json")
N = "{http://www.w3.org/XML/1998/namespace}id"
with zipfile.ZipFile(source / "Fontenay_oriflamms.zip") as z:
    w = ET.fromstring(z.read("texts/Fontenay-w.xml"))
    c = ET.fromstring(z.read("texts/Fontenay-c.xml"))
char = {elm.get(N): elm.find(".//{*}abbr") is not None for elm in c.iterfind(".//{*}w")}
evidence = {}
total = 0
for name, filename in sorted(names.items()):
    im = Image.open(source / filename).convert("L")
    im.thumbnail((2900, 4000), Image.Resampling.LANCZOS)
    b = io.BytesIO()
    im.save(b, "WEBP", quality=84, method=5)
    assert b.getvalue() == (inputs / (name + ".webp")).read_bytes()
    (doc,) = [
        t
        for t in w.iterfind(".//{*}TEI")
        if t.find(".//{*}pb") is not None
        and t.find(".//{*}pb").get("facs").endswith(filename)
    ]
    tokens = []
    for elm in doc.iterfind(".//{*}text//{*}w"):
        for ch in elm.iterfind(".//{*}choice"):
            e = ch.find("{*}expan")
            if e is None:
                continue
            text = "".join(e.itertext())
            tail = ch.tail
            ch.clear()
            ch.text = text
            ch.tail = tail
        lit = "".join(elm.itertext()).lower().translate(str.maketrans("ſδꝛę", "sdre"))
        sp = re.sub("[^a-z]", "", lit)
        tokens.append((sp, elm.get(N)))
    evidence[name] = tokens
    for word, num in idx[name[0]].items():
        found = [char[key] for s, key in tokens if s == word]
        assert len(found) == num and found == [
            t[1] == "a" for t in observed[name[0]][word][int(name[1]) - 1]
        ], (name, word, found)
        total += num

ans = {}
for pair, index in idx.items():
    a, b = [Counter(s for s, k in evidence[pair + t]) for t in "12"]
    assert {s: n for s, n in a.items() if n > 1 and b[s] == n} == index
    common = 0
    x = 0
    y = 0
    for w, n in index.items():
        present = [
            {
                j
                for j, key in enumerate([k for s, k in evidence[pair + t] if s == w])
                if char[key]
            }
            for t in "12"
        ]
        common += len(present[0] & present[1])
        x += len(present[0])
        y += len(present[1])
    ans[pair] = [
        common,
        sum(index.values()) - x - y + common,
        min(x, y) - common,
        max(x, y) - common,
    ]
assert ans == read(task / "tests/gt.json")
print("Eight reproduced images, double checked occurrences", total, ans)
