#!/usr/bin/env bash
# Reference oracle for med-histology-stack-001 (3-section sub-FOV stack with 15 matched-pair distractors).
# Writes verified MIIT Sec 6 (480 um) -> Sec 8 (260 um) -> Sec 10 (260 um) GT to /workspace/answer.json.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "ref_01": {
    "mid_id": "mid_03",
    "mid_chirality": "flipped",
    "mid_ccw_deg": 151.9,
    "ihc_id": "ihc_11",
    "ihc_chirality": "flipped",
    "ihc_ccw_deg": 19.3
  },
  "ref_02": {
    "mid_id": "mid_18",
    "mid_chirality": "unflipped",
    "mid_ccw_deg": 152.7,
    "ihc_id": "ihc_19",
    "ihc_chirality": "unflipped",
    "ihc_ccw_deg": 163.8
  },
  "ref_03": {
    "mid_id": "mid_06",
    "mid_chirality": "unflipped",
    "mid_ccw_deg": 290.4,
    "ihc_id": "ihc_20",
    "ihc_chirality": "unflipped",
    "ihc_ccw_deg": 201.2
  },
  "ref_04": {
    "mid_id": "mid_16",
    "mid_chirality": "unflipped",
    "mid_ccw_deg": 205.5,
    "ihc_id": "ihc_01",
    "ihc_chirality": "flipped",
    "ihc_ccw_deg": 223.1
  },
  "ref_05": {
    "mid_id": "mid_02",
    "mid_chirality": "flipped",
    "mid_ccw_deg": 252.7,
    "ihc_id": "ihc_08",
    "ihc_chirality": "flipped",
    "ihc_ccw_deg": 293.6
  }
}
EOF
