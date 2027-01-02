#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{"R01": [1838.6, 839.0], "R02": [827.9, 1682.8], "R03": [790.0, 1218.4], "R04": [1492.1, 579.2], "R05": [1392.3, 632.1], "R06": [1795.0, 780.1], "R07": [782.6, 1410.0], "R08": [1381.8, 445.8]}
EOF
