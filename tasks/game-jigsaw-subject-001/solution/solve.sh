#!/usr/bin/env bash
set -euo pipefail
ws="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$ws"
cat > "$ws/answer.json" <<'JSON'
{"A":"rabbit","B":"Marilyn Monroe","C":"Albert Einstein","D":"dog"}
JSON
