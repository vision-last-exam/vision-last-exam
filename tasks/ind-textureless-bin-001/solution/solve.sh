#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "bins": {
    "bin_01": {
      "part_01": 1,
      "part_04": 1,
      "part_05": 1,
      "part_09": 1,
      "part_10": 1,
      "part_12": 1,
      "part_20": 1,
      "part_24": 1
    },
    "bin_02": {
      "part_02": 2,
      "part_19": 1,
      "part_22": 2,
      "part_29": 1
    },
    "bin_03": {
      "part_17": 2,
      "part_19": 1,
      "part_25": 3,
      "part_29": 1
    },
    "bin_04": {
      "part_02": 3,
      "part_17": 4,
      "part_22": 2,
      "part_25": 3
    },
    "bin_05": {
      "part_03": 1,
      "part_11": 1,
      "part_13": 1,
      "part_21": 1,
      "part_26": 1,
      "part_27": 1
    },
    "bin_06": {
      "part_05": 2,
      "part_08": 1,
      "part_09": 1,
      "part_10": 1,
      "part_12": 1,
      "part_15": 1,
      "part_24": 1,
      "part_27": 1
    },
    "bin_07": {
      "part_01": 1,
      "part_04": 1,
      "part_06": 1,
      "part_15": 1,
      "part_18": 1
    },
    "bin_08": {
      "part_01": 1,
      "part_04": 2,
      "part_14": 1,
      "part_19": 1
    },
    "bin_09": {
      "part_02": 2,
      "part_17": 4,
      "part_22": 5,
      "part_25": 7
    },
    "bin_10": {
      "part_11": 1,
      "part_13": 2,
      "part_21": 1,
      "part_26": 2,
      "part_27": 1
    },
    "bin_11": {
      "part_07": 1,
      "part_08": 1,
      "part_16": 1,
      "part_23": 1,
      "part_28": 1,
      "part_30": 1
    },
    "bin_12": {
      "part_02": 1,
      "part_05": 1,
      "part_09": 1,
      "part_10": 1,
      "part_12": 1,
      "part_15": 1,
      "part_24": 1,
      "part_25": 1
    },
    "bin_13": {
      "part_07": 1,
      "part_17": 1,
      "part_20": 1,
      "part_25": 1,
      "part_29": 1
    },
    "bin_14": {
      "part_06": 1,
      "part_18": 1,
      "part_23": 1,
      "part_30": 1
    },
    "bin_15": {
      "part_03": 1,
      "part_11": 1,
      "part_13": 1,
      "part_21": 1,
      "part_26": 1,
      "part_27": 1
    },
    "bin_16": {
      "part_08": 1,
      "part_16": 1,
      "part_22": 1,
      "part_28": 1
    }
  }
}
EOF
