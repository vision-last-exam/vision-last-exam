#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "ct_01.png": {
      "mri": "mri_13.png",
      "ct_coronal_y": 96.76,
      "mri_axial_z": 159.69
    },
    "ct_02.png": {
      "mri": "mri_04.png",
      "ct_coronal_y": 156.07,
      "mri_axial_z": 144.34
    },
    "ct_03.png": {
      "mri": "mri_11.png",
      "ct_coronal_y": 105.03,
      "mri_axial_z": 122.57
    },
    "ct_04.png": {
      "mri": "mri_06.png",
      "ct_coronal_y": 131.13,
      "mri_axial_z": 110.12
    },
    "ct_05.png": {
      "mri": "mri_01.png",
      "ct_coronal_y": 93.56,
      "mri_axial_z": 157.26
    },
    "ct_06.png": {
      "mri": "mri_03.png",
      "ct_coronal_y": 155.01,
      "mri_axial_z": 134.32
    },
    "ct_07.png": {
      "mri": "mri_10.png",
      "ct_coronal_y": 150.78,
      "mri_axial_z": 111.04
    },
    "ct_08.png": {
      "mri": "mri_09.png",
      "ct_coronal_y": 136.37,
      "mri_axial_z": 95.89
    },
    "ct_09.png": {
      "mri": "mri_05.png",
      "ct_coronal_y": 147.57,
      "mri_axial_z": 100.45
    },
    "ct_10.png": {
      "mri": "mri_07.png",
      "ct_coronal_y": 120.9,
      "mri_axial_z": 118.55
    },
    "ct_11.png": {
      "mri": "mri_02.png",
      "ct_coronal_y": 103.71,
      "mri_axial_z": 135.25
    },
    "ct_12.png": {
      "mri": "mri_08.png",
      "ct_coronal_y": 150.62,
      "mri_axial_z": 138.28
    },
    "ct_13.png": {
      "mri": "mri_12.png",
      "ct_coronal_y": 154.42,
      "mri_axial_z": 108.42
    }
  }
}
EOF
