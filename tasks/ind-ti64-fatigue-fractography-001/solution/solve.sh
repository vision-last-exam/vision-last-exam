#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "predictions": {
    "specimen_01": "HT14_LCF",
    "specimen_02": "HT4_LCF",
    "specimen_03": "HT10_LCF",
    "specimen_04": "HT14_LCF",
    "specimen_05": "HT14_HCF",
    "specimen_06": "HT4_HCF",
    "specimen_07": "HT4_LCF",
    "specimen_08": "HT10_LCF",
    "specimen_09": "HT4_HCF",
    "specimen_10": "HT14_HCF",
    "specimen_11": "HT10_LCF",
    "specimen_12": "HT4_LCF",
    "specimen_13": "HT14_HCF",
    "specimen_14": "HT10_HCF"
  }
}
EOF
