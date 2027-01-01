#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
"${VLE_PYTHON:-python3}" - "$workspace/answer.json" <<'PY'
import json
import sys
from pathlib import Path

# Ordered slot exchanges involving the tracked cup, from authoring/audit.py.
paths = {
    "v4_vid_01": (10, [(9, 10)] * 3 + [(8, 9)] * 2 + [(9, 10)] * 14),
    "v4_vid_02": (1, [(1, 2)] * 3 + [(2, 3), (3, 4), (4, 5), (5, 6),
                      (5, 6), (4, 5), (3, 4), (2, 3), (1, 2), (1, 2)]
                      + [(2, 3)] * 5),
}
slots = {}
for clip, (slot, exchanges) in paths.items():
    for a, b in exchanges:
        assert slot in (a, b)
        slot = b if slot == a else a
    slots[clip] = slot
answer = {"greyscale_noplaque_video_v4": slots}
Path(sys.argv[1]).write_text(json.dumps(answer) + "\n")
PY
