#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "nissl_01.png": {
      "parent": "stpt_11.png",
      "center_x": 154.46,
      "center_y": 101.6,
      "rotation_deg": 205.51
    },
    "nissl_02.png": {
      "parent": "stpt_04.png",
      "center_x": 149.13,
      "center_y": 135.32,
      "rotation_deg": 252.67
    },
    "nissl_03.png": {
      "parent": "stpt_10.png",
      "center_x": 254.96,
      "center_y": 137.51,
      "rotation_deg": 215.96
    },
    "nissl_04.png": {
      "parent": "stpt_02.png",
      "center_x": 158.62,
      "center_y": 105.78,
      "rotation_deg": 341.56
    },
    "nissl_05.png": {
      "parent": "stpt_13.png",
      "center_x": 197.98,
      "center_y": 111.54,
      "rotation_deg": 49.28
    },
    "nissl_06.png": {
      "parent": "stpt_12.png",
      "center_x": 230.45,
      "center_y": 244.72,
      "rotation_deg": 308.54
    },
    "nissl_07.png": {
      "parent": "stpt_05.png",
      "center_x": 268.42,
      "center_y": 187.59,
      "rotation_deg": 240.92
    },
    "nissl_08.png": {
      "parent": "stpt_06.png",
      "center_x": 281.13,
      "center_y": 167.93,
      "rotation_deg": 62.68
    },
    "nissl_09.png": {
      "parent": "stpt_07.png",
      "center_x": 119.61,
      "center_y": 228.08,
      "rotation_deg": 16.82
    },
    "nissl_10.png": {
      "parent": "stpt_03.png",
      "center_x": 142.36,
      "center_y": 255.38,
      "rotation_deg": 43.61
    },
    "nissl_11.png": {
      "parent": "stpt_09.png",
      "center_x": 127.68,
      "center_y": 173.56,
      "rotation_deg": 104.54
    },
    "nissl_12.png": {
      "parent": "stpt_01.png",
      "center_x": 252.72,
      "center_y": 150.23,
      "rotation_deg": 314.56
    },
    "nissl_13.png": {
      "parent": "stpt_08.png",
      "center_x": 242.45,
      "center_y": 130.64,
      "rotation_deg": 250.33
    }
  }
}
EOF
