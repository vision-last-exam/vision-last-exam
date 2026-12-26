#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "cases": {
    "case_01": {
      "is_duplicated": true,
      "transform_A_to_B": "rot90_ccw",
      "point_A": [
        50.0,
        460.0
      ],
      "point_B": [
        50.0,
        52.0
      ]
    },
    "case_02": {
      "is_duplicated": false,
      "transform_A_to_B": null,
      "point_A": null,
      "point_B": null
    },
    "case_03": {
      "is_duplicated": true,
      "transform_A_to_B": "rot90_cw",
      "point_A": [
        459.0,
        50.0
      ],
      "point_B": [
        51.0,
        50.0
      ]
    },
    "case_04": {
      "is_duplicated": true,
      "transform_A_to_B": "hflip",
      "point_A": [
        383.0,
        127.0
      ],
      "point_B": [
        384.0,
        331.0
      ]
    },
    "case_05": {
      "is_duplicated": false,
      "transform_A_to_B": null,
      "point_A": null,
      "point_B": null
    },
    "case_06": {
      "is_duplicated": true,
      "transform_A_to_B": "rot180",
      "point_A": [
        409.0,
        101.0
      ],
      "point_B": [
        410.0,
        102.0
      ]
    },
    "case_07": {
      "is_duplicated": true,
      "transform_A_to_B": "rot90_ccw",
      "point_A": [
        13.0,
        13.0
      ],
      "point_B": [
        287.0,
        13.0
      ]
    },
    "case_08": {
      "is_duplicated": false,
      "transform_A_to_B": null,
      "point_A": null,
      "point_B": null
    },
    "case_09": {
      "is_duplicated": true,
      "transform_A_to_B": "rot90_cw",
      "point_A": [
        50.0,
        460.0
      ],
      "point_B": [
        461.0,
        459.0
      ]
    },
    "case_10": {
      "is_duplicated": true,
      "transform_A_to_B": "hflip",
      "point_A": [
        373.0,
        340.0
      ],
      "point_B": [
        374.0,
        137.0
      ]
    },
    "case_11": {
      "is_duplicated": false,
      "transform_A_to_B": null,
      "point_A": null,
      "point_B": null
    },
    "case_12": {
      "is_duplicated": true,
      "transform_A_to_B": "rot180",
      "point_A": [
        101.0,
        409.0
      ],
      "point_B": [
        102.0,
        410.0
      ]
    }
  }
}
EOF
