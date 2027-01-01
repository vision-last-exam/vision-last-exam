"""File-only checks. Inspect channel geometry separately as explained in derivation.md."""

import sys
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import root, records, summarize, assign, evidence
from itertools import permutations
import numpy as np

q, labels, y = records(root)
print(summarize(q, labels, y), flush=True)
for name, values in [
    ("light", [x.mean((1, 2)) for x in q]),
    ("saturated", [(x > 230).mean((1, 2)) for x in q]),
    ("rise", [(x.astype(float) - x[:1]).clip(0).mean((1, 2)) for x in q]),
]:
    for rank in [False, True]:
        mat = evidence(values, y, rank)
        out = [assign(t, labels)[0] for t in mat]
        full = mat.mean(0)
        print(
            name,
            "rank" if rank else "linear",
            assign(full, labels),
            Counter(out),
            flush=True,
        )
        if rank and name == "light":
            print(
                "rivals",
                sorted(
                    [
                        (
                            float(full[np.arange(6), p].sum()),
                            "".join(labels[i] for i in p),
                        )
                        for p in permutations(range(6))
                    ],
                    reverse=True,
                )[:6],
            )
            print(
                "leave one setting out",
                Counter(
                    assign(np.delete(mat, k, axis=0).mean(0), labels)[0]
                    for k in range(len(mat))
                ),
            )
for a, e in zip(labels, y):
    # Before the return surge, report field shape averaged in successive camera intervals.
    pre = e[:8000].reshape(-1, 250).mean(1)
    print(a, "before", np.rint(pre * 100).astype(int).tolist(), flush=True)
for i, v in enumerate(q, 1):
    print("V", i, "pre-stroke means", v.mean((1, 2)).round(2).tolist(), flush=True)
