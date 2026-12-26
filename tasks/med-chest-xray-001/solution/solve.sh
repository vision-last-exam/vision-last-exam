#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "diagnoses": {
    "cxr_01": "viral_pneumonia",
    "cxr_02": "viral_pneumonia",
    "cxr_03": "bacterial_pneumonia",
    "cxr_04": "normal",
    "cxr_05": "bacterial_pneumonia",
    "cxr_06": "viral_pneumonia",
    "cxr_07": "normal",
    "cxr_08": "viral_pneumonia",
    "cxr_09": "normal",
    "cxr_10": "normal",
    "cxr_11": "bacterial_pneumonia",
    "cxr_12": "bacterial_pneumonia"
  }
}
EOF
