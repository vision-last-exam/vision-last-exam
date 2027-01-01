"""Worked visual solution. Use --show to extract the registers for comparison."""

from pathlib import Path
import json
import sys
from PIL import Image


def differences(root):
    # Read the two cubic coefficient sequences and their linear multipliers in work.png.
    a = Image.open(root / "work.png")
    b = Image.open(root / "table.png")
    assert a.size == (2280, 930) and b.size == (2280, 1260)
    if "--show" in sys.argv:
        a.crop((45, 500, 2000, 840)).save("products.png")
        b.crop((100, 54, 2010, 1100)).save("braces.png")
    # Ascending powers. The last product degree has no paired band.
    products = [(["w", "t", "r", "cce"], "psi"), (["mu", "v", "s", "cee"], "omega")]
    # Read the small captions across the tops of the braces.
    observed = [
        [["-wpsi"], ["-muomega"]],
        [["+cew", "-tpsi"], ["+cemu", "-tpsi"]],
        [["+ect", "-rpsi"], ["+cev", "-somega"]],
        [["+cer", "-ccepsi"], ["+ces", "-ceeomega"]],
    ]
    for i, (c, g) in enumerate(products):
        for d, p in enumerate(c):
            labels = observed[d][i]
            if d:
                assert sorted(labels[0]) == sorted("+ce" + c[d - 1])
            if labels[-1] != "-" + p + g:
                yield dict(
                    power=d, row=i + 1, written=labels[-1], corrected="-" + p + g
                )


def matched_terms(root):
    # Transcriptions in top-to-bottom order, keeping the horizontal grouping.
    # Only whole enclosures with one notch enter this collation.
    single = {
        3: [[[], ["-ccce"]], [["+ccce"], []]],
        2: [[[], ["-aeee", "+bccc"]], [[], ["-bccc", "+aeee"]]],
        1: [[["+bbce"], ["-aace"]], [["+aace"], ["-bbce"]]],
        0: [[["-abbe", "+aabc"]], [["-aabc", "+abbe"]]],
    }
    if "--show" in sys.argv:
        im = Image.open(root / "table.png")
        for d, (y0, y1) in enumerate(((834, 1230), (541, 884), (266, 647), (91, 413))):
            im.crop((145, y0, 2050, y1)).save(f"power_{d}.png")
    for d, (u, v) in single.items():
        pairs = {t[1:]: (k, t) for k, group in enumerate(v, 1) for t in group}
        for j, group in enumerate(u, 1):
            for m in group:
                k, t = pairs.pop(m[1:])
                assert m[0] != t[0]
                yield [d, j, k, m]
        assert not pairs


if __name__ == "__main__":
    root = Path(sys.argv[1])
    (fix,) = differences(root)
    answer = {**fix, "links": list(matched_terms(root))}
    print(json.dumps(answer))
    if "--write" in sys.argv:
        (root / "answer.json").write_text(json.dumps(answer) + "\n")
