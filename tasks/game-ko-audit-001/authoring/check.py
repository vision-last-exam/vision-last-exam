"""Cross-check both source readings and both implementations of the Go rules."""

import json
import sys
from pathlib import Path

import build

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import recover

text = (root / "authoring/score18.txt").read_text().split()
board = recover.decode()
assert text == board
print("Identical full moves", len(board))
from collections import Counter

counts = Counter(text)
print("Points revisited", sum(i > 1 for i in counts.values()))
print("Extra moves", sum(i - 1 for i in counts.values()))
gt = json.loads((root / "tests/gt.json").read_text())
assert recover.solve(board) == gt
assert build.census(list(map(build.loc, text))) == gt
print("Reference, independent census and stored labels agree")
