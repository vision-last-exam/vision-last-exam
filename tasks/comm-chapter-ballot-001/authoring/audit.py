"""Check the card union and demonstrate why a tally does not identify a roll."""

import sys, json
from pathlib import Path
from collections import Counter

task = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(task / "solution"))
from infer import tally

a = Path(sys.argv[1])
p = a.parent / "readings.json"
if not p.exists():
    p = task / "solution" / "readings.json"
cards = json.loads(p.read_text())
assert set(cards) == {x.name for x in a.glob("record_*.webp")}
entries = [r for c in cards.values() for r in c]
q = tally(cards)
s = "".join(q["columns"])
print("cards / declarations / roll", len(cards), len(entries), len(s))
print(
    "count without proxy expansion",
    sorted(Counter(r["recipient"] for r in entries).items()),
)
print(
    "after expansion",
    sorted(Counter(s.upper()).items()),
    "proxy marks",
    sum(c.islower() for c in s),
)
assert q == tally(dict(reversed(list(cards.items()))))
g = a.parent / "gt.json"
if not g.exists():
    g = task / "tests" / "gt.json"
assert q == json.loads(g.read_text())
pairs = sum(
    x != y for i, x in enumerate(s) for y in s[:i] if x.isupper() and y.isupper()
)
print(
    "distinct single direct-vote swaps preserving all totals and proxy positions", pairs
)
print("choices", q)
