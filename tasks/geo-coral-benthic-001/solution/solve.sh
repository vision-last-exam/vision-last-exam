#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "labels": {
    "Q01_p01": "CCA",
    "Q02_p01": "MA",
    "Q03_p01": "CORAL",
    "Q04_p01": "CORAL",
    "Q04_p02": "MA",
    "Q05_p01": "TURF",
    "Q06_p01": "MA",
    "Q07_p01": "MA",
    "Q07_p02": "CCA",
    "Q08_p01": "CCA",
    "Q08_p02": "MA",
    "Q09_p01": "CORAL",
    "Q10_p01": "TURF",
    "Q11_p01": "CORAL",
    "Q11_p02": "CCA",
    "Q12_p01": "CORAL",
    "Q12_p02": "TURF",
    "Q13_p01": "TURF",
    "Q14_p01": "CCA",
    "Q14_p02": "TURF"
  }
}
EOF
