#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WORKSPACE_DIR"

cat <<'JSON_EOF' > "$WORKSPACE_DIR/answer.json"
{
  "slides": {
    "slide_01": {
      "zernike_rad": [
        2.16,
        -0.945,
        0.108,
        0.743,
        0.23,
        -0.122
      ],
      "theta_deg": 5.29
    },
    "slide_02": {
      "zernike_rad": [
        1.801,
        0.877,
        0.939,
        -0.661,
        0.815,
        -0.727
      ],
      "theta_deg": -10.27
    },
    "slide_03": {
      "zernike_rad": [
        -1.794,
        1.292,
        -0.92,
        0.991,
        -1.088,
        -0.753
      ],
      "theta_deg": 12.31
    },
    "slide_04": {
      "zernike_rad": [
        1.852,
        1.285,
        -0.772,
        0.807,
        -0.903,
        0.653
      ],
      "theta_deg": -6.44
    },
    "slide_05": {
      "zernike_rad": [
        1.855,
        -1.214,
        0.701,
        0.749,
        0.961,
        -0.64
      ],
      "theta_deg": 8.26
    },
    "slide_06": {
      "zernike_rad": [
        1.99,
        -1.115,
        -0.684,
        -0.825,
        0.608,
        0.556
      ],
      "theta_deg": -12.87
    }
  }
}
JSON_EOF
