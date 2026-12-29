#!/usr/bin/env bash
# Reference oracle solution for med-mitosis-subphase-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat > "$workspace/answer.json" <<'EOF'
{
  "cell_01": "anaphase_telophase",
  "cell_02": "metaphase",
  "cell_03": "metaphase",
  "cell_04": "non_mitotic",
  "cell_05": "non_mitotic",
  "cell_06": "metaphase",
  "cell_07": "non_mitotic",
  "cell_08": "atypical",
  "cell_09": "atypical",
  "cell_10": "anaphase_telophase",
  "cell_11": "metaphase",
  "cell_12": "anaphase_telophase",
  "cell_13": "anaphase_telophase",
  "cell_14": "atypical",
  "cell_15": "atypical",
  "cell_16": "non_mitotic"
}
EOF
