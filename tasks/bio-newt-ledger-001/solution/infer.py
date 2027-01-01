"""Complete a register by reconciling the worked visual shortlist with survey margins."""

import csv
import json
import sys
from pathlib import Path
from PIL import Image

# Candidate correspondences include a plausible alternative.
# See the landmark descriptions in the solution notes. This stage is not automated recognition.
LINKS = [
    (
        "092b",
        "112a",
        "two large dark central marks, a narrow waist with opposed dark notches",
    ),
    (
        "031b",
        "038a",
        "split thoracic island chain above opposing bars, one flank obscured",
    ),
    ("077b", "086b", "narrow comb running to vent, confirm through third view"),
    ("016b", "079a", "rounded central islands above alternating bars"),
    ("025b", "138b", "slanting paired neck marks and adjoining jagged band"),
    ("045b", "162b", "paired chest islands, waist bars and large caudal block"),
    ("072a", "075a", "broad dark cross-bar, isolated small spot near vent"),
    ("077b", "102b", "split neck column and fine transverse comb"),
    ("086a", "102a", "short chest bars then opposing narrow teeth"),
    ("098b", "176b", "chain of square islands in the caudal half"),
    ("101b", "163a", "shoulder bridge and a double row of islands"),
    ("120b", "178a", "lateral dots around the paired central patches"),
    ("153b", "173a", "narrow branching center and large lateral lobes"),
]


def solve(folder):
    from itertools import combinations
    from collections import Counter

    with (folder / "surveys.csv").open() as f:
        survey = {int(r["encounter"]): int(r["survey"]) for r in csv.DictReader(f)}
    with (folder / "surveys.csv").open() as f:
        frames = {int(r["encounter"]): int(r["photo_count"]) for r in csv.DictReader(f)}
    links = []
    for a, b, description in LINKS:
        for token in a, b:
            with Image.open(folder / f"E{token}.webp") as im:
                im.verify()
        i, j = int(a[:3]), int(b[:3])
        print(i, j, description)
        links.append((i, j))
    # Nineteen marked encounters for ten merges implies one triple and eight pairs.
    # Enumerate spanning forests, identifying duplicate presentations of a triple.
    valid = set()
    for edges in combinations(links, len(survey) - 197):
        vertices = set(t for e in edges for t in e)
        counts = Counter(survey[t] for t in vertices)
        if [counts[n] for n in range(1, 9)] != [0, 6, 3, 7, 0, 1, 1, 1]:
            continue
        groups = {i: {i} for i in survey}
        for i, j in edges:
            joined = groups[i] | groups[j]
            for t in joined:
                groups[t] = joined
        comp = [g for i, g in groups.items() if i == min(g)]
        if len(comp) != 197 or not all(
            len({survey[t] for t in g}) == len(g) for g in comp
        ):
            continue
        valid.add(tuple(sorted(tuple(sorted(g)) for g in comp if len(g) > 1)))
    print("distinct margin-consistent placements from the worked shortlist", len(valid))
    for g in sorted(valid):
        print("linked frames", sum(frames[t] for a in g for t in a), g)
    (solution,) = [g for g in valid if sum(frames[t] for a in g for t in a) == 116]
    return {"groups": list(map(list, solution))}


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    result = solve(folder)
    print(result)
    if "--write" in sys.argv:
        (folder / "answer.json").write_text(json.dumps(result) + "\n")
