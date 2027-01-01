"""Deterministic no-media guesses. Grading is a separate step.

python authoring/controls.py prompt /tmp/first.json
python authoring/controls.py tables /tmp/second.json
"""

import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def guess(mode):
    prompt = (ROOT / "instruction.md").read_text(encoding="utf8")
    # Give the controls both frame counts for free, without opening any media.
    # Guess no missing rounds and no permutation.
    a, b = list(range(20)), list(range(18))
    addresses = [f"{n:06X}" for n in range(1, 5)]
    hip, minute = 1, "12:00"
    if mode == "tables":
        assets = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
        (assets / "TRACKS-LICENSE.txt").read_text(encoding="utf8")
        with (assets / "tracks.csv").open() as stream:
            reports = list(csv.DictReader(stream))
        minute = Counter(r["utc"][:5] for r in reports).most_common(1)[0][0]
        counts = Counter(r["icao24"] for r in reports if r["utc"][:5] == minute)
        addresses = [a for a, _ in counts.most_common(4)]
        with (assets / "stars.csv").open() as stream:
            hip = int(min(csv.DictReader(stream), key=lambda r: float(r["mag"]))["hip"])
    else:
        assert mode == "prompt"
    out = {
        "a": a,
        "b": b,
        "utc": minute,
        "planes": [[ident, 38000, hip, []] for ident in addresses[:3]],
    }
    if "`crossing`" in prompt:
        out["crossing"] = addresses[3]
    return out


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(json.dumps(guess(sys.argv[1])) + "\n", encoding="utf8")
