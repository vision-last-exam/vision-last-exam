#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > "${VLE_WORKSPACE_DIR:-/workspace}/answer.json"
{
  "landmarks": {
    "scene_01": {
      "P1": [675.74, 957.62],
      "P2": [939.48, 337.4],
      "P3": [835.22, 769.96]
    },
    "scene_02": {
      "P1": [750.77, 1038.25],
      "P2": [360.08, 640.07],
      "P3": [802.12, 605.11]
    },
    "scene_03": {
      "P1": [639.59, 721.16],
      "P2": [781.61, 807.19],
      "P3": [609.98, 511.55]
    }
  }
}
JSON
