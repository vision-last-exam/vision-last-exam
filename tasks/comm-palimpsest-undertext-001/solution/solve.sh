#!/usr/bin/env bash
# Oracle: writes the published readings of the requested spans.
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{"L2": "ψηφίσασθαι", "L3": "τούτους"}
EOF
