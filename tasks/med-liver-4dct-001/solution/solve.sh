#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WORKSPACE_DIR"
cat <<'EOF' > "$WORKSPACE_DIR/answer.json"
{
  "cases": {
    "case_01": {
      "phase_order": {
        "non_contrast": "C",
        "arterial": "A",
        "portal_venous": "D",
        "delayed": "B"
      },
      "lesion_lobe": "right"
    },
    "case_02": {
      "phase_order": {
        "non_contrast": "A",
        "arterial": "C",
        "portal_venous": "B",
        "delayed": "D"
      },
      "lesion_lobe": "left"
    },
    "case_03": {
      "phase_order": {
        "non_contrast": "D",
        "arterial": "B",
        "portal_venous": "C",
        "delayed": "A"
      },
      "lesion_lobe": "left"
    },
    "case_04": {
      "phase_order": {
        "non_contrast": "B",
        "arterial": "D",
        "portal_venous": "A",
        "delayed": "C"
      },
      "lesion_lobe": "right"
    }
  }
}
EOF
