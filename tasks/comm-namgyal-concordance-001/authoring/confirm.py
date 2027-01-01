"""Independent check from the Wylie encoding and extraction of the worked line transcripts."""

import json
from pathlib import Path
import re
import sys
import zipfile
from xml.etree import ElementTree as ET


def check(dump, folder, export=False):
    z = zipfile.ZipFile(next(dump.glob("*WylieAnnotations.zip")))
    allwords = {}
    checks = {}
    for f in z.namelist():
        if not f.endswith(".xml") or "/page/" not in f or f.startswith("__"):
            continue
        tree = ET.fromstring(z.read(f))
        lines = [
            i.findtext("{*}TextEquiv/{*}Unicode") or ""
            for i in tree.iterfind(".//{*}TextLine")
        ]
        allwords[f] = lines
        ends = re.findall(r"\b(swA|swa)\s+hA(?:\+o)?(?=[\s/]|$)", " ".join(lines))
        if len(ends) >= 2:
            checks[f] = "".join("L" if s.endswith("A") else "S" for s in ends)
    table = json.loads((folder / "forms.json").read_text())
    rejected = json.loads((folder / "repeats.json").read_text())
    keep = {v["path"]: v["spelling"] for v in table}
    full = {**keep, **{x[0]: x[2] for x in rejected}}
    print(
        "Wylie total and eligible",
        len(allwords),
        len(checks),
        "differences",
        [
            (k, checks.get(k), full.get(k))
            for k in set(full) | set(checks)
            if checks.get(k) != full.get(k)
        ],
    )
    assert full == checks
    print("Alternate copies")
    for a, b, _ in rejected:
        print(a.split("/")[-1], b.split("/")[-1], checks[a], checks[b])
        assert set(checks[a]) == set(checks[b])
    ids = [
        i
        for i, v in enumerate(table, 1)
        if "L" in checks[v["path"]] and "S" in checks[v["path"]]
    ]
    if export:
        data = {str(i): allwords[v["path"]] for i, v in enumerate(table, 1)}
        (folder / "readings.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1) + "\n"
        )
    else:
        assert ids == json.loads((folder.parent / "tests/gt.json").read_text())["mixed"]
    print("mixed", ids)


if __name__ == "__main__":
    check(
        Path(sys.argv[1]),
        Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent,
        len(sys.argv) > 2,
    )
