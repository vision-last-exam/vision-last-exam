"""Read ALTO by spatial column and baseline order. Do not rely on the builder's block traversal."""

from pathlib import Path
import json, zipfile, sys, string
from collections import defaultdict
from xml.dom.minidom import parseString


def verify(source, folder):
    z = zipfile.ZipFile(next(source.glob("*.zip")))
    ref = (
        folder / "readings.json"
        if (folder / "readings.json").exists()
        else folder.parent / "solution/readings.json"
    )
    readings = json.loads(ref.read_text())
    full = {}
    for page, id in zip((8, 9, 12), "ABC"):
        (f,) = [q for q in z.namelist() if q.endswith("/Kbr_398_5/page%02d.xml" % page)]
        doc = parseString(z.read(f))
        col = [[], []]
        for blk in (
            n
            for n in doc.getElementsByTagName("*")
            if n.localName == "TextBlock" and n.getAttribute("TAGREFS") == "BT16457"
        ):
            b = int(blk.getAttribute("HPOS")) > 850
            for line in (
                h for h in blk.getElementsByTagName("*") if h.localName == "TextLine"
            ):
                words = [
                    g.getAttribute("CONTENT")
                    for g in line.getElementsByTagName("*")
                    if g.localName == "String"
                ]
                if int(float(line.getAttribute("WIDTH"))) < 100:
                    assert words == ["les"] and b and page == 8
                    continue
                word = " ".join(words).split()[-1]
                pos = float(line.getAttribute("VPOS")) + 0.5 * float(
                    line.getAttribute("HEIGHT")
                )
                key = "".join(x for x in word.lower() if x in string.ascii_lowercase)
                col[b].append((pos, None if "⟦" in word else key))
        for side, items in zip("LR", col):
            assert len(items) == 40
            keys = [k for pos, k in sorted(items)]
            for j in range(20):
                full[id + side + f"{j + 1:02d}"] = keys[j * 2 : j * 2 + 2]
    print(
        "geometry",
        len(full),
        "different readings",
        [(k, f, readings.get(k)) for k, f in full.items() if readings.get(k) != f][:4],
        flush=True,
    )
    assert full == readings
    pairs = defaultdict(list)
    for k, v in full.items():
        if all(v):
            pairs[tuple(v)].append(k)
    chord = sorted(
        [x, y]
        for u, v in pairs
        if u != v
        for x in pairs[u, v]
        for y in pairs.get((v, u), [])
        if x < y and len(pairs[u, v]) + len(pairs.get((v, u), [])) >= 3
    )
    gold = (
        folder / "gt.json"
        if (folder / "gt.json").exists()
        else folder.parent / "tests/gt.json"
    )
    assert json.loads(gold.read_text()) == {"links": chord}
    print(
        "entries", len(full), "complete", sum(map(len, pairs.values())), "links", chord
    )


if __name__ == "__main__":
    verify(
        Path(sys.argv[1]),
        Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent,
    )
