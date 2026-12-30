#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'JSON' > "$workspace/answer.json"
{
  "alignments": {
    "palm_01": {
      "em_id": "em_15",
      "center": [
        153.1,
        114.99
      ],
      "flip": true,
      "angle_deg": 293.45
    },
    "palm_02": {
      "em_id": "em_04",
      "center": [
        123.54,
        145.39
      ],
      "flip": false,
      "angle_deg": 226.89
    },
    "palm_03": {
      "em_id": "em_13",
      "center": [
        149.79,
        119.07
      ],
      "flip": false,
      "angle_deg": 341.83
    },
    "palm_04": {
      "em_id": "em_02",
      "center": [
        69.71,
        106.81
      ],
      "flip": false,
      "angle_deg": 343.82
    },
    "palm_05": {
      "em_id": "em_07",
      "center": [
        126.38,
        84.45
      ],
      "flip": false,
      "angle_deg": 98.98
    },
    "palm_06": {
      "em_id": "em_16",
      "center": [
        86.63,
        99.06
      ],
      "flip": true,
      "angle_deg": 294.29
    },
    "palm_07": {
      "em_id": "em_05",
      "center": [
        78.52,
        91.8
      ],
      "flip": false,
      "angle_deg": 126.96
    },
    "palm_08": {
      "em_id": "em_01",
      "center": [
        110.96,
        85.1
      ],
      "flip": true,
      "angle_deg": 252.97
    },
    "palm_09": {
      "em_id": "em_14",
      "center": [
        134.81,
        79.33
      ],
      "flip": false,
      "angle_deg": 105.5
    },
    "palm_10": {
      "em_id": "em_03",
      "center": [
        93.75,
        84.79
      ],
      "flip": false,
      "angle_deg": 296.11
    },
    "palm_11": {
      "em_id": "em_10",
      "center": [
        74.28,
        105.16
      ],
      "flip": false,
      "angle_deg": 276.89
    },
    "palm_12": {
      "em_id": "em_06",
      "center": [
        139.55,
        129.55
      ],
      "flip": true,
      "angle_deg": 12.34
    },
    "palm_13": {
      "em_id": "em_09",
      "center": [
        95.0,
        96.54
      ],
      "flip": true,
      "angle_deg": 140.8
    },
    "palm_14": {
      "em_id": "em_11",
      "center": [
        76.81,
        108.71
      ],
      "flip": true,
      "angle_deg": 73.33
    },
    "palm_15": {
      "em_id": "em_08",
      "center": [
        142.99,
        115.06
      ],
      "flip": true,
      "angle_deg": 312.64
    },
    "palm_16": {
      "em_id": "em_12",
      "center": [
        75.07,
        102.85
      ],
      "flip": true,
      "angle_deg": 197.29
    }
  }
}
JSON
