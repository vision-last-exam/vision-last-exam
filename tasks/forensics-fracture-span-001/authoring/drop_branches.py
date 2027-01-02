"""Post hoc sensitivity to misplaced side branches. Use the same candidate list and weights."""

import itertools, json
from pathlib import Path
from controls import attach, base, err

L = json.loads(Path("authoring/candidates.json").read_text())
for count in range(4):
    for names in itertools.combinations("EFG", count):
        links = [row for row in L if not set(row[2]).intersection(names)]
        rank, used, gap = attach(links, base)
        outcome = "no endpoint" if not rank else (rank[0][2], err(rank[0][1]))
        print(
            "excluded",
            "".join(names) or "none",
            "best",
            outcome,
            "contacts",
            " ".join(k for k, x in used),
            flush=True,
        )
