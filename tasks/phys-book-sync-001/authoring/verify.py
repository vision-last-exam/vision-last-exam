"""Check alignment against source indices and independently test epipolar exclusions."""

from itertools import permutations, product
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment" / "assets"
# HO-Cap subject_6/20231025_111357. Each clip uses start + 3*k for k in range(10).
STARTS = {"A1": 2198, "A2": 1972, "A3": 2054, "B1": 2240, "B2": 2054, "B3": 2276}

# Approximate projected book centres read on one-based frames 1, 5, 10.
CENTRES = {
    "A1": [(282, 91), (288, 91), (306, 91)],
    "A2": [(239, 131), (258, 123), (269, 117)],
    "A3": [(301, 126), (298, 124), (295, 119)],
    "B1": [(336, 108), (318, 113), (299, 100)],
    "B2": [(315, 129), (309, 132), (314, 120)],
    "B3": [(279, 105), (266, 115), (266, 135)],
}
# Visible spine endpoints. Allow either assignment across cameras.
SPINES = {
    1: {"A3": [(350, 138), (260, 172)], "B1": [(392, 109), (282, 114)]},
    10: {
        "A1": [(349, 55), (311, 122)],
        "A3": [(275, 98), (306, 173)],
        "B1": [(296, 72), (252, 142)],
        "B2": [(291, 61), (277, 168)],
    },
}
RADIUS = 12


def determinant(rows):
    if len(rows) == 1:
        return rows[0][0]
    return sum(
        (-1) ** j * value * determinant([row[:j] + row[j + 1:] for row in rows[1:]])
        for j, value in enumerate(rows[0])
    )


def incompatible(cameras, a, b):
    values = []
    for offsets in product((-RADIUS, RADIUS), repeat=4):
        rows = []
        for i, (side, point) in enumerate(zip("AB", (a, b))):
            p = cameras[side]
            for j in range(2):
                v = point[j] + offsets[2 * i + j]
                rows.append([x - v * z for x, z in zip(p[j], p[2])])
        values.append(determinant(rows))
    # The determinant is affine in each coordinate separately.
    return min(values) > 0 or max(values) < 0


def reasons(cameras, a, b):
    for frame, x, y in zip((1, 5, 10), CENTRES[a], CENTRES[b]):
        if incompatible(cameras, x, y):
            yield f"centre at {frame}"
    for frame, points in SPINES.items():
        if a in points and b in points and all(
            any(incompatible(cameras, x, y) for x, y in zip(points[a], assignment))
            for assignment in permutations(points[b])
        ):
            yield f"spine at {frame}"


def main():
    cameras = json.loads((ASSETS / "cameras.json").read_text())
    survivors, same_time = [], []
    for i, j in product(range(1, 4), repeat=2):
        a, b = f"A{i}", f"B{j}"
        name = f"{a}+{b}"
        if STARTS[a] == STARTS[b]:
            same_time.append(name)
        conflicts = list(reasons(cameras, a, b))
        if not conflicts:
            survivors.append(name)
        print(name, ", ".join(conflicts) or "no contradiction")
    gt = json.loads((ROOT / "tests" / "gt.json").read_text())
    if same_time != survivors or survivors != [gt["match"]]:
        raise ValueError("Source synchronization, geometry and stored answer disagree")


if __name__ == "__main__":
    main()
