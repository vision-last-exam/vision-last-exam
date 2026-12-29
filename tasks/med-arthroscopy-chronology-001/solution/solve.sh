#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat > "$workspace/answer.json" <<'EOF'
{
  "cases": {
    "case_01": [
      "clip_d",
      "clip_e",
      "clip_a",
      "clip_c",
      "clip_b",
      "clip_g",
      "clip_f"
    ],
    "case_02": [
      "clip_g",
      "clip_f",
      "clip_c",
      "clip_a",
      "clip_b",
      "clip_d",
      "clip_e"
    ],
    "case_03": [
      "clip_a",
      "clip_g",
      "clip_f",
      "clip_b",
      "clip_d",
      "clip_c",
      "clip_e"
    ],
    "case_04": [
      "clip_b",
      "clip_f",
      "clip_e",
      "clip_a",
      "clip_c",
      "clip_d",
      "clip_g"
    ]
  }
}
EOF
