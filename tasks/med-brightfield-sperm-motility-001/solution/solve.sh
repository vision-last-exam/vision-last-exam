#!/usr/bin/env bash
# Deterministic reference oracle for vle/med-brightfield-sperm-motility-001.
set -euo pipefail

cat <<'EOF' > /workspace/answer.json
{
  "motility_ascending_order": ["TEST_03", "TEST_05", "TEST_07", "TEST_06", "TEST_01", "TEST_04", "TEST_02"],
  "highest_immotile_clip": "TEST_05",
  "motility_pct": {
    "TEST_01": 46.58,
    "TEST_02": 84.19,
    "TEST_03": 0.0,
    "TEST_04": 79.64,
    "TEST_05": 19.05,
    "TEST_06": 34.64,
    "TEST_07": 24.87
  },
  "mean_total_sperm_count": {
    "TEST_01": 69.42,
    "TEST_02": 145.67,
    "TEST_03": 29.0,
    "TEST_04": 88.4,
    "TEST_05": 115.6,
    "TEST_06": 90.68,
    "TEST_07": 27.95
  }
}
EOF
