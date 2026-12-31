#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'JSON' > "$workspace/answer.json"
{
  "grains": {
    "bse_01": {
      "ebsd_id": "ebsd_10",
      "grain_id": "G14"
    },
    "bse_02": {
      "ebsd_id": "ebsd_11",
      "grain_id": "G20"
    },
    "bse_03": {
      "ebsd_id": "ebsd_16",
      "grain_id": "G06"
    },
    "bse_04": {
      "ebsd_id": "ebsd_13",
      "grain_id": "G04"
    },
    "bse_05": {
      "ebsd_id": "ebsd_07",
      "grain_id": "G07"
    },
    "bse_06": {
      "ebsd_id": "ebsd_05",
      "grain_id": "G17"
    },
    "bse_07": {
      "ebsd_id": "ebsd_09",
      "grain_id": "G23"
    },
    "bse_08": {
      "ebsd_id": "ebsd_04",
      "grain_id": "G04"
    },
    "bse_09": {
      "ebsd_id": "ebsd_01",
      "grain_id": "G11"
    },
    "bse_10": {
      "ebsd_id": "ebsd_14",
      "grain_id": "G13"
    },
    "bse_11": {
      "ebsd_id": "ebsd_02",
      "grain_id": "G24"
    },
    "bse_12": {
      "ebsd_id": "ebsd_15",
      "grain_id": "G21"
    },
    "bse_13": {
      "ebsd_id": "ebsd_03",
      "grain_id": "G23"
    },
    "bse_14": {
      "ebsd_id": "ebsd_08",
      "grain_id": "G02"
    },
    "bse_15": {
      "ebsd_id": "ebsd_06",
      "grain_id": "G08"
    },
    "bse_16": {
      "ebsd_id": "ebsd_12",
      "grain_id": "G07"
    }
  }
}
JSON
