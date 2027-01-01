"""Aggregate the line-by-line readings in the worked collation."""

from pathlib import Path
from PIL import Image
import sys, json


def solve(book, idx):
    results = {}
    for p, row in book.items():
        totals = [0] * 4
        for w, (one, two) in row.items():
            assert len(one) == len(two) == idx[p][w]
            for (j, m), (k, n) in zip(one, two):
                totals[["aa", "ff", "af", "fa"].index(m + n)] += 1
        results[p] = totals[:2] + sorted(totals[2:])
        print(p, results[p])
    return results


if __name__ == "__main__":
    root = Path(sys.argv[1])
    idx = json.loads((root / "index.json").read_text())
    for p in idx:
        for i in [1, 2]:
            with Image.open(root / f"{p}{i}.webp") as img:
                img.verify()
    book = json.loads(Path(__file__).with_name("readings.json").read_text())
    answer = solve(book, idx)
    if "--write" in sys.argv:
        (root / "answer.json").write_text(json.dumps(answer) + "\n")
