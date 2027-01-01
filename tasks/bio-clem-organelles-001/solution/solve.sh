#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'JSON' > "$workspace/answer.json"
{
  "alignments": {
    "palm_01": {
      "em_id": "em_04",
      "center": [
        74.57,
        96.15
      ],
      "flip": false,
      "angle_deg": 258.81
    },
    "palm_02": {
      "em_id": "em_12",
      "center": [
        85.57,
        138.93
      ],
      "flip": false,
      "angle_deg": 300.91
    },
    "palm_03": {
      "em_id": "em_08",
      "center": [
        87.1,
        88.84
      ],
      "flip": false,
      "angle_deg": 336.18
    },
    "palm_04": {
      "em_id": "em_09",
      "center": [
        125.86,
        127.05
      ],
      "flip": false,
      "angle_deg": 174.7
    },
    "palm_05": {
      "em_id": "em_02",
      "center": [
        102.66,
        76.28
      ],
      "flip": false,
      "angle_deg": 103.5
    },
    "palm_06": {
      "em_id": "em_16",
      "center": [
        125.74,
        121.67
      ],
      "flip": false,
      "angle_deg": 15.88
    },
    "palm_07": {
      "em_id": "em_03",
      "center": [
        70.35,
        108.59
      ],
      "flip": true,
      "angle_deg": 184.94
    },
    "palm_08": {
      "em_id": "em_13",
      "center": [
        130.69,
        84.13
      ],
      "flip": true,
      "angle_deg": 147.75
    },
    "palm_09": {
      "em_id": "em_14",
      "center": [
        96.73,
        145.16
      ],
      "flip": true,
      "angle_deg": 161.27
    },
    "palm_10": {
      "em_id": "em_05",
      "center": [
        76.75,
        91.1
      ],
      "flip": true,
      "angle_deg": 354.99
    },
    "palm_11": {
      "em_id": "em_11",
      "center": [
        133.18,
        100.67
      ],
      "flip": false,
      "angle_deg": 324.57
    },
    "palm_12": {
      "em_id": "em_15",
      "center": [
        113.92,
        145.23
      ],
      "flip": true,
      "angle_deg": 329.02
    },
    "palm_13": {
      "em_id": "em_07",
      "center": [
        95.88,
        84.57
      ],
      "flip": true,
      "angle_deg": 137.19
    },
    "palm_14": {
      "em_id": "em_10",
      "center": [
        112.62,
        77.89
      ],
      "flip": true,
      "angle_deg": 227.19
    },
    "palm_15": {
      "em_id": "em_01",
      "center": [
        110.41,
        77.41
      ],
      "flip": false,
      "angle_deg": 52.68
    },
    "palm_16": {
      "em_id": "em_06",
      "center": [
        131.37,
        150.43
      ],
      "flip": true,
      "angle_deg": 196.67
    }
  }
}
JSON
