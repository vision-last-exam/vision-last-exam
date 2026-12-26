#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "diagnoses": {
    "mri_01": "meningioma_tumor",
    "mri_02": "no_tumor",
    "mri_03": "pituitary_tumor",
    "mri_04": "glioma_tumor",
    "mri_05": "glioma_tumor",
    "mri_06": "meningioma_tumor",
    "mri_07": "pituitary_tumor",
    "mri_08": "no_tumor",
    "mri_09": "no_tumor",
    "mri_10": "meningioma_tumor",
    "mri_11": "glioma_tumor",
    "mri_12": "pituitary_tumor"
  }
}
EOF
