#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'JSON' > "$workspace/answer.json"
{
  "matches": {
    "vessel_01": {
      "rollout_id": "rollout_09",
      "azimuth_deg": 120.69
    },
    "vessel_02": {
      "rollout_id": "rollout_06",
      "azimuth_deg": 13.29
    },
    "vessel_03": {
      "rollout_id": "rollout_03",
      "azimuth_deg": 287.68
    },
    "vessel_04": {
      "rollout_id": "rollout_02",
      "azimuth_deg": 82.78
    },
    "vessel_05": {
      "rollout_id": "rollout_08",
      "azimuth_deg": 149.77
    },
    "vessel_06": {
      "rollout_id": "rollout_11",
      "azimuth_deg": 279.71
    },
    "vessel_07": {
      "rollout_id": "rollout_04",
      "azimuth_deg": 6.98
    },
    "vessel_08": {
      "rollout_id": "rollout_01",
      "azimuth_deg": 350.73
    },
    "vessel_09": {
      "rollout_id": "rollout_05",
      "azimuth_deg": 47.98
    },
    "vessel_10": {
      "rollout_id": "rollout_12",
      "azimuth_deg": 180.82
    },
    "vessel_11": {
      "rollout_id": "rollout_10",
      "azimuth_deg": 229.51
    },
    "vessel_12": {
      "rollout_id": "rollout_07",
      "azimuth_deg": 320.59
    }
  }
}
JSON
