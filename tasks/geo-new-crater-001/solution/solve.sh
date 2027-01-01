#!/usr/bin/env bash
# Oracle: writes the reference centres of the ten new craters.
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{"pair_01": [1111.3, 901.7], "pair_02": [898.8, 1017.6], "pair_03": [659.5, 277.4], "pair_04": [1104.0, 565.8], "pair_05": [1227.7, 898.4], "pair_06": [834.5, 725.8], "pair_07": [269.6, 156.6], "pair_08": [1065.9, 594.2], "pair_09": [860.3, 884.7], "pair_10": [1100.7, 944.9]}
EOF
