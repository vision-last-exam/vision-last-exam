#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "tiles": {
    "tile_01": {
      "exposure_angles_deg": {
        "exp_1": 7.79,
        "exp_2": 51.99,
        "exp_3": 139.23,
        "exp_4": 94.94
      },
      "mean_dolp": 0.50239,
      "swir_patch": "swir_06",
      "swir_rotation_ccw_deg": 90,
      "swir_to_diffuse_vnir_ratio": 17.63515
    },
    "tile_02": {
      "exposure_angles_deg": {
        "exp_1": 94.94,
        "exp_2": 139.23,
        "exp_3": 51.99,
        "exp_4": 7.79
      },
      "mean_dolp": 0.56334,
      "swir_patch": "swir_03",
      "swir_rotation_ccw_deg": 270,
      "swir_to_diffuse_vnir_ratio": 16.09861
    },
    "tile_03": {
      "exposure_angles_deg": {
        "exp_1": 51.99,
        "exp_2": 94.94,
        "exp_3": 139.23,
        "exp_4": 7.79
      },
      "mean_dolp": 0.65881,
      "swir_patch": "swir_08",
      "swir_rotation_ccw_deg": 180,
      "swir_to_diffuse_vnir_ratio": 46.79602
    },
    "tile_04": {
      "exposure_angles_deg": {
        "exp_1": 139.23,
        "exp_2": 51.99,
        "exp_3": 7.79,
        "exp_4": 94.94
      },
      "mean_dolp": 0.24631,
      "swir_patch": "swir_01",
      "swir_rotation_ccw_deg": 90,
      "swir_to_diffuse_vnir_ratio": 3.09272
    },
    "tile_05": {
      "exposure_angles_deg": {
        "exp_1": 7.79,
        "exp_2": 94.94,
        "exp_3": 51.99,
        "exp_4": 139.23
      },
      "mean_dolp": 0.23927,
      "swir_patch": "swir_07",
      "swir_rotation_ccw_deg": 270,
      "swir_to_diffuse_vnir_ratio": 3.80308
    },
    "tile_06": {
      "exposure_angles_deg": {
        "exp_1": 51.99,
        "exp_2": 7.79,
        "exp_3": 94.94,
        "exp_4": 139.23
      },
      "mean_dolp": 0.30567,
      "swir_patch": "swir_02",
      "swir_rotation_ccw_deg": 180,
      "swir_to_diffuse_vnir_ratio": 5.42372
    },
    "tile_07": {
      "exposure_angles_deg": {
        "exp_1": 94.94,
        "exp_2": 7.79,
        "exp_3": 139.23,
        "exp_4": 51.99
      },
      "mean_dolp": 0.42216,
      "swir_patch": "swir_05",
      "swir_rotation_ccw_deg": 0,
      "swir_to_diffuse_vnir_ratio": 5.81485
    },
    "tile_08": {
      "exposure_angles_deg": {
        "exp_1": 139.23,
        "exp_2": 94.94,
        "exp_3": 7.79,
        "exp_4": 51.99
      },
      "mean_dolp": 0.45684,
      "swir_patch": "swir_04",
      "swir_rotation_ccw_deg": 90,
      "swir_to_diffuse_vnir_ratio": 7.62294
    }
  }
}
EOF
