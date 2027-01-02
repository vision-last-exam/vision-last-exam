#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}"
cat <<'EOF' > "${WORKSPACE_DIR}/answer.json"
{
  "alignments": {
    "cam_01": {
      "heading_deg": 16.78,
      "radar_id": "radar_02"
    },
    "cam_02": {
      "heading_deg": 247.54,
      "radar_id": "radar_01"
    },
    "cam_03": {
      "heading_deg": 315.72,
      "radar_id": "radar_11"
    },
    "cam_04": {
      "heading_deg": 172.32,
      "radar_id": "radar_12"
    },
    "cam_05": {
      "heading_deg": 184.92,
      "radar_id": "radar_07"
    },
    "cam_06": {
      "heading_deg": 103.69,
      "radar_id": "radar_04"
    },
    "cam_07": {
      "heading_deg": 68.4,
      "radar_id": "radar_05"
    },
    "cam_08": {
      "heading_deg": 138.44,
      "radar_id": "radar_06"
    },
    "cam_09": {
      "heading_deg": 339.51,
      "radar_id": "radar_10"
    },
    "cam_10": {
      "heading_deg": 55.49,
      "radar_id": "radar_08"
    },
    "cam_11": {
      "heading_deg": 237.39,
      "radar_id": "radar_09"
    },
    "cam_12": {
      "heading_deg": 288.44,
      "radar_id": "radar_03"
    }
  }
}
EOF
