#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'JSON' > "$workspace/answer.json"
{
  "alignments": {
    "nir_01": {
      "ctx_id": "ctx_10",
      "center": [
        126.03,
        79.04
      ],
      "flip": false,
      "angle_deg": 243.94
    },
    "nir_02": {
      "ctx_id": "ctx_08",
      "center": [
        94.44,
        120.78
      ],
      "flip": true,
      "angle_deg": 351.57
    },
    "nir_03": {
      "ctx_id": "ctx_15",
      "center": [
        115.52,
        139.86
      ],
      "flip": true,
      "angle_deg": 224.23
    },
    "nir_04": {
      "ctx_id": "ctx_07",
      "center": [
        81.57,
        95.38
      ],
      "flip": false,
      "angle_deg": 318.49
    },
    "nir_05": {
      "ctx_id": "ctx_01",
      "center": [
        103.67,
        154.57
      ],
      "flip": true,
      "angle_deg": 150.3
    },
    "nir_06": {
      "ctx_id": "ctx_14",
      "center": [
        91.2,
        118.75
      ],
      "flip": false,
      "angle_deg": 140.34
    },
    "nir_07": {
      "ctx_id": "ctx_04",
      "center": [
        159.34,
        139.35
      ],
      "flip": true,
      "angle_deg": 150.17
    },
    "nir_08": {
      "ctx_id": "ctx_02",
      "center": [
        143.57,
        90.4
      ],
      "flip": true,
      "angle_deg": 143.72
    },
    "nir_09": {
      "ctx_id": "ctx_05",
      "center": [
        154.37,
        110.72
      ],
      "flip": true,
      "angle_deg": 116.65
    },
    "nir_10": {
      "ctx_id": "ctx_13",
      "center": [
        147.71,
        83.53
      ],
      "flip": false,
      "angle_deg": 220.01
    },
    "nir_11": {
      "ctx_id": "ctx_12",
      "center": [
        154.19,
        91.83
      ],
      "flip": false,
      "angle_deg": 170.74
    },
    "nir_12": {
      "ctx_id": "ctx_09",
      "center": [
        109.73,
        100.09
      ],
      "flip": true,
      "angle_deg": 50.56
    },
    "nir_13": {
      "ctx_id": "ctx_11",
      "center": [
        87.76,
        142.93
      ],
      "flip": false,
      "angle_deg": 26.54
    },
    "nir_14": {
      "ctx_id": "ctx_16",
      "center": [
        94.38,
        118.26
      ],
      "flip": true,
      "angle_deg": 252.71
    },
    "nir_15": {
      "ctx_id": "ctx_06",
      "center": [
        150.06,
        116.5
      ],
      "flip": false,
      "angle_deg": 73.18
    },
    "nir_16": {
      "ctx_id": "ctx_03",
      "center": [
        110.28,
        98.98
      ],
      "flip": false,
      "angle_deg": 4.46
    }
  }
}
JSON
