#!/usr/bin/env bash
# Reference answer. authoring/solve_from_images.py derives it from the images.
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "codes": {
    "label_01": "4902030132293",
    "label_02": "3228881002631",
    "label_03": "5030930017491",
    "label_04": "8005200010325",
    "label_05": "5012254112595",
    "label_06": "8001410088710",
    "label_07": "8002330002534",
    "label_08": "8011642115962",
    "label_09": "3600540477323",
    "label_10": "8004150100070",
    "label_11": "5050083170188",
    "label_12": "8000990120193"
  }
}
EOF
