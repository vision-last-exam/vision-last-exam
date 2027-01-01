"""Sensitivity of the exceptions to transcription and co-attendance controls."""

import json, sys, itertools, collections
from pathlib import Path

d = Path(sys.argv[1]).parent
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import solve, READINGS

R = [t["names"] for t in json.loads((d / "register.json").read_text())]
assert R == READINGS
out = solve(R)
print("mentions", sum(map(len, R)), "distinct", sum(len(set(t)) for t in R))
print("full", out)
print("use first instead", solve(["".join(dict.fromkeys(t)) for t in R]))
print(
    "delete duplicate mentions",
    solve(["".join(c for c in t if t.count(c) == 1) for t in R]),
)
swaps = collections.Counter()
omit = collections.Counter()
for i, t in enumerate(R):
    keep = "".join(dict.fromkeys(t[::-1]))[::-1]
    for j in range(len(keep) - 1):
        altered = keep[:j] + keep[j : j + 2][::-1] + keep[j + 2 :]
        swaps[solve(R[:i] + [altered] + R[i + 1 :]) == out] += 1
    for c in keep:
        omit[solve(R[:i] + [keep.replace(c, "")] + R[i + 1 :]) == out] += 1
print("same attendance and all co-occurrences, adjacent swap, still correct?", swaps)
print("single entry deleted, still correct?", omit)
for j in range(42):
    res = solve(R[:j] + [""] + R[j + 1 :])
    if len(res["changes"]) != len(out["changes"]):
        print("roll", j + 1, "omitted", res)
for a, b, count, rolls in out["changes"]:
    print(
        a,
        b,
        "usual",
        [j for j, s in enumerate(R, 1) if 0 <= s.rfind(a) < s.rfind(b)],
        "reverse",
        rolls,
    )
