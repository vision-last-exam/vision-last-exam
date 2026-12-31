#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
"${VLE_PYTHON:-python3}" - "$workspace/answer.json" <<'PY'
import json
import sys
from pathlib import Path

# Reference crossing signs in the camera plane. See authoring/audit.py.
crossings = {
    "AB": "+-+-", "AC": "--", "AD": "-+", "AE": "+---",
    "BC": "-+-+", "BD": "++", "BE": "-+--",
    "CD": "++--", "CE": "-+", "DE": "-++-",
}
pairs = {}
for pair, signs in crossings.items():
    total = signs.count("+") - signs.count("-")
    assert total % 2 == 0
    pairs[pair] = abs(total) // 2

answer = {"ultra_5loop_links": {"link5_01": pairs}}
Path(sys.argv[1]).write_text(json.dumps(answer) + "\n")
PY
