"""Literal readings and the effect of substituting an earlier check total."""

from pathlib import Path
import sys, json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import review

root = Path(sys.argv[1])
x = review(root)
g = root.parent / "gt.json"
if not g.is_file():
    g = root.parents[1] / "tests/gt.json"
assert x == json.loads(g.read_text())
print("Independent readings", x)
# Replacing each of these common readings would change the result as follows.
for item, step in [
    ("first Hungarian thousands omitted", 1000),
    ("second Hungarian group 39 read as 29", 10000),
    ("combined Hungarian 19 read as 39", -20000),
]:
    print(item, "income[1] would be", x["income"][1] + step)
print("Substitute full intermediate balance, debt[0] and closing would each be zero.")
print(
    "Treat the detached 2 in the gold balance as 2,000, conversion would be",
    x["conversion"] - (2000 - 2) * 205,
)
print(
    "Use reconstructed Hungarian remnant instead of stated, conversion would be",
    x["conversion"] - 51000 * 205,
)
print(
    "Suppress Rhenish gold in the opening of the verso, debt[2] would be",
    x["debt"][2] - 164,
)
print(
    "Read an unnumbered penny sign at the second rate as a further penny, conversion would be",
    x["conversion"] - 86,
)
