#!/usr/bin/env bash
# Reference oracle for med-histology-serial-001.
# Writes verified MIIT serial cross-stain bijection, chirality, and ccw_deg GT to /workspace/answer.json.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "hes_01": {
    "ihc_id": "ihc_03",
    "chirality": "unflipped",
    "ccw_deg": 133.9
  },
  "hes_02": {
    "ihc_id": "ihc_05",
    "chirality": "unflipped",
    "ccw_deg": 314.6
  },
  "hes_03": {
    "ihc_id": "ihc_02",
    "chirality": "flipped",
    "ccw_deg": 208.0
  },
  "hes_04": {
    "ihc_id": "ihc_01",
    "chirality": "unflipped",
    "ccw_deg": 47.0
  },
  "hes_05": {
    "ihc_id": "ihc_04",
    "chirality": "flipped",
    "ccw_deg": 259.4
  }
}
EOF
