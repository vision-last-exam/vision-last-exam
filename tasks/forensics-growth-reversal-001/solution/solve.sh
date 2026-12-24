#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{"bounds": [19, 27, 53, 65, 84, 91, 119, 128, 152, 166, 192, 198, 222, 232]}
JSON
