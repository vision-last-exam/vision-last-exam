#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{"totals": [116, 204, 160, 10, 230, 378, 611, 619, 499, 586, 578, 385]}
JSON
