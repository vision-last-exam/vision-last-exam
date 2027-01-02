#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'JSON' > "$workspace/answer.json"
{
  "matches": {
    "pano_01": {
      "sat_id": "sat_10",
      "center_azimuth_deg": 71.2
    },
    "pano_02": {
      "sat_id": "sat_12",
      "center_azimuth_deg": 294.0
    },
    "pano_03": {
      "sat_id": "sat_03",
      "center_azimuth_deg": 237.2
    },
    "pano_04": {
      "sat_id": "sat_11",
      "center_azimuth_deg": 15.6
    },
    "pano_05": {
      "sat_id": "sat_01",
      "center_azimuth_deg": 284.0
    },
    "pano_06": {
      "sat_id": "sat_07",
      "center_azimuth_deg": 5.4
    },
    "pano_07": {
      "sat_id": "sat_09",
      "center_azimuth_deg": 91.8
    },
    "pano_08": {
      "sat_id": "sat_06",
      "center_azimuth_deg": 232.2
    },
    "pano_09": {
      "sat_id": "sat_08",
      "center_azimuth_deg": 76.8
    },
    "pano_10": {
      "sat_id": "sat_04",
      "center_azimuth_deg": 269.4
    },
    "pano_11": {
      "sat_id": "sat_02",
      "center_azimuth_deg": 324.0
    },
    "pano_12": {
      "sat_id": "sat_05",
      "center_azimuth_deg": 86.0
    }
  }
}
JSON
