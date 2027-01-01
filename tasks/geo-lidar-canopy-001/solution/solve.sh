#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'JSON' > "$workspace/answer.json"
{
  "alignments": {
    "lidar_01": {
      "optical_id": "opt_02",
      "center": [
        89.32,
        124.75
      ],
      "flip": true,
      "angle_deg": 162.81
    },
    "lidar_02": {
      "optical_id": "opt_10",
      "center": [
        152.84,
        114.24
      ],
      "flip": false,
      "angle_deg": 41.24
    },
    "lidar_03": {
      "optical_id": "opt_11",
      "center": [
        101.86,
        107.25
      ],
      "flip": false,
      "angle_deg": 80.57
    },
    "lidar_04": {
      "optical_id": "opt_05",
      "center": [
        118.57,
        93.23
      ],
      "flip": true,
      "angle_deg": 32.09
    },
    "lidar_05": {
      "optical_id": "opt_03",
      "center": [
        145.81,
        108.47
      ],
      "flip": true,
      "angle_deg": 247.2
    },
    "lidar_06": {
      "optical_id": "opt_15",
      "center": [
        140.22,
        105.79
      ],
      "flip": true,
      "angle_deg": 157.15
    },
    "lidar_07": {
      "optical_id": "opt_09",
      "center": [
        118.64,
        146.82
      ],
      "flip": false,
      "angle_deg": 339.14
    },
    "lidar_08": {
      "optical_id": "opt_12",
      "center": [
        124.98,
        140.21
      ],
      "flip": true,
      "angle_deg": 259.91
    },
    "lidar_09": {
      "optical_id": "opt_14",
      "center": [
        88.64,
        117.64
      ],
      "flip": false,
      "angle_deg": 219.34
    },
    "lidar_10": {
      "optical_id": "opt_01",
      "center": [
        153.76,
        122.56
      ],
      "flip": true,
      "angle_deg": 86.8
    },
    "lidar_11": {
      "optical_id": "opt_06",
      "center": [
        96.92,
        105.58
      ],
      "flip": false,
      "angle_deg": 179.41
    },
    "lidar_12": {
      "optical_id": "opt_07",
      "center": [
        129.99,
        136.5
      ],
      "flip": true,
      "angle_deg": 64.95
    },
    "lidar_13": {
      "optical_id": "opt_16",
      "center": [
        128.01,
        95.22
      ],
      "flip": false,
      "angle_deg": 300.5
    },
    "lidar_14": {
      "optical_id": "opt_04",
      "center": [
        104.09,
        120.1
      ],
      "flip": true,
      "angle_deg": 97.84
    },
    "lidar_15": {
      "optical_id": "opt_08",
      "center": [
        122.79,
        142.53
      ],
      "flip": false,
      "angle_deg": 97.62
    },
    "lidar_16": {
      "optical_id": "opt_13",
      "center": [
        93.49,
        107.87
      ],
      "flip": false,
      "angle_deg": 52.54
    }
  }
}
JSON
