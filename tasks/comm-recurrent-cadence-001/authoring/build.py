"""Assemble the three intact page images and extract the index from all main verse blocks."""

from pathlib import Path
import zipfile, json, re, io, itertools, sys
from PIL import Image
from xml.etree import ElementTree as ET


def key(s):
    end = s.split()[-1]
    if "⟦" in end or "⟧" in end:
        return None
    return re.sub("[^a-z]", "", end.lower())


def build(source, out):
    book = zipfile.ZipFile(next(source.glob("*.zip")))
    dest = out / "assets"
    dest.mkdir(parents=True, exist_ok=True)
    sheets = sorted(
        f
        for f in book.namelist()
        if "/Kbr_398_5/page" in f and f.endswith(".xml") and "._" not in f
    )
    assert len(sheets) == 3
    ledger, refs = {}, {}
    for tag, f in zip("ABC", sheets):
        xml = ET.fromstring(book.read(f))
        n = f[:-3] + "png"
        pic = Image.open(io.BytesIO(book.read(n))).convert("RGB")
        pic.save(dest / (tag + ".webp"), quality=92, method=6)
        blocks = []
        for blk in xml.iterfind(".//{*}TextBlock"):
            lines = []
            for row in blk.iterfind(".//{*}TextLine"):
                text = " ".join(
                    t.attrib.get("CONTENT", "") for t in row.iterfind(".//{*}String")
                ).strip()
                x, y, w, h = [
                    int(float(row.attrib[r]))
                    for r in ("HPOS", "VPOS", "WIDTH", "HEIGHT")
                ]
                lines.append([x, y, w, h, text])
            if len(lines) >= 30:
                blocks.append(lines)
        assert len(blocks) == 2
        blocks.sort(key=lambda lines: min(t[0] for t in lines))
        for col, lines in zip("LR", blocks):
            # The interlinear letters 'les' over A's decorated L are not an extra verse.
            if tag + col == "AR":
                assert lines[0][-1] == "les" and len(lines) == 41
                lines = lines[1:]
            assert len(lines) == 40
            for j in range(20):
                label = tag + col + str(j + 1).zfill(2)
                pair = lines[2 * j : 2 * j + 2]
                ledger[label] = [key(t[-1]) for t in pair]
                refs[label] = [f, [t[:4] for t in pair]]
    edges = []
    for a, b in itertools.combinations(ledger, 2):
        u, v = ledger[a]
        if u and v and u != v and ledger[b] == [v, u]:
            times = sum(
                pair in ([u, v], [v, u]) for pair in ledger.values() if all(pair)
            )
            if times < 3:
                continue
            edges.append([a, b])
    assert len(ledger) == 120
    (out / "gt.json").write_text(json.dumps(dict(links=edges)) + "\n")
    (out / "units.json").write_text(json.dumps(refs, indent=1) + "\n")
    (out / "readings.json").write_text(json.dumps(ledger, indent=1) + "\n")
    print(
        ledger["AR01"],
        len(ledger),
        edges,
        sum(x.stat().st_size for x in dest.iterdir()),
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
