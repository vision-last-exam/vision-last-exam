#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "modal_frequencies_hz": {
    "clip_01": 4.0771,
    "clip_02": 2.9541,
    "clip_03": 4.1504,
    "clip_04": 3.8086,
    "clip_05": 2.9785
  },
  "frequency_tiers": {
    "tier_1_lowest": [
      "clip_02",
      "clip_05"
    ],
    "tier_2_middle": [
      "clip_04"
    ],
    "tier_3_highest": [
      "clip_01",
      "clip_03"
    ]
  }
}
EOF
