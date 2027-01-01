"""Independently locate the offending labels by polygon coordinates and check the editorial reading against two other annotated expressions."""

import json
from pathlib import Path
import sys
import zipfile
import re

here = Path(__file__).resolve().parent
d = Path(sys.argv[1])
p = "img_LH_35_13_1_300v"
f = {
    k[:-4]: s
    for k, s in (
        r.split("\t")
        for r in (d / "annotations.txt").read_text().splitlines()
        if r.startswith(p + "_")
    )
}
regions = json.loads(
    zipfile.ZipFile(d / "annotations.zip").read("annotations/" + p + ".json")
)
found = []
for r in regions:
    expr = f[r["name"]]
    if expr == r"- \str { t \psi }":
        x, y = zip(*r["points"])
        found.append([int(sum(x) / len(x)), int(sum(y) / len(y))])
print("Source duplicate caption centers", sorted(found, key=lambda t: t[1]))
assert len(found) == 2 and all(1110 < x < 1290 for x, y in found)
assert sorted(y // 100 for x, y in found) == [16, 18]
factors = sorted(
    s.split("- ")[-1].split(" }")[0]
    for s in f.values()
    if s.startswith(r"\underbrace { c e z -")
)
assert factors == [r"\omega", r"\psi"]
# Locate the positive caption on the same row as the second occurrence.
assert r"+ \str { c e \mu }" in f.values()
# Lower polynomial's share of the linear coefficient: ce*mu - v*omega.
# This is also in the lower product in work.png, checked by audit.py.
g = json.loads((here.parent / "tests/gt.json").read_text())
assert {k: v for k, v in g.items() if k != "links"} == dict(
    row=2, power=1, written="-tpsi", corrected="-vomega"
)
print("Duplicate lies in different factors. Correction verified.")


# Independently count at the region level. Treat the mark as a formal macro
# argument. Embedded multi-tally gestures require balancing braces.
def braced(s, i):
    while s[i].isspace():
        i += 1
    assert s[i] == "{"
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1 : j].strip(), j + 1
    raise ValueError("missing closing brace")


def signs(expr):
    for h in re.finditer(r"\\zaehlstu", expr):
        content, i = braced(expr, h.end())
        strokes, j = braced(expr, i)
        if strokes != "I":
            continue
        assert content.startswith(r"\umrahm")
        w, _ = braced(content, len(r"\umrahm"))
        sig = (
            w[0]
            if w[0] in "+-"
            else ("-" if expr[: h.start()].strip().endswith("-") else "+")
        )
        vec = {c: 0 for c in "abce"}
        for char in w.replace(" ", "").replace("~", "").strip("+-"):
            if char in vec:
                last = char
                vec[char] += 1
            elif char.isdigit():
                vec[last] += int(char) - 1
            else:
                assert char in "^{}"
        yield sig + "".join(k * v for k, v in vec.items())


marks = []
for entry in regions:
    val = f[entry["name"]]
    if r"\overbrace" not in val:
        continue
    x, y = zip(*entry["points"])
    # Left edge starts in a separate column for the second brace.
    marks.append((sum(y) / len(y), min(x), list(signs(val))))
assert len(marks) == 14
marks.sort()
links = []
for d in [3, 2, 1, 0]:
    size = 2 if d else 1
    u, v = (
        sorted(marks[:size], key=lambda a: a[1]),
        sorted(marks[size : 2 * size], key=lambda a: a[1]),
    )
    marks = marks[2 * size :]
    print(d, "upper", u, "lower", v)
    lhs = [(i, w) for i, m in enumerate(u, 1) for w in m[2]]
    rhs = [(j, w) for j, m in enumerate(v, 1) for w in m[2]]
    assert len(lhs) == len(rhs)
    for i, w in lhs:
        (j,) = [k for k, z in rhs if w[0] != z[0] and w[1:] == z[1:]]
        links.append([d, i, j, w])
assert sorted(links) == sorted(g["links"]) and len(links) == 7
print("All 14 single-tally enclosures in the 14 regions verified.")
