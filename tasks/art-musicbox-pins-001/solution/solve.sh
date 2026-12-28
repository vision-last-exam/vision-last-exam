#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "count": 7,
  "centers": [[230,254],[343,154],[477,278],[526,170],[563,93],[708,225],[836,143]]
}
EOF
