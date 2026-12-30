#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'JSON' > "$workspace/answer.json"
{
  "alignments": {
    "aia_01": {
      "hmi_id": "hmi_09",
      "center": [
        121.43,
        97.31
      ],
      "flip": true,
      "angle_deg": 228.56
    },
    "aia_02": {
      "hmi_id": "hmi_06",
      "center": [
        115.24,
        140.55
      ],
      "flip": true,
      "angle_deg": 49.95
    },
    "aia_03": {
      "hmi_id": "hmi_01",
      "center": [
        89.15,
        74.97
      ],
      "flip": false,
      "angle_deg": 281.05
    },
    "aia_04": {
      "hmi_id": "hmi_05",
      "center": [
        146.27,
        98.23
      ],
      "flip": false,
      "angle_deg": 196.17
    },
    "aia_05": {
      "hmi_id": "hmi_13",
      "center": [
        81.14,
        87.11
      ],
      "flip": false,
      "angle_deg": 328.9
    },
    "aia_06": {
      "hmi_id": "hmi_15",
      "center": [
        116.08,
        125.57
      ],
      "flip": false,
      "angle_deg": 49.4
    },
    "aia_07": {
      "hmi_id": "hmi_02",
      "center": [
        74.89,
        102.14
      ],
      "flip": false,
      "angle_deg": 247.51
    },
    "aia_08": {
      "hmi_id": "hmi_08",
      "center": [
        122.4,
        76.7
      ],
      "flip": false,
      "angle_deg": 0.69
    },
    "aia_09": {
      "hmi_id": "hmi_03",
      "center": [
        149.65,
        116.46
      ],
      "flip": true,
      "angle_deg": 322.17
    },
    "aia_10": {
      "hmi_id": "hmi_07",
      "center": [
        144.9,
        118.39
      ],
      "flip": false,
      "angle_deg": 198.21
    },
    "aia_11": {
      "hmi_id": "hmi_10",
      "center": [
        106.75,
        145.02
      ],
      "flip": false,
      "angle_deg": 40.56
    },
    "aia_12": {
      "hmi_id": "hmi_14",
      "center": [
        85.08,
        144.63
      ],
      "flip": true,
      "angle_deg": 13.98
    },
    "aia_13": {
      "hmi_id": "hmi_16",
      "center": [
        111.74,
        145.15
      ],
      "flip": true,
      "angle_deg": 290.74
    },
    "aia_14": {
      "hmi_id": "hmi_04",
      "center": [
        92.89,
        125.12
      ],
      "flip": true,
      "angle_deg": 59.99
    },
    "aia_15": {
      "hmi_id": "hmi_12",
      "center": [
        89.04,
        82.13
      ],
      "flip": true,
      "angle_deg": 33.8
    },
    "aia_16": {
      "hmi_id": "hmi_11",
      "center": [
        112.44,
        77.22
      ],
      "flip": true,
      "angle_deg": 316.61
    }
  }
}
JSON
