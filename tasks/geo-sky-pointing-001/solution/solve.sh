#!/usr/bin/env bash
# Reference answer. authoring/solve_from_images.py derives it from the images.
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "photos": {
    "sky_1": {
      "elevation_deg": 60,
      "azimuth_deg": 135
    },
    "sky_2": {
      "elevation_deg": 40,
      "azimuth_deg": 45
    },
    "sky_3": {
      "elevation_deg": 40,
      "azimuth_deg": 225
    },
    "sky_4": {
      "elevation_deg": 60,
      "azimuth_deg": 45
    },
    "sky_5": {
      "elevation_deg": 60,
      "azimuth_deg": 315
    },
    "sky_6": {
      "elevation_deg": 40,
      "azimuth_deg": 315
    },
    "sky_7": {
      "elevation_deg": 40,
      "azimuth_deg": 135
    },
    "sky_8": {
      "elevation_deg": 60,
      "azimuth_deg": 225
    }
  }
}
EOF
