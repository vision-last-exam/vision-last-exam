"""Two explicit random-guess models for the frozen targets."""

from functools import cache
from math import factorial
import json
from pathlib import Path

p = Path(__file__).resolve().parents[1]
a = sorted(
    round(100 * v) for v in json.loads((p / "tests/gt.json").read_text()).values()
)
n = len(a)
tol = 1800


@cache
def count(mask):
    i = mask.bit_count()
    if i == n:
        return 1
    return sum(
        count(mask | (1 << j))
        for j in range(n)
        if not mask & (1 << j) and abs(a[i] - a[j]) <= tol
    )


print("Upper bound, independent continuous uniform [0,1000]:", (36 / 1000) ** n)
print(
    "Passing permutations of exact multiset:",
    count(0),
    "/",
    factorial(n),
    "=",
    count(0) / factorial(n),
)
print(
    "Maximum targets hit by one constant:",
    max(sum(0 <= x - y <= 2 * tol for x in a) for y in a),
)
