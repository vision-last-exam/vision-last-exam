#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}"
cat > "${WORKSPACE_DIR}/answer.json" <<'EOF'
{
  "matches": {
    "t2w_01.png": {
      "parent": "t1w_03.png",
      "center_x": 149.94,
      "center_y": 251.6,
      "rotation_deg": 252.76
    },
    "t2w_02.png": {
      "parent": "t1w_02.png",
      "center_x": 319.01,
      "center_y": 188.03,
      "rotation_deg": 204.73
    },
    "t2w_03.png": {
      "parent": "t1w_12.png",
      "center_x": 81.04,
      "center_y": 137.92,
      "rotation_deg": 165.74
    },
    "t2w_04.png": {
      "parent": "t1w_11.png",
      "center_x": 199.53,
      "center_y": 76.96,
      "rotation_deg": 327.82
    },
    "t2w_05.png": {
      "parent": "t1w_10.png",
      "center_x": 179.51,
      "center_y": 98.98,
      "rotation_deg": 115.92
    },
    "t2w_06.png": {
      "parent": "t1w_07.png",
      "center_x": 183.89,
      "center_y": 270.37,
      "rotation_deg": 60.97
    },
    "t2w_07.png": {
      "parent": "t1w_09.png",
      "center_x": 145.36,
      "center_y": 217.31,
      "rotation_deg": 315.78
    },
    "t2w_08.png": {
      "parent": "t1w_01.png",
      "center_x": 207.66,
      "center_y": 93.13,
      "rotation_deg": 69.43
    },
    "t2w_09.png": {
      "parent": "t1w_08.png",
      "center_x": 115.18,
      "center_y": 278.39,
      "rotation_deg": 203.24
    },
    "t2w_10.png": {
      "parent": "t1w_05.png",
      "center_x": 207.79,
      "center_y": 236.87,
      "rotation_deg": 118.74
    },
    "t2w_11.png": {
      "parent": "t1w_06.png",
      "center_x": 182.21,
      "center_y": 244.91,
      "rotation_deg": 152.08
    },
    "t2w_12.png": {
      "parent": "t1w_13.png",
      "center_x": 230.79,
      "center_y": 214.01,
      "rotation_deg": 150.82
    },
    "t2w_13.png": {
      "parent": "t1w_04.png",
      "center_x": 235.63,
      "center_y": 98.33,
      "rotation_deg": 34.95
    }
  }
}
EOF
