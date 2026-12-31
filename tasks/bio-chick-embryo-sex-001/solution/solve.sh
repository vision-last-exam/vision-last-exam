#!/usr/bin/env bash
set -euo pipefail
# Oracle: the female cohort per pair is fixed by the construction recorded in tests/gt.json.
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'JSON' > "$workspace/answer.json"
{"female_cohort": {"pair_1": "B", "pair_2": "A", "pair_3": "A", "pair_4": "A", "pair_5": "A"}}
JSON
