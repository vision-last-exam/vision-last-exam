"""Reconstruct each oriented module from the public drawings, without grader tables."""

from pathlib import Path
import json
import sys
from itertools import product
from collections import Counter

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solve import solve

AXES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def decode():
    # Area-based decoding does not use the oracle's diameter scan.
    def area(r):
        return sum(x * x + y * y <= r * r for x, y in product(range(-20, 20), repeat=2))

    legend = {(0, 0): 0}
    for size in range(1, 7):
        r = 4 + 2 * size
        legend[area(r), 0] = size
        legend[0, area(r) - area(r - 3)] = -size
    parts = []
    for k in range(10):
        with Image.open(ROOT / f"environment/assets/{k:02}.png") as plate:
            for j in range(100):
                values = []
                for f in range(6):
                    x = j % 10 * 120 + f % 3 * 40
                    y = j // 10 * 80 + f // 3 * 40
                    colors = {c: n for n, c in plate.crop((x, y, x + 40, y + 40)).getcolors()}
                    values.append(legend[colors.get((222, 89, 24), 0), colors.get((16, 75, 164), 0)])
                parts.append(values)
    return parts


def neg(a):
    return tuple(-t for t in a)


def check(parts, core, dest=None):
    assert sorted(i for i, _, _ in core) == list(range(1000))
    grid = {}
    for j, (i, u, v) in enumerate(core):
        a, b = AXES[u], AXES[v]
        c = tuple(a[(k + 1) % 3] * b[(k + 2) % 3] - a[(k + 2) % 3] * b[(k + 1) % 3] for k in range(3))
        assert c in AXES
        grid[j % 10, j // 10 % 10, j // 100] = dict(
            zip((a, neg(a), b, neg(b), c, neg(c)), parts[i], strict=True)
        )
    failures = {}
    errors = [0, 0, 0]
    leaks = [0, 0, 0]
    cause = Counter()
    for pos, unit in grid.items():
        for d, port in unit.items():
            q = tuple(j + delta for j, delta in zip(pos, d))
            axis = next(k for k, v in enumerate(d) if v)
            if q not in grid:
                if port != 0:
                    leaks[axis] += 1
                    failures[pos] = "shell"
            elif d[axis] == 1:
                other = grid[q][neg(d)]
                if port == 0 or other == 0:
                    cause["cap_inside"] += 1
                elif port * other > 0:
                    cause["same_polarity"] += 1
                elif abs(port) != abs(other):
                    cause["wrong_size"] += 1
                else:
                    continue
                errors[axis] += 1
                failures.setdefault(pos, "joint")
                failures.setdefault(q, "joint")
    if dest:
        dest.mkdir(exist_ok=True, parents=True)
        image = Image.new("RGB", (1040, 490), "#172531")
        pen = ImageDraw.Draw(image)
        for z in range(10):
            left = 12 + 206 * (z % 5)
            top = 27 + 226 * (z // 5)
            pen.text((left, top - 18), f"z = {z}", fill="white")
            for x, y in product(range(10), repeat=2):
                u, v = left + 19 * x, top + 19 * y
                tint = {None: "#3aa58d", "joint": "#f08a41", "shell": "#dc4276"}[failures.get((x, y, z))]
                pen.rectangle((u, v, u + 17, v + 17), fill=tint)
        pen.text(
            (12, 462),
            "Green: all faces valid    Orange: incident to a bad join    Pink: open exterior",
            fill="white",
        )
        image.save(dest / "layer-check.png")
    print(errors, leaks, len(failures), dict(cause))
    return errors, leaks


if __name__ == "__main__":
    parts = decode()
    print("No-image control: catalog order and identity rotations")
    check(parts, [(i, 0, 2) for i in range(1000)])
    print("Source witness")
    assert check(parts, solve(ROOT / "environment/assets")["core"]) == ([0] * 3, [0] * 3)
    for file in sorted((ROOT / "authoring/blind").glob("answer-*.json")):
        print(file.name)
        dest = Path(sys.argv[1]) / file.stem if len(sys.argv) > 1 else None
        errors, leaks = check(parts, json.loads(file.read_text())["core"], dest)
        v = json.loads(file.with_name(file.name.replace("answer-", "grading-")).read_text())
        assert errors == v["bad_joins_xyz"] and leaks == v["open_shell_xyz"]
