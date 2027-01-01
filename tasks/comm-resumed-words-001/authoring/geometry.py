"""Test sensitivity to fragments at approximately the same writing height."""

from build import lex, extract
from xml.etree import ElementTree as ET
from pathlib import Path
import sys
import statistics


def run(root, display=False):
    for p in range(1, 23):
        (f,) = root.rglob(f"{p + 161}_*_default.xml")
        rows = []
        for n, node in enumerate(ET.parse(f).getroot().iterfind(".//{*}TextLine"), 1):
            t = node.findtext("{*}TextEquiv/{*}Unicode") or ""
            curve = node.find("{*}Baseline")
            if curve is None:
                curve = node.find("{*}Coords")
            pts = curve.attrib["points"]
            x, y = zip(*[list(map(int, v.split(","))) for v in pts.split()])
            rows.append((min(x), max(x), statistics.median(y), n, t))
        for a, b, h, n, t in rows:
            if "̶" not in t:
                continue
            right = [
                r
                for r in sorted(rows)
                if r[0] >= b - 10 and abs(r[2] - h) < 28 and r[3] != n
            ]
            if not right:
                continue
            merged = t + " " + " ".join(r[4] for r in right)
            print(
                p,
                n,
                [r[3] for r in right],
                extract(lex(t)),
                extract(lex(merged)),
                merged if display else "",
            )


if __name__ == "__main__":
    run(Path(sys.argv[1]), "--display" in sys.argv)
