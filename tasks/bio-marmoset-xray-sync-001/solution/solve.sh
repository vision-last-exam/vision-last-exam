#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "still_01": {
    "clip": "clip_A",
    "frame": 407
  },
  "still_02": {
    "clip": "clip_A",
    "frame": 364
  },
  "still_03": {
    "clip": "clip_A",
    "frame": 537
  },
  "still_04": {
    "clip": "clip_B",
    "frame": 753
  },
  "still_05": {
    "clip": "clip_C",
    "frame": 95
  },
  "still_06": {
    "clip": "clip_A",
    "frame": 75
  },
  "still_07": {
    "clip": "clip_B",
    "frame": 648
  },
  "still_08": {
    "clip": "clip_A",
    "frame": 110
  },
  "still_09": {
    "clip": "clip_B",
    "frame": 543
  },
  "still_10": {
    "clip": "clip_B",
    "frame": 587
  },
  "still_11": {
    "clip": "clip_C",
    "frame": 35
  },
  "still_12": {
    "clip": "clip_B",
    "frame": 464
  }
}
EOF
