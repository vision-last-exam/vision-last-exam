"""Collate repeated expansion spellings in four pairs from release 6507963.
Uses the word-level TEI labels and the expanded ALTO vocabulary.
"""

import xml.etree.ElementTree as ET
import json, sys, zipfile, re
from collections import Counter
from pathlib import Path
from PIL import Image

PAIRS = {
    "A": ["130_0002", "130_0004"],
    "B": ["199_0010", "199_0014"],
    "C": ["77_0003", "77_0005"],
    "D": ["190_0018", "190_0020"],
}


def ascii_word(s):
    return re.sub(
        "[^a-z]",
        "",
        s.lower()
        .replace("ſ", "s")
        .replace("δ", "d")
        .replace("ꝛ", "r")
        .replace("ę", "e"),
    )


def table(z):
    tei = ET.fromstring(z.read("texts/Fontenay-w.xml"))
    names = sum(PAIRS.values(), [])
    records = {}
    for doc in tei.iterfind(".//{*}TEI"):
        page = doc.find(".//{*}pb")
        if page is None:
            continue
        key = page.get("facs").split("_15_H_")[-1].split(".tif")[0]
        if key not in names:
            continue
        words = list(doc.iterfind(".//{*}text//{*}w"))
        (f,) = [
            s
            for s in z.namelist()
            if s.startswith("alto/alto_expan/without-norm/")
            and "_15_H_" + key + "-" in s
        ]
        lines = ET.fromstring(z.read(f))
        expanded = []
        for j, line in enumerate(lines.iterfind(".//{*}TextLine"), 1):
            for run in line.iterfind(".//{*}String"):
                for token in run.get("CONTENT").split():
                    x = ascii_word(token)
                    if x:
                        expanded.append((x, j))
        assert len(words) == len(expanded)
        data = []
        for w, (label, line) in zip(words, expanded):
            short = w.find(".//{*}abbr") is not None
            key0 = w.get("{http://www.w3.org/XML/1998/namespace}id")
            data.append([label, line, "a" if short else "f", key0])
        records[key] = data
    return records


def report(data):
    inventory = {}
    result = {}
    for pair, (a, b) in PAIRS.items():
        u, v = [Counter(row[0] for row in data[d]) for d in (a, b)]
        inventory[pair] = {w: u[w] for w in sorted(u) if u[w] > 1 and u[w] == v[w]}
        tables = Counter()
        for w in inventory[pair]:
            left, right = [
                [mark for s, i, mark, key in data[d] if s == w] for d in [a, b]
            ]
            tables.update(q + r for q, r in zip(left, right))
        print(pair, dict(tables))
        result[pair] = [
            tables["aa"],
            tables["ff"],
            *sorted([tables["af"], tables["fa"]]),
        ]
    return inventory, result


def main(source, out):
    assets = out / "assets"
    assets.mkdir(exist_ok=False, parents=True)
    with zipfile.ZipFile(source / "Fontenay_oriflamms.zip") as z:
        data = table(z)
    (out / "tokens.json").write_text(json.dumps(data, indent=1) + "\n")
    # A pair's witnesses can be permuted without changing the result.
    # Retain the released order and line incidence for transparent collation.
    readings = {}
    inventory, answer = report(data)
    for p, docs in PAIRS.items():
        readings[p] = {
            x: [[[j, m] for w, j, m, _ in data[doc] if w == x] for doc in docs]
            for x in inventory[p]
        }
    (out / "readings.json").write_text(json.dumps(readings, ensure_ascii=False) + "\n")
    (out / "gt.json").write_text(json.dumps(answer) + "\n")
    (assets / "index.json").write_text(json.dumps(inventory, indent=2) + "\n")
    manifest = {}
    for pair, ids in PAIRS.items():
        for n, id0 in enumerate(ids, 1):
            f = source / f"FRAD021_15_H_{id0}.tif"
            img = Image.open(f).convert("L")
            img.thumbnail((2900, 4000), Image.Resampling.LANCZOS)
            img.save(assets / f"{pair}{n}.webp", quality=84, method=5)
            manifest[f"{pair}{n}"] = f.name
    (out / "sources.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(answer, sum(p.stat().st_size for p in assets.iterdir()))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
