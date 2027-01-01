#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
"${VLE_PYTHON:-python3}" - "$workspace/answer.json" <<'PY'
import json
import sys
from collections import Counter
from math import comb
from pathlib import Path

# Camera diagrams from authoring/audit.py. Number the 2n visits from 1.
# For each underpass in traversal order, give its signed overpass visit.
diagrams = [
    [-10, 11, 14, 17, -18, 19, -20, 4, -12, 5],
    [18, -17, 16, -9, 12, -13, -22, 1, -20, 2, -10],
    [12, -11, 8, -17, 14, -15, -13, -5, 4, -7],
    [-20, -16, 17, -18, 2, 21, 23, -24, -19, -6, -14, 9],
    [14, -7, -17, -25, 24, -23, 8, 20, -5, -3, 6, 26, -9],
    [-17, 12, 1, -20, 8, -9, 6, -5, -3, 4],
    [16, 13, 18, -9, -20, -21, 2, 3, 12, -8, -17],
    [11, 18, 9, 1, 5, -21, 8, -7, 22, 4, -13],
]


def normalized_bracket(visits):
    n = len(visits)
    arcs = set(range(1, 2 * n + 1))
    under = sorted(arcs - set(map(abs, visits)))
    assert len(under) == n
    writhe = sum(1 if v > 0 else -1 for v in visits)
    result = Counter()
    for state in range(1 << n):
        parent = list(range(2 * n + 1))

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x

        loops = 2 * n
        for k, (u, v) in enumerate(zip(under, visits)):
            a, c = u, u % (2 * n) + 1
            b, d = abs(v), abs(v) % (2 * n) + 1
            if v > 0:
                b, d = d, b
            pairs = ((a, b), (c, d)) if state & (1 << k) else ((a, d), (b, c))
            for x, y in pairs:
                x, y = find(x), find(y)
                if x != y:
                    parent[x] = y
                    loops -= 1
        # Expand the loop factor (-A^2 - A^-2)^(loops-1).
        power = n - 2 * state.bit_count() + 3 * writhe
        sign = -1 if (loops - 1 + writhe) % 2 else 1
        for j in range(loops):
            result[power + 2 * (loops - 1) - 4 * j] += sign * comb(loops - 1, j)
    return {p: c for p, c in result.items() if c}


labels = {str(i): "unknot" if normalized_bracket(v) == {0: 1} else "knotted"
          for i, v in enumerate(diagrams, 1)}
Path(sys.argv[1]).write_text(json.dumps({"rope_knot_01": labels}) + "\n")
PY
