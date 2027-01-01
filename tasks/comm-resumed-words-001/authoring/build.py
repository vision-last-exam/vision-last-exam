"""Derive editorial labels from the marked-up, quality-controlled PAGE edition."""

from pathlib import Path
import json, sys, unicodedata as U
from xml.etree import ElementTree as ET
from PIL import Image

STRIKE = "\u0336"


def lex(text):
    # Unite repeated cancellation marks on one letter. Keep stroke status of each base.
    words = []
    w = []
    has_base = False
    for ch in U.normalize("NFD", text):
        if U.category(ch).startswith("M"):
            if ch == STRIKE and has_base:
                w[-1][1] = True
            continue
        if ch.isalpha():
            w.append([ch.casefold(), False])
            has_base = True
        else:
            if w:
                words.append(w)
            w = []
            has_base = False
    if w:
        words.append(w)
    return [
        (
            "".join(c for c, b in w),
            0 if not any(b for c, b in w) else 1 if all(b for c, b in w) else 2,
        )
        for w in words
    ]


def extract(tokens):
    found = []
    for i, (word, flag) in enumerate(tokens):
        if flag != 1 or len(word) < 2 or (i and tokens[i - 1][1]):
            continue
        for j in range(i + 1, len(tokens)):
            later, state = tokens[j]
            if state:
                break
            if later == word:
                if j > i + 1:
                    found.append([word, j - i - 1])
                break
    return found


def records(root):
    for i in range(1, 23):
        (file,) = root.rglob(f"{161 + i}_*_default.xml")
        rootxml = ET.parse(file).getroot()
        photo = file.with_suffix(".jpg")
        assert rootxml.find("{*}Page").get("imageFilename") == photo.name
        lines = []
        for n, node in enumerate(rootxml.iterfind(".//{*}TextLine"), 1):
            coords = node.find("{*}Coords").attrib["points"]
            x, y = zip(*[list(map(int, pt.split(","))) for pt in coords.split()])
            text = node.findtext("{*}TextEquiv/{*}Unicode") or ""
            lines.append((n, [min(x), min(y), max(x), max(y)], text))
        yield i, photo, lines


def main(src, out, noimages=False):
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    ledger = []
    gt = []
    summary = []
    for p, photo, lines in records(src):
        if not noimages:
            with Image.open(photo) as im:
                im.convert("L").save(assets / f"page{p:02}.webp", quality=76, method=4)
        count = 0
        candidates = 0
        returns = 0
        for n, box, line in lines:
            t = lex(line)
            plain = [word for word, status in t if len(word) > 1]
            if any(word in plain[i + 2 :] for i, word in enumerate(plain)):
                candidates += 1
            if STRIKE not in line:
                continue
            count += 1
            # The edition segments interrupted main lines at the referral marks.
            # Join continuations in the body, never the marginal gloss.
            if (p, n) in {(16, 24), (19, 10)}:
                after = lines[n + 1]
                assert after[0] == n + 2
                line += " " + after[2]
                box = [
                    min(box[0], after[1][0]),
                    min(box[1], after[1][1]),
                    max(box[2], after[1][2]),
                    max(box[3], after[1][3]),
                ]
                t = lex(line)
            ledger.append(dict(page=p, line=n, box=box, reading=line))
            r = [[p, *v] for v in extract(t)]
            gt.extend(r)
            returns += len(r)
        summary.append(
            dict(
                page=p,
                scan=photo.name,
                lines=len(lines),
                marked=count,
                plain_repetitions=candidates,
                returns=returns,
            )
        )
    for name, data in [
        ("readings", ledger),
        ("source_index", summary),
        ("gt", dict(returns=gt)),
    ]:
        (out / (name + ".json")).write_text(
            json.dumps(data, indent=1, ensure_ascii=False) + "\n"
        )
    print(
        "Totals",
        [
            sum(s[k] for s in summary)
            for k in ["lines", "marked", "plain_repetitions", "returns"]
        ],
        gt,
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:3]), "--text-only" in sys.argv)
