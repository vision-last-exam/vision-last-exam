#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "routes": {
    "I-L": {
      "connected": true,
      "vias": [
        [
          3292,
          3241
        ],
        [
          4126,
          2826
        ]
      ]
    },
    "A-H": {
      "connected": false,
      "vias": []
    },
    "N-F": {
      "connected": true,
      "vias": [
        [
          1988,
          3243
        ],
        [
          4067,
          2624
        ]
      ]
    },
    "G-C": {
      "connected": true,
      "vias": [
        [
          5752,
          1944
        ]
      ]
    },
    "A-K": {
      "connected": true,
      "vias": [
        [
          4766,
          517
        ]
      ]
    },
    "M-D": {
      "connected": false,
      "vias": []
    },
    "H-B": {
      "connected": true,
      "vias": [
        [
          5750,
          2016
        ],
        [
          1674,
          1337
        ]
      ]
    },
    "J-G": {
      "connected": false,
      "vias": []
    },
    "N-M": {
      "connected": true,
      "vias": [
        [
          1988,
          3243
        ],
        [
          3338,
          2514
        ]
      ]
    },
    "P-F": {
      "connected": false,
      "vias": []
    },
    "O-I": {
      "connected": false,
      "vias": []
    },
    "J-E": {
      "connected": false,
      "vias": []
    }
  }
}
EOF
