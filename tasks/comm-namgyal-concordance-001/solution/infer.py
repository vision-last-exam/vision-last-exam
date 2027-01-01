"""Demonstrate the collation with readings of the surrounding words. Hide the center during lookup."""

from pathlib import Path
from collections import Counter, defaultdict
import json, csv, sys, re
from PIL import Image


def solve(folder):
    text = json.loads(Path(__file__).with_name("readings.json").read_text())
    cards = defaultdict(Counter)
    with open(folder / "slips.csv", encoding="utf-8") as f:
        for a, target, b in list(csv.reader(f))[1:]:
            cards[a, b][target.split()[0]] += 1
    assert len(cards) == 122 and all(len(c) == 1 for c in cards.values())
    mixed = []
    for n in range(1, 34):
        with Image.open(folder / f"F{n:02}.webp") as im:
            im.verify()
        # Locate the ends. Do not use the reading of the first vowel in the center pair.
        line = " ".join(text[str(n)])
        words = re.findall(r"[^\s/]+", line)
        locations = [
            i
            for i, y in enumerate(words[:-1])
            if y in {"swa", "swA"} and words[i + 1] in {"hA", "hA+o"}
        ]
        variants = []
        for z in locations:
            # Skip both tokens of the target, keeping other occurrences intact.
            left = " ".join(words[max(z - 4, 0) : z])
            right = " ".join(words[z + 2 : z + 6])
            c = cards[left, right]
            (kind,) = list(c)
            assert c[kind] > 0
            c[kind] -= 1
            variants.append(kind)
        assert len(variants) >= 2
        print(n, " ".join(variants))
        if len(set(variants)) == 2:
            mixed.append(n)
    assert all(c.total() == 0 for c in cards.values())
    return {"mixed": mixed}


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    result = solve(folder)
    if "--write" in sys.argv:
        (folder / "answer.json").write_text(json.dumps(result) + "\n")
    print(result)
