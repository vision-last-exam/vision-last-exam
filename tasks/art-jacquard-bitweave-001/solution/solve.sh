#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "exposition": "LOUISIANA PURCHASE EXPOSITION",
  "city": "ST. LOUIS",
  "year": 1904,
  "feature": "FESTIVAL HALL CENTRAL CASCADES",
  "manufacturer": "ANDERSON BROS",
  "manufacturer_location": "PATERSON, N.J."
}
EOF
