#!/usr/bin/env bash
# Writes the true pairing (both pictures of a pair were taken on the same date, see authoring/sources.json).
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{"matches": {"sky_01": "sat_03", "sky_02": "sat_20", "sky_03": "sat_12", "sky_04": "sat_07", "sky_05": "sat_01", "sky_06": "sat_14", "sky_07": "sat_16", "sky_08": "sat_15", "sky_09": "sat_18", "sky_10": "sat_25", "sky_11": "sat_02", "sky_12": "sat_05", "sky_13": "sat_06", "sky_14": "sat_09", "sky_15": "sat_10", "sky_16": "sat_21", "sky_17": "sat_19", "sky_18": "sat_24", "sky_19": "sat_13", "sky_20": "sat_28", "sky_21": "sat_27", "sky_22": "sat_11", "sky_23": "sat_26", "sky_24": "sat_23", "sky_25": "sat_22", "sky_26": "sat_17", "sky_27": "sat_04", "sky_28": "sat_08"}}
EOF
