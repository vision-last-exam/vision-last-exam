#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'EOF' > "$workspace/answer.json"
{
  "ascending_normal_force_order": [
    "CLIP_05",
    "CLIP_04",
    "CLIP_02",
    "CLIP_03",
    "CLIP_01"
  ],
  "peak_normal_forces_n": {
    "CLIP_01": 24.543,
    "CLIP_02": 20.225,
    "CLIP_03": 21.373,
    "CLIP_04": 16.524,
    "CLIP_05": 8.434
  }
}
EOF
