"""Read the original PAGE archive again and use a token rather than a substring index."""

from pathlib import Path
import re, json, sys, tarfile, unicodedata
import xml.etree.ElementTree as ET
from collections import Counter


def check(src):
    root = Path(__file__).resolve().parents[1]
    regs = json.loads((root / "authoring/register.json").read_text())
    pages = {}
    for f in sorted(src.glob("*.tgz")):
        with tarfile.open(f, mode="r|gz") as archive:
            for v in archive:
                if v.isfile() and re.fullmatch("Seite[0-9]+[.]xml", Path(v.name).name):
                    tree = ET.fromstring(archive.extractfile(v).read())
                    p = int(Path(v.name).stem[5:])
                    pages[p] = [
                        e.findtext("{*}TextEquiv/{*}Unicode") or ""
                        for e in tree.findall(".//{*}TextLine")
                    ]
    assert len(pages) == 450
    token = lambda s: "".join(
        c
        for c in unicodedata.normalize("NFD", s.lower())
        if not unicodedata.combining(c)
    )
    labels = {
        "A": "achtmarckht",
        "B": "azwannger atzwannger azwanng",
        "C": "feichtner",
        "D": "grebmer",
        "E": "haim haimen",
        "F": "hehl",
        "G": "horwart horwarter",
        "H": "ingram inngram",
        "I": "kaltenhauser",
        "J": "kazmair kazmayr katzmayr",
        "K": "kueen khueen",
        "L": "kuepach kiepach",
        "M": "locheman lacheman lochemann",
        "N": "lun",
        "O": "pennzinger pennzing penzinger penntzinger",
        "P": "rottenbuecher rottenbuech rottbuecher rotenpuecher",
        "V": "wald waldner",
        "W": "zalinger",
    }
    lookup = {w: c for c, z in labels.items() for w in z.split()}
    given = {
        "hannsen": "Q",
        "hansen": "Q",
        "jeronimusen": "R",
        "jeronimuesen": "R",
        "marx": "S",
        "marxen": "S",
        "cristoff": "T",
        "cristoffen": "T",
        "dauid": "U",
        "dauiden": "U",
        "daviden": "U",
    }
    lists = []
    pair = Counter()
    single = Counter()
    for reg in regs:
        # Rebuild the interval from page provenance and literal boundary lines.
        (p, _), *tail = reg["sources"]
        end = tail[0][0] if tail else p
        assert 0 <= end - p <= 1
        all_lines = [v for v in pages[p] if not v.strip().isdigit()]
        if end != p:
            all_lines += [v for v in pages[end] if not v.strip().isdigit()]
        left = reg["text"][0]
        n = len(reg["text"])
        (ix,) = [
            j
            for j, v in enumerate(all_lines)
            if v == left and all_lines[j : j + n] == reg["text"]
        ]
        raw = " ".join(v.strip() for v in all_lines[ix : ix + n])
        joined = token(raw.replace("¬ ", ""))
        words = re.findall("[a-z]+", joined)
        names = []
        for j, w in enumerate(words):
            if w in lookup:
                names.append(lookup[w])
            if w in ("waffner", "schgrafer", "schgraf"):
                c = given[words[j - 1]]
                assert (c in "TU") == (w == "waffner")
                names.append(c)
        scan = "".join(names)
        assert scan == reg["names"], (reg["id"], scan, reg["names"], raw)
        lists.append(scan)
        single.update(scan)
        for j, name in enumerate(names):
            if name in names[j + 1 :]:
                continue
            for other in set(names[j + 1 :]):
                pair[(name, other)] += 1
    assert len(lists) == 42
    gt = json.loads((root / "tests/gt.json").read_text())
    reversals = []
    for (a, b), p in sorted(pair.items()):
        if 0 < pair[b, a] < p:
            days = [
                num
                for num, s in enumerate(lists, 1)
                if a in s and 0 <= s.rfind(b) < s.rfind(a)
            ]
            assert len(days) == pair[b, a]
            reversals.append([a, b, p, days])
    print(len(pages), len(lists), sum(single.values()), sum(pair.values()), reversals)
    assert {"changes": reversals} == gt


if __name__ == "__main__":
    check(Path(sys.argv[1]))
