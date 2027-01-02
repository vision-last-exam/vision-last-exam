#!/usr/bin/env bash
# Writes the true pairs (camera films of the same NHTSA test, see authoring/sources.json).
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{"matches": {"under_01": "car_09", "under_02": "car_13", "under_03": "car_15", "under_04": "car_05", "under_05": "car_02", "under_06": "car_08", "under_07": "car_25", "under_08": "car_06", "under_09": "car_21", "under_10": "car_27", "under_11": "car_03", "under_12": "car_26", "under_13": "car_04", "under_14": "car_22", "under_15": "car_01", "under_16": "car_17", "under_17": "car_18", "under_18": "car_20", "under_19": "car_19", "under_20": "car_14", "under_21": "car_10", "under_22": "car_23", "under_23": "car_24", "under_24": "car_11", "under_25": "car_12", "under_26": "car_07", "under_27": "car_16"}}
EOF
