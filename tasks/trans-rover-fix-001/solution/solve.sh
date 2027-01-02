#!/usr/bin/env bash
# Writes the surveyed positions (NASA Mars 2020 waypoints, see authoring/sources.json).
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{"stops": {"stop_01": [494.83, 742.02], "stop_02": [478.24, 1168.82], "stop_03": [1722.55, 224.73], "stop_04": [1183.41, 1127.65], "stop_05": [1257.16, 1528.97], "stop_06": [944.76, 1085.42], "stop_07": [1323.96, 844.42], "stop_08": [1532.23, 666.76], "stop_09": [1337.99, 1268.36], "stop_10": [644.58, 1378.61], "stop_11": [1791.28, 530.7], "stop_12": [508.55, 948.33]}}
EOF
