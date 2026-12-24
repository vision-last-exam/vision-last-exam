#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{"centers": [502, 549, 507, 541, 510, 535, 501, 575, 506, 562, 509, 553]}
JSON
