#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "lidar_01.png": {
      "parent": "ortho_08.png",
      "center_x": 97.65,
      "center_y": 140.52,
      "rotation_deg": 143.95
    },
    "lidar_02.png": {
      "parent": "ortho_06.png",
      "center_x": 131.67,
      "center_y": 92.22,
      "rotation_deg": 25.67
    },
    "lidar_03.png": {
      "parent": "ortho_11.png",
      "center_x": 148.57,
      "center_y": 157.45,
      "rotation_deg": 77.08
    },
    "lidar_04.png": {
      "parent": "ortho_07.png",
      "center_x": 137.77,
      "center_y": 113.89,
      "rotation_deg": 85.68
    },
    "lidar_05.png": {
      "parent": "ortho_02.png",
      "center_x": 136.09,
      "center_y": 149.7,
      "rotation_deg": 47.12
    },
    "lidar_06.png": {
      "parent": "ortho_03.png",
      "center_x": 91.95,
      "center_y": 133.92,
      "rotation_deg": 116.54
    },
    "lidar_07.png": {
      "parent": "ortho_13.png",
      "center_x": 104.55,
      "center_y": 96.05,
      "rotation_deg": 256.97
    },
    "lidar_08.png": {
      "parent": "ortho_10.png",
      "center_x": 91.68,
      "center_y": 126.33,
      "rotation_deg": 226.18
    },
    "lidar_09.png": {
      "parent": "ortho_05.png",
      "center_x": 163.47,
      "center_y": 143.7,
      "rotation_deg": 279.04
    },
    "lidar_10.png": {
      "parent": "ortho_12.png",
      "center_x": 127.99,
      "center_y": 151.8,
      "rotation_deg": 238.32
    },
    "lidar_11.png": {
      "parent": "ortho_01.png",
      "center_x": 89.97,
      "center_y": 113.14,
      "rotation_deg": 81.69
    },
    "lidar_12.png": {
      "parent": "ortho_04.png",
      "center_x": 163.35,
      "center_y": 117.98,
      "rotation_deg": 29.31
    },
    "lidar_13.png": {
      "parent": "ortho_09.png",
      "center_x": 151.99,
      "center_y": 148.06,
      "rotation_deg": 38.37
    }
  }
}
EOF
