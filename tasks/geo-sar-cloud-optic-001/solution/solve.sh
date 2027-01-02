#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}"
cat > "${WORKSPACE_DIR}/answer.json" <<'EOF'
{
  "matches": {
    "sar_01.png": {
      "parent": "optical_09.png",
      "center_x": 240.4,
      "center_y": 189.0,
      "rotation_deg": 120.66
    },
    "sar_02.png": {
      "parent": "optical_13.png",
      "center_x": 266.13,
      "center_y": 113.84,
      "rotation_deg": 298.31
    },
    "sar_03.png": {
      "parent": "optical_02.png",
      "center_x": 220.36,
      "center_y": 249.76,
      "rotation_deg": 123.16
    },
    "sar_04.png": {
      "parent": "optical_10.png",
      "center_x": 85.63,
      "center_y": 165.8,
      "rotation_deg": 235.7
    },
    "sar_05.png": {
      "parent": "optical_07.png",
      "center_x": 169.32,
      "center_y": 185.38,
      "rotation_deg": 280.64
    },
    "sar_06.png": {
      "parent": "optical_12.png",
      "center_x": 196.62,
      "center_y": 207.4,
      "rotation_deg": 228.85
    },
    "sar_07.png": {
      "parent": "optical_11.png",
      "center_x": 181.18,
      "center_y": 226.78,
      "rotation_deg": 236.4
    },
    "sar_08.png": {
      "parent": "optical_01.png",
      "center_x": 156.24,
      "center_y": 276.19,
      "rotation_deg": 328.12
    },
    "sar_09.png": {
      "parent": "optical_08.png",
      "center_x": 128.93,
      "center_y": 285.19,
      "rotation_deg": 267.42
    },
    "sar_10.png": {
      "parent": "optical_06.png",
      "center_x": 154.6,
      "center_y": 133.37,
      "rotation_deg": 179.66
    },
    "sar_11.png": {
      "parent": "optical_05.png",
      "center_x": 215.25,
      "center_y": 170.73,
      "rotation_deg": 318.6
    },
    "sar_12.png": {
      "parent": "optical_03.png",
      "center_x": 83.36,
      "center_y": 157.96,
      "rotation_deg": 206.28
    },
    "sar_13.png": {
      "parent": "optical_04.png",
      "center_x": 170.64,
      "center_y": 159.16,
      "rotation_deg": 322.23
    }
  }
}
EOF
