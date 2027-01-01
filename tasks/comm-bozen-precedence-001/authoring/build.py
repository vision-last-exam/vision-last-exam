"""Recover all formula-delimited rolls with both start and end in the release."""

from pathlib import Path
import tarfile, io, re, sys, json, unicodedata as ud
from collections import defaultdict
import itertools
from xml.etree import ElementTree as ET
from PIL import Image


def fold(s):
    return (
        re.sub("[^a-zß0-9]", "", ud.normalize("NFD", s.lower()))
        .replace("v", "u")
        .replace("j", "i")
    )


def documents(src, image=False):
    for path in sorted(src.glob("*.tgz")):
        with tarfile.open(path, mode="r|gz") as z:
            for member in z:
                if not member.isfile():
                    continue
                f = Path(member.name)
                if not re.fullmatch("Seite[0-9]+", f.stem) or f.suffix.lower() != (
                    ".jpg" if image else ".xml"
                ):
                    continue
                yield int(f.stem[5:]), z.extractfile(member).read()


codes = {
    "A": "Achtmarckht",
    "B": "Azwannger",
    "C": "Feichtner",
    "D": "Grebmer",
    "E": "Haim",
    "F": "Hehl",
    "G": "Horwarter",
    "H": "Ingram",
    "I": "Kaltenhauser",
    "J": "Kazmair",
    "K": "Kueen",
    "L": "Kuepach",
    "M": "Locheman",
    "N": "Lun",
    "O": "Pennzinger",
    "P": "Rottenbuecher",
    "Q": "Hans Schgrafer",
    "R": "Jeronimus Schgrafer",
    "S": "Marx Schgrafer",
    "T": "Cristoff Waffner",
    "U": "David Waffner",
    "V": "Waldner",
    "W": "Zalinger",
}
patterns = dict(
    zip(
        codes,
        [
            "achtmarckht",
            "at?zwanng(?:er)?",
            "feichtner",
            "grebmer",
            "haim(?:en)?",
            "hehl",
            "horwart(?:er)?",
            "in+gram",
            "kaltenhauser",
            "kat?zma[iy]r",
            "kh?ueen",
            "k[ui]epach",
            "l[oa]chemann?",
            "hann?senlun",
            "pen+t?zing(?:er)?",
            "rot+(?:en)?[pb]uech(?:er)?",
            "hann?senschgraf(?:er)?",
            "ieronimu(?:e)?senschgraf(?:er)?",
            "marx(?:en)?schgraf(?:er)?",
            "cristoff(?:en)?waffner",
            "dauid(?:en)?waffner",
            "hann?s(?:en)?wald(?:ner)?",
            "zalinger",
        ],
    )
)


def read(lines):
    s = (
        re.sub("[^a-z]", "", ud.normalize("NFD", " ".join(lines).lower()))
        .replace("v", "u")
        .replace("j", "i")
    )
    hits = sorted(
        (m.start(), c) for c, rule in patterns.items() for m in re.finditer(rule, s)
    )
    return "".join(c for p, c in hits)


def determine(index):
    counts = defaultdict(list)
    for n, t in enumerate(index, 1):
        for a, b in itertools.combinations(set(t), 2):
            pair = (a, b) if t.rfind(a) < t.rfind(b) else (b, a)
            counts[pair].append(n)
    result = []
    for (u, v), ids in sorted(counts.items()):
        opp = counts.get((v, u), [])
        if 0 < len(opp) < len(ids):
            result.append([u, v, len(ids), opp])
    return {"changes": result}, counts


def rosters(src):
    sheets = {}
    for page, data in documents(src):
        assert page not in sheets
        root = ET.fromstring(data)
        sheets[page] = []
        for t in root.findall(".//{*}TextRegion"):
            for e in t.findall("{*}TextLine"):
                s = e.findtext("{*}TextEquiv/{*}Unicode") or ""
                point = [
                    tuple(map(int, u.split(",")))
                    for u in e.find("{*}Coords").attrib["points"].split()
                ]
                if not fold(s).isdigit():
                    sheets[page].append((page, s, point))
    assert len(sheets) == 450
    rows = [t for h in sorted(sheets) for t in sheets[h]]
    body = ""
    idx = []
    for j, (_, s, _) in enumerate(rows):
        text = fold(s)
        body += text
        idx.extend([j] * len(text))
    results = []
    for m in re.finditer(r"hatderh(?:[er]+n?)?burgermais+t", body):
        stop = re.search(r"ra[td]h?gehal+t", body[m.end() :])
        if not stop:
            continue
        end = m.end() + stop.end()
        first, last = idx[m.start()], idx[end - 1]
        roll = rows[first : last + 1]
        if last - first >= 30 or roll[-1][0] - roll[0][0] > 1:
            continue
        raw = " ".join(s.strip() for _, s, _ in roll)
        results.append((roll, read([raw])))
    return results


def build(src, d):
    a = d / "assets"
    a.mkdir(exist_ok=False, parents=True)
    groups = rosters(src)
    print("rosters", len(groups), [g[0][0][0] for g in groups], flush=True)
    assert len(groups) == 42
    pieces = defaultdict(list)
    detail = []
    for n, (g, bits) in enumerate(groups, 1):
        rows = []
        for q, page in enumerate(sorted(set(p for p, s, xy in g))):
            pts = [c for p, s, xy in g if page == p for c in xy]
            x, y = zip(*pts)
            box = (max(0, min(x) - 42), max(0, min(y) - 54), max(x) + 43, max(y) + 55)
            rows.append([page, box])
            pieces[page].append((n, box, chr(97 + q)))
        detail.append(
            {"id": n, "sources": rows, "names": bits, "text": [s for _, s, _ in g]}
        )
    taken = defaultdict(list)
    for p, buf in documents(src, True):
        if p not in pieces:
            continue
        im = Image.open(io.BytesIO(buf))
        for n, box, code in pieces[p]:
            block = im.crop(
                (box[0], box[1], min(im.width, box[2]), min(im.height, box[3]))
            ).convert("L")
            taken[n].append((code, block))
    for n in range(1, len(detail) + 1):
        l = [im for _, im in sorted(taken[n])]
        assert len(l) == len(detail[n - 1]["sources"])
        out = Image.new(
            "L",
            (max(t.width for t in l), sum(t.height for t in l) + 24 * (len(l) - 1)),
            228,
        )
        j = 0
        for t in l:
            out.paste(t, (0, j))
            j += t.height + 24
        w = min(960, out.width)
        out = out.resize(
            (w, round(out.height * w / out.width)), Image.Resampling.LANCZOS
        )
        out.save(a / f"R{n:02}.webp", quality=79, method=5)
    (d / "register.json").write_text(
        json.dumps(detail, ensure_ascii=False, indent=1) + "\n"
    )
    result, counts = determine([row["names"] for row in detail])
    assert len({"".join(sorted(t)) for t in counts}) == 253
    (d / "gt.json").write_text(json.dumps(result) + "\n")
    print(result, sum(f.stat().st_size for f in a.iterdir()))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
