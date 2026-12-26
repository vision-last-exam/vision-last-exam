#!/usr/bin/env python3
"""Shooting plan for comm-knob-drawing-001.

    python3 plan.py --draw    draw a new random string and write plan.json + reference.svg
    python3 plan.py --check   re-check the committed plan and glyph set

Glyphs live on a grid 2 wide and 4 high. The stylus cannot lift, so every glyph
starts and ends on a joining line one unit below the baseline.
"""
import json
import random
import secrets
import sys
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent
LENGTH = 5
GLYPHS = {
    "C": [(2, 0), (0, 0), (0, 4), (2, 4), (0, 4), (0, 0)],
    "E": [(0, 0), (2, 0), (0, 0), (0, 2), (2, 2), (0, 2), (0, 4), (2, 4), (0, 4), (0, 0)],
    "F": [(0, 0), (0, 2), (2, 2), (0, 2), (0, 4), (2, 4), (0, 4), (0, 0)],
    "H": [(0, 0), (0, 4), (0, 2), (2, 2), (2, 4), (2, 0)],
    "J": [(2, 0), (0, 0), (0, 1), (0, 0), (2, 0), (2, 4), (2, 0)],
    "K": [(0, 0), (0, 4), (0, 2), (2, 4), (0, 2), (2, 0)],
    "L": [(0, 0), (0, 4), (0, 0), (2, 0)],
    "M": [(0, 0), (0, 4), (1, 2), (2, 4), (2, 0)],
    "N": [(0, 0), (0, 4), (2, 0), (2, 4), (2, 0)],
    "P": [(0, 0), (0, 4), (2, 4), (2, 2), (0, 2), (0, 0)],
    "T": [(1, 0), (1, 4), (0, 4), (2, 4), (1, 4), (1, 0)],
    "U": [(0, 0), (0, 4), (0, 0), (2, 0), (2, 4), (2, 0)],
    "W": [(0, 0), (0, 4), (0, 0), (1, 2), (2, 0), (2, 4), (2, 0)],
    "X": [(0, 0), (2, 4), (1, 2), (0, 4), (2, 0)],
    "Z": [(0, 0), (2, 4), (0, 4), (2, 4), (0, 0), (2, 0)],
    "3": [(0, 0), (2, 0), (2, 2), (0, 2), (2, 2), (2, 4), (0, 4), (2, 4), (2, 0)],
    "4": [(2, 0), (2, 4), (2, 2), (0, 2), (0, 4), (0, 2), (2, 2), (2, 0)],
    "5": [(0, 0), (2, 0), (2, 2), (0, 2), (0, 4), (2, 4), (0, 4), (0, 2), (2, 2), (2, 0)],
    "6": [(0, 0), (2, 0), (2, 2), (0, 2), (0, 4), (2, 4), (0, 4), (0, 0)],
    "7": [(2, 0), (2, 4), (0, 4), (2, 4), (2, 0)],
    "9": [(0, 0), (2, 0), (2, 4), (0, 4), (0, 2), (2, 2), (2, 0)],
}
DIAGONAL = set("KMNWXZ")  # both knobs must turn together


def strokes(path):
    """Set of drawn unit segments, independent of order, direction and retracing."""
    out = set()
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        dx, dy = x1 - x0, y1 - y0
        n = gcd(abs(dx), abs(dy))
        pts = [(x0 + dx * i // n, y0 + dy * i // n) for i in range(n + 1)]
        out |= {frozenset(p) for p in zip(pts, pts[1:])}
    return frozenset(out)


def full_path(text):
    path = [(0, -1)]
    for i, ch in enumerate(text):
        g = [(x + 3 * i, y) for x, y in GLYPHS[ch]]
        path += [(g[0][0], -1), *g, (g[-1][0], -1)]
    return [p for i, p in enumerate(path) if i == 0 or p != path[i - 1]]


def check_glyphs():
    shapes = {}
    for ch, g in GLYPHS.items():
        s = strokes(g)
        assert s not in shapes, f"{ch} and {shapes[s]} draw the same shape"
        shapes[s] = ch


def acceptable(text):
    return len(set(text)) == LENGTH and len(set(text) & DIAGONAL) >= 2


def svg(path):
    k, m = 40, 30
    w = max(x for x, _ in path) * k + 2 * m
    pts = " ".join(f"{x * k + m},{(4 - y) * k + m}" for x, y in path)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{5 * k + 2 * m}">'
            f'<rect width="100%" height="100%" fill="white"/>'
            f'<polyline points="{pts}" fill="none" stroke="black" stroke-width="4"/></svg>\n')


def main():
    check_glyphs()
    if sys.argv[1:] == ["--draw"]:
        seed = secrets.randbits(64)
        rng = random.Random(seed)
        while not acceptable(text := "".join(rng.choices(sorted(GLYPHS), k=LENGTH))):
            pass
        plan = {"seed": seed, "text": text, "path": full_path(text)}
        (HERE / "plan.json").write_text(json.dumps(plan) + "\n")
        (HERE / "reference.svg").write_text(svg(full_path(text)))
    elif sys.argv[1:] != ["--check"]:
        sys.exit(__doc__)
    plan = json.loads((HERE / "plan.json").read_text())
    gt = json.loads((HERE.parent / "tests" / "gt.json").read_text()) if sys.argv[1] == "--check" else plan
    assert acceptable(plan["text"]) and [list(p) for p in full_path(plan["text"])] == [list(p) for p in plan["path"]]
    assert gt["text"] == plan["text"], "gt.json does not match the plan"
    print(f"OK: {len(GLYPHS)} glyphs all draw different shapes; plan matches gt.json")


main()
