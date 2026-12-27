#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "clips": {
    "clip_01": {
      "P01": "PLB",
      "P02": "RCA_main",
      "P03": "RCA_main",
      "P04": "RCA_main",
      "P05": "PDA"
    },
    "clip_02": {
      "P01": "LCX",
      "P02": "LAD",
      "P03": "DIAG",
      "P04": "LAD",
      "P05": "OM"
    },
    "clip_03": {
      "P01": "PDA",
      "P02": "RCA_main",
      "P03": "PLB",
      "P04": "RCA_main",
      "P05": "RCA_main"
    },
    "clip_04": {
      "P01": "LCX",
      "P02": "LAD",
      "P03": "LAD",
      "P04": "LAD",
      "P05": "OM"
    },
    "clip_05": {
      "P01": "PLB",
      "P02": "PLB",
      "P03": "RCA_main",
      "P04": "PDA",
      "P05": "RCA_main"
    },
    "clip_06": {
      "P01": "LAD",
      "P02": "DIAG",
      "P03": "LAD",
      "P04": "LAD",
      "P05": "OM"
    },
    "clip_07": {
      "P01": "LAD",
      "P02": "DIAG",
      "P03": "OM",
      "P04": "LCX",
      "P05": "LCX"
    },
    "clip_08": {
      "P01": "LCX",
      "P02": "OM",
      "P03": "LAD",
      "P04": "OM",
      "P05": "DIAG"
    },
    "clip_09": {
      "P01": "PLB",
      "P02": "RCA_main",
      "P03": "PDA",
      "P04": "PLB",
      "P05": "PLB"
    },
    "clip_10": {
      "P01": "LAD",
      "P02": "LAD",
      "P03": "DIAG",
      "P04": "OM",
      "P05": "LCX"
    }
  }
}
EOF
