"""Independent source pass. Match ordered full words using cancellation markup and nearest same-line occurrence."""

from pathlib import Path
import csv, sys, unicodedata as ud, re, json
from xml.dom import minidom
from PIL import Image
import numpy as np


def check(src):
    package = Path(__file__).resolve().parents[1]
    out = package / "environment" / "assets"
    answer = json.loads((package / "tests" / "gt.json").read_text())["returns"]
    audit = json.loads((package / "solution" / "readings.json").read_text())
    hits = []
    nline = 0
    strike = 0
    readings = []
    errors = []
    test = []
    for p in range(1, 23):
        (photo,) = src.rglob(f"{p + 161}_*_default.jpg")
        doc = minidom.parse(str(photo.with_suffix(".xml")))
        page = doc.getElementsByTagName("Page")[0]
        assert page.getAttribute("imageFilename") == photo.name
        img = np.array(Image.open(out / f"page{p:02}.webp").convert("L"), float)
        a = np.array(Image.open(photo).convert("L"), float)
        assert (
            a.shape
            == img.shape
            == (
                int(page.getAttribute("imageHeight")),
                int(page.getAttribute("imageWidth")),
            )
        )
        errors.append(abs(a - img).mean())
        nodes = page.getElementsByTagName("TextLine")

        def coord(nd):
            pts = nd.getElementsByTagName("Baseline")
            if not pts:
                pts = nd.getElementsByTagName("Coords")
            a = np.array(
                [pair.split(",") for pair in pts[0].getAttribute("points").split()], int
            )
            return a[:, 0].min(), a[:, 0].max(), np.median(a[:, 1])

        for n, node in enumerate(nodes, 1):
            line = node.getElementsByTagName("Unicode")[0].firstChild.nodeValue
            nline += 1
            if "̶" in line:
                # Check for a separate continuation to the right on this baseline.
                # Use coordinates for this check, without a table of target row IDs.
                x0, x1, y = coord(node)
                same = []
                for nd in nodes:
                    left, right, level = coord(nd)
                    if left >= x1 - 10 and abs(level - y) <= 28 and right - left > 150:
                        same.append(
                            (
                                left,
                                nd.getElementsByTagName("Unicode")[
                                    0
                                ].firstChild.nodeValue,
                            )
                        )
                if same:
                    line += " " + " ".join(q for _, q in sorted(same))
                readings.append((p, n, line))
                strike += 1
            s = ud.normalize("NFD", line.lower()).replace("ſ", "s")
            s = "".join(c for c in s if c == "̶" or not ud.combining(c))
            # Uppercase every wholly cancelled base, then capture the nearest live copy.
            s = re.sub(r"([a-z])̶+", lambda m: m[1].upper(), s)
            terms = re.findall("[a-zA-Z]+", s)
            for j, word in enumerate(terms):
                if (
                    len(word) < 2
                    or not word.isupper()
                    or word.lower() not in terms[j + 1 :]
                ):
                    continue
                k = terms.index(word.lower(), j + 1)
                test.append((p, n, word, k - j - 1))
                if k == j + 1 or j > 0 and not terms[j - 1].islower():
                    continue
                if all(g.islower() for g in terms[j + 1 : k]):
                    hits.append([p, word.lower(), k - j - 1])
        doc.unlink()
    assert nline == 845 and strike == 27 and hits == answer
    assert max(errors) < 6
    assert readings == [(r["page"], r["line"], r["reading"]) for r in audit]
    print(
        "PAGE lines, marked lines, forward matches before gap filter",
        nline,
        strike,
        test,
    )
    print("Verified return list and page pairings. Maximum intensity MAE", max(errors))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
