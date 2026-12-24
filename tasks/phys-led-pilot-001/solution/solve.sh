#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{"onsets": [5, 14, 24, 40, 49, 58, 67, 77, 100, 125, 149, 164, 188, 213, 237, 261, 285, 310, 334, 381, 407, 430, 454, 478, 527, 575, 599]}
JSON
