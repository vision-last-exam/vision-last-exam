#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'JSON' > "$workspace/answer.json"
{
  "alignments": {
    "mif_01": {
      "he_id": "he_15",
      "center": [
        161.1,
        135.58
      ],
      "flip": true,
      "angle_deg": 322.33
    },
    "mif_02": {
      "he_id": "he_09",
      "center": [
        138.75,
        93.63
      ],
      "flip": false,
      "angle_deg": 259.21
    },
    "mif_03": {
      "he_id": "he_13",
      "center": [
        136.13,
        77.11
      ],
      "flip": true,
      "angle_deg": 3.09
    },
    "mif_04": {
      "he_id": "he_07",
      "center": [
        144.84,
        119.47
      ],
      "flip": false,
      "angle_deg": 161.53
    },
    "mif_05": {
      "he_id": "he_05",
      "center": [
        84.62,
        91.86
      ],
      "flip": true,
      "angle_deg": 139.61
    },
    "mif_06": {
      "he_id": "he_14",
      "center": [
        149.4,
        87.73
      ],
      "flip": true,
      "angle_deg": 345.35
    },
    "mif_07": {
      "he_id": "he_04",
      "center": [
        147.95,
        87.51
      ],
      "flip": false,
      "angle_deg": 311.3
    },
    "mif_08": {
      "he_id": "he_01",
      "center": [
        145.86,
        102.9
      ],
      "flip": false,
      "angle_deg": 84.15
    },
    "mif_09": {
      "he_id": "he_03",
      "center": [
        147.39,
        92.51
      ],
      "flip": true,
      "angle_deg": 6.02
    },
    "mif_10": {
      "he_id": "he_11",
      "center": [
        162.6,
        135.66
      ],
      "flip": true,
      "angle_deg": 281.77
    },
    "mif_11": {
      "he_id": "he_02",
      "center": [
        83.48,
        140.33
      ],
      "flip": false,
      "angle_deg": 79.26
    },
    "mif_12": {
      "he_id": "he_10",
      "center": [
        135.51,
        102.73
      ],
      "flip": false,
      "angle_deg": 184.85
    },
    "mif_13": {
      "he_id": "he_12",
      "center": [
        157.6,
        104.5
      ],
      "flip": true,
      "angle_deg": 106.68
    },
    "mif_14": {
      "he_id": "he_08",
      "center": [
        141.06,
        152.1
      ],
      "flip": false,
      "angle_deg": 133.14
    },
    "mif_15": {
      "he_id": "he_06",
      "center": [
        143.9,
        115.33
      ],
      "flip": false,
      "angle_deg": 135.34
    },
    "mif_16": {
      "he_id": "he_16",
      "center": [
        117.8,
        83.14
      ],
      "flip": true,
      "angle_deg": 287.64
    }
  }
}
JSON
