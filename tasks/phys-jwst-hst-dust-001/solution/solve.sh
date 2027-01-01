#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "jwst_01.png": {
      "parent": "hst_03.png",
      "center_x": 118.69,
      "center_y": 147.12,
      "rotation_deg": 304.9
    },
    "jwst_02.png": {
      "parent": "hst_09.png",
      "center_x": 114.81,
      "center_y": 140.76,
      "rotation_deg": 282.69
    },
    "jwst_03.png": {
      "parent": "hst_05.png",
      "center_x": 148.46,
      "center_y": 113.08,
      "rotation_deg": 180.51
    },
    "jwst_04.png": {
      "parent": "hst_01.png",
      "center_x": 144.26,
      "center_y": 117.43,
      "rotation_deg": 281.81
    },
    "jwst_05.png": {
      "parent": "hst_07.png",
      "center_x": 95.43,
      "center_y": 147.7,
      "rotation_deg": 354.54
    },
    "jwst_06.png": {
      "parent": "hst_10.png",
      "center_x": 106.39,
      "center_y": 87.03,
      "rotation_deg": 298.37
    },
    "jwst_07.png": {
      "parent": "hst_04.png",
      "center_x": 106.83,
      "center_y": 121.02,
      "rotation_deg": 355.19
    },
    "jwst_08.png": {
      "parent": "hst_11.png",
      "center_x": 153.64,
      "center_y": 91.17,
      "rotation_deg": 182.88
    },
    "jwst_09.png": {
      "parent": "hst_06.png",
      "center_x": 137.77,
      "center_y": 79.63,
      "rotation_deg": 358.09
    },
    "jwst_10.png": {
      "parent": "hst_08.png",
      "center_x": 106.31,
      "center_y": 163.72,
      "rotation_deg": 225.53
    },
    "jwst_11.png": {
      "parent": "hst_02.png",
      "center_x": 123.59,
      "center_y": 88.42,
      "rotation_deg": 199.47
    }
  }
}
EOF
