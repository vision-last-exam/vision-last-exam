#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "points": [
    {
      "point_id": "C1-P1",
      "state": "solid_bonded"
    },
    {
      "point_id": "C1-P2",
      "state": "hollow_delaminated"
    },
    {
      "point_id": "C2-P1",
      "state": "hollow_delaminated"
    },
    {
      "point_id": "C2-P2",
      "state": "solid_bonded"
    },
    {
      "point_id": "C3-P1",
      "state": "hollow_delaminated"
    },
    {
      "point_id": "C3-P2",
      "state": "solid_bonded"
    },
    {
      "point_id": "C4-P1",
      "state": "solid_bonded"
    },
    {
      "point_id": "C4-P2",
      "state": "hollow_delaminated"
    }
  ]
}
EOF
