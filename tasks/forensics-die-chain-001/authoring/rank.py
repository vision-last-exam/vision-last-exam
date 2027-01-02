"""Run the full solver with each query quarter-turn, without writing to assets."""

import contextlib
import io
import json
from pathlib import Path
import sys
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "solution"))
import solve

read = solve.read
results = {}
if len(sys.argv) > 1:
    results["0"] = {
        k: v
        for line in Path(sys.argv[1]).read_text().splitlines()
        for k, v in json.loads(line).items()
    }
for turns in range(len(results), 4):

    def rotated(path):
        im = read(path)
        return np.rot90(im, turns).copy() if path.name.startswith("q_") else im

    solve.read = rotated
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        for side in ("obv", "rev"):
            solve.solve(here.parent / "environment/assets", side)
    data = {
        k: v
        for line in buffer.getvalue().splitlines()
        for k, v in json.loads(line).items()
    }
    results[str(90 * turns)] = data
    print(
        turns * 90,
        [
            (s, rows[0]["id"], rows[0]["score"] - rows[1]["score"])
            for s, rows in data.items()
        ],
        flush=True,
    )
base = results.pop("0")
base["query_rotations_ccw"] = results
(here / "rankings.json").write_text(json.dumps(base, indent=2) + "\n", newline="\n")
