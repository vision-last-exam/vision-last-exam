#!/usr/bin/env bash
# Deterministic reference oracle for vle/phys-pool-boiling-power-001.
set -euo pipefail

cat <<'EOF' > /workspace/answer.json
{
  "rig_a_ascending_order": ["A_TEST_02", "A_TEST_04", "A_TEST_01", "A_TEST_03"],
  "rig_b_ascending_order": ["B_TEST_03", "B_TEST_04", "B_TEST_01", "B_TEST_02"],
  "film_boiling_clip": "B_TEST_02",
  "heater_power_w": {
    "A_TEST_01": 30.0,
    "A_TEST_02": 12.0,
    "A_TEST_03": 36.0,
    "A_TEST_04": 24.0,
    "B_TEST_01": 150.0,
    "B_TEST_03": 30.0,
    "B_TEST_04": 60.0
  }
}
EOF
