#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "scenes": {
    "scene_A": {
      "camera_grid": [
        ["view_14", "view_11", "view_04", "view_13", "view_15"],
        ["view_09", "view_21", "view_12", "view_16", "view_02"],
        ["view_10", "view_18", "view_17", "view_01", "view_20"],
        ["view_23", "view_22", "view_19", "view_03", "view_06"],
        ["view_07", "view_24", "view_25", "view_08", "view_05"]
      ],
      "disparities": {
        "p1": 1.6646,
        "p2": -0.2729,
        "p3": 1.5629,
        "p4": 2.0165,
        "p5": 1.2663,
        "p6": 0.8727,
        "p7": 0.2329,
        "p8": 2.2911
      }
    },
    "scene_B": {
      "camera_grid": [
        ["view_11", "view_14", "view_04", "view_07", "view_13"],
        ["view_12", "view_15", "view_02", "view_23", "view_03"],
        ["view_25", "view_16", "view_09", "view_24", "view_21"],
        ["view_22", "view_19", "view_18", "view_08", "view_17"],
        ["view_05", "view_01", "view_10", "view_20", "view_06"]
      ],
      "disparities": {
        "p1": -3.0373,
        "p2": -2.4531,
        "p3": -2.6656,
        "p4": -0.4284,
        "p5": -2.6114,
        "p6": -0.9824,
        "p7": -0.5777,
        "p8": -0.6398
      }
    }
  }
}
EOF
