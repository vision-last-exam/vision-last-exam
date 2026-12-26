"""Verify that any frame offset within a four-frame hold gives the same answer."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from solve import decode, run

if __name__ == "__main__":
    p = Path(__file__).resolve().parents[1]
    reference = json.loads((p / "tests/gt.json").read_text())
    for offset in range(4):
        assert run(decode(p / "environment/assets/traffic.mp4", offset)) == reference
        print("offset", offset, "48/48", flush=True)
