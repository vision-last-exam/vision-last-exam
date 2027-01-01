"""Count all partitions satisfying only the published non-image constraints."""

import csv, sys
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from math import prod
from pathlib import Path


def count(d):
    photos = defaultdict(list)
    with (d / "surveys.csv").open() as f:
        for row in csv.DictReader(f):
            photos[int(row["survey"])].append(int(row["photo_count"]))
    deg = (0, 6, 3, 7, 0, 1, 1, 1)
    sums = Counter({0: 1})
    for j, t in enumerate(deg, 1):
        # Coefficients of a bivariate generating function for encounter count and frame count.
        ways = Counter({(0, 0): 1})
        for n in photos[j]:
            next_counts = ways.copy()
            for (k, s), weight in ways.items():
                if k < t:
                    next_counts[k + 1, s + n] += weight
            ways = next_counts
        q = Counter()
        for (k, s), weight in ways.items():
            if k == t:
                for before, factor in sums.items():
                    q[before + s] += weight * factor
        sums = q

    @lru_cache(None)
    def pairs(cnt):
        if sum(cnt) == 0:
            return 1
        a = next(i for i, x in enumerate(cnt) if x)
        val = 0
        for b in range(a + 1, len(cnt)):
            if cnt[b]:
                rem = list(cnt)
                rem[a] -= 1
                rem[b] -= 1
                val += cnt[b] * pairs(tuple(rem))
        return val

    groupings = 0
    for triple in combinations(range(8), 3):
        if not all(deg[i] for i in triple):
            continue
        rest = tuple(n - int(i in triple) for i, n in enumerate(deg))
        groupings += prod(deg[i] for i in triple) * pairs(rest)
    print(
        "eligible subsets",
        sums[116],
        "groupings per subset",
        groupings,
        "total",
        sums[116] * groupings,
    )


if __name__ == "__main__":
    count(Path(sys.argv[1]))
