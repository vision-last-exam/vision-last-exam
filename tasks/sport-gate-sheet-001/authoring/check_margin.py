"""Reconstruct from public evidence, then audit the joint score and omissions."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.special import logsumexp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from resolve import infer, rank, sheet, correlations, evidence


def audit(visual, records):
    table = evidence(visual, records)
    (best, answer), (second, other) = rank(table)
    truth = json.loads((ROOT / "tests/gt.json").read_bytes())
    print(f"Score {best:.6f}, next {second:.6f}. Correct {answer == truth}.")
    assert answer == truth and best > second
    for name in ("rows", "columns"):
        print("Runner-up differs at", name,
              [i for i, (a, b) in enumerate(zip(answer[name], other[name]), 1) if a != b])
    # Independent local matches ignore the shared row and column constraints.
    actual = np.array([7*(i-1)+j-1 for i in truth["rows"] for j in truth["columns"]])
    local = logsumexp(10*correlations(visual, records), axis=0)
    print("Local first choices correct", int((local.argmax(1) == actual).sum()), "of 56")
    print("Distinct records selected locally", len(np.unique(local.argmax(1))), flush=True)

    # Leave all permutations in contention. Mask only the specified visual evidence.
    for kind, indices in [("one passage", np.ndindex(8, 7)),
                          ("one lap", ((i, slice(None)) for i in range(8))),
                          ("one gate", ((slice(None), j) for j in range(7)))]:
        failures, margins = [], []
        for i, j in indices:
            partial = table.copy()
            partial[i, :, j, :, :] = 0
            (s, pred), (s2, _) = rank(partial)
            margins.append(s - s2)
            if pred != truth or s <= s2 + 1e-10:
                failures.append([None if isinstance(v, slice) else v+1 for v in (i, j)])
        print(f"Without {kind}, {len(margins)-len(failures)}/{len(margins)} correct. "
              f"Smallest top-two margin {min(margins):.6f}. Failed omissions {failures}.", flush=True)


if __name__ == "__main__":
    workspace = ROOT / "environment/assets"
    with tempfile.TemporaryDirectory() as tmp:
        track = Path(tmp) / "map"
        subprocess.run([sys.executable, "-I", "-B", str(ROOT / "solution/reconstruct.py"),
                        str(workspace), str(track)], check=True)
        visual = infer(workspace, track)
    audit(visual, sheet(workspace / "sheet.csv"))
