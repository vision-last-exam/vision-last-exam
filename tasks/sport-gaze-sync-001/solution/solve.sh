#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{"start_seconds": 22.577822, "last_apex_seconds": 27.5275}
EOF
