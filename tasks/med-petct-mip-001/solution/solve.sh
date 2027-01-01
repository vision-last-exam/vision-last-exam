#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'JSON' > "$workspace/answer.json"
{
  "predictions": {
    "pet_01": {
      "ct_id": "ct_09",
      "azimuth_deg": 12.61
    },
    "pet_02": {
      "ct_id": "ct_10",
      "azimuth_deg": 249.93
    },
    "pet_03": {
      "ct_id": "ct_04",
      "azimuth_deg": 349.02
    },
    "pet_04": {
      "ct_id": "ct_02",
      "azimuth_deg": 121.27
    },
    "pet_05": {
      "ct_id": "ct_12",
      "azimuth_deg": 217.62
    },
    "pet_06": {
      "ct_id": "ct_15",
      "azimuth_deg": 282.01
    },
    "pet_07": {
      "ct_id": "ct_14",
      "azimuth_deg": 184.34
    },
    "pet_08": {
      "ct_id": "ct_11",
      "azimuth_deg": 141.84
    },
    "pet_09": {
      "ct_id": "ct_03",
      "azimuth_deg": 324.33
    },
    "pet_10": {
      "ct_id": "ct_08",
      "azimuth_deg": 161.29
    },
    "pet_11": {
      "ct_id": "ct_07",
      "azimuth_deg": 56.74
    },
    "pet_12": {
      "ct_id": "ct_16",
      "azimuth_deg": 231.89
    },
    "pet_13": {
      "ct_id": "ct_13",
      "azimuth_deg": 98.91
    },
    "pet_14": {
      "ct_id": "ct_05",
      "azimuth_deg": 298.66
    },
    "pet_15": {
      "ct_id": "ct_01",
      "azimuth_deg": 32.4
    },
    "pet_16": {
      "ct_id": "ct_06",
      "azimuth_deg": 72.62
    }
  }
}
JSON
