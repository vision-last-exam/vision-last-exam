"""Reconstruct four counts from the annotated endpoint spans."""

import json
import sys
from pathlib import Path

spans = json.loads(Path(__file__).with_name("endpoint_spans.json").read_text())
counts = [0] * 4
for left, right in spans:
    assert 0 <= left <= right < 400
    counts[(left + right) // 200] += 1
Path(sys.argv[1]).write_text(json.dumps({"counts": counts}) + "\n")
