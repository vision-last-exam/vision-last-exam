#!/usr/bin/env bash
set -euo pipefail
WS="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS"
cat > "$WS/answer.json" <<'JSON'
{
  "scans": {
    "scan_01": {
      "patient_id": "patient_04",
      "anterior_angle_deg": 336.3,
      "superior_quadrant": "top_right"
    },
    "scan_02": {
      "patient_id": "patient_13",
      "anterior_angle_deg": 109.9,
      "superior_quadrant": "top_right"
    },
    "scan_03": {
      "patient_id": "patient_16",
      "anterior_angle_deg": 126.0,
      "superior_quadrant": "top_left"
    },
    "scan_04": {
      "patient_id": "patient_02",
      "anterior_angle_deg": 314.2,
      "superior_quadrant": "bottom_right"
    },
    "scan_05": {
      "patient_id": "patient_10",
      "anterior_angle_deg": 313.4,
      "superior_quadrant": "bottom_left"
    },
    "scan_06": {
      "patient_id": "patient_11",
      "anterior_angle_deg": 29.5,
      "superior_quadrant": "top_right"
    },
    "scan_07": {
      "patient_id": "patient_03",
      "anterior_angle_deg": 211.6,
      "superior_quadrant": "top_left"
    },
    "scan_08": {
      "patient_id": "patient_09",
      "anterior_angle_deg": 212.1,
      "superior_quadrant": "top_left"
    },
    "scan_09": {
      "patient_id": "patient_14",
      "anterior_angle_deg": 150.5,
      "superior_quadrant": "bottom_right"
    },
    "scan_10": {
      "patient_id": "patient_08",
      "anterior_angle_deg": 18.7,
      "superior_quadrant": "top_right"
    },
    "scan_11": {
      "patient_id": "patient_12",
      "anterior_angle_deg": 343.7,
      "superior_quadrant": "bottom_left"
    },
    "scan_12": {
      "patient_id": "patient_05",
      "anterior_angle_deg": 217.9,
      "superior_quadrant": "top_left"
    },
    "scan_13": {
      "patient_id": "patient_06",
      "anterior_angle_deg": 243.9,
      "superior_quadrant": "bottom_right"
    },
    "scan_14": {
      "patient_id": "patient_01",
      "anterior_angle_deg": 70.4,
      "superior_quadrant": "bottom_left"
    },
    "scan_15": {
      "patient_id": "patient_07",
      "anterior_angle_deg": 330.3,
      "superior_quadrant": "bottom_left"
    },
    "scan_16": {
      "patient_id": "patient_15",
      "anterior_angle_deg": 84.2,
      "superior_quadrant": "bottom_right"
    }
  }
}
JSON
