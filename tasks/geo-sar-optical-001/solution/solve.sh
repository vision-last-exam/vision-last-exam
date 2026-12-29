#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "queries": {
    "sar_01": {
      "optical_id": "opt_10",
      "center": [
        216.0,
        201.0
      ],
      "angle_deg": 232.7,
      "scale": 1.03
    },
    "sar_02": {
      "optical_id": "opt_02",
      "center": [
        118.0,
        233.0
      ],
      "angle_deg": 74.1,
      "scale": 0.89
    },
    "sar_03": {
      "optical_id": "opt_09",
      "center": [
        162.0,
        181.0
      ],
      "angle_deg": 39.7,
      "scale": 0.87
    },
    "sar_04": {
      "optical_id": "opt_14",
      "center": [
        131.0,
        219.0
      ],
      "angle_deg": 232.4,
      "scale": 0.94
    },
    "sar_05": {
      "optical_id": "opt_08",
      "center": [
        182.0,
        134.0
      ],
      "angle_deg": 199.8,
      "scale": 0.99
    },
    "sar_06": {
      "optical_id": "opt_05",
      "center": [
        216.0,
        175.0
      ],
      "angle_deg": 276.3,
      "scale": 1.04
    },
    "sar_07": {
      "optical_id": "opt_15",
      "center": [
        162.0,
        141.0
      ],
      "angle_deg": 238.0,
      "scale": 1.08
    },
    "sar_08": {
      "optical_id": "opt_07",
      "center": [
        139.0,
        169.0
      ],
      "angle_deg": 145.0,
      "scale": 0.95
    },
    "sar_09": {
      "optical_id": "opt_06",
      "center": [
        127.0,
        189.0
      ],
      "angle_deg": 47.4,
      "scale": 0.89
    },
    "sar_10": {
      "optical_id": "opt_01",
      "center": [
        170.0,
        158.0
      ],
      "angle_deg": 0.9,
      "scale": 1.13
    },
    "sar_11": {
      "optical_id": "opt_13",
      "center": [
        180.0,
        176.0
      ],
      "angle_deg": 347.6,
      "scale": 1.04
    },
    "sar_12": {
      "optical_id": "opt_12",
      "center": [
        185.0,
        175.0
      ],
      "angle_deg": 138.9,
      "scale": 1.03
    },
    "sar_13": {
      "optical_id": "opt_16",
      "center": [
        228.0,
        198.0
      ],
      "angle_deg": 163.4,
      "scale": 1.03
    },
    "sar_14": {
      "optical_id": "opt_11",
      "center": [
        228.0,
        176.0
      ],
      "angle_deg": 42.7,
      "scale": 0.88
    },
    "sar_15": {
      "optical_id": "opt_03",
      "center": [
        157.0,
        209.0
      ],
      "angle_deg": 282.1,
      "scale": 1.13
    },
    "sar_16": {
      "optical_id": "opt_04",
      "center": [
        163.0,
        124.0
      ],
      "angle_deg": 295.9,
      "scale": 0.88
    }
  }
}
EOF
