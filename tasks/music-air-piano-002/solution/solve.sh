#!/usr/bin/env bash
set -euo pipefail
ws="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$ws"
cat > "$ws/answer.json" <<'JSON'
{"A": 84, "B": 203}
JSON
