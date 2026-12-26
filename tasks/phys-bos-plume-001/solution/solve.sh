#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "bursts": {
    "burst_01": {
      "flow_direction": "up",
      "reynolds_number": 11300,
      "plume_axis_px": 134.5
    },
    "burst_02": {
      "flow_direction": null,
      "reynolds_number": null,
      "plume_axis_px": null
    },
    "burst_03": {
      "flow_direction": "right",
      "reynolds_number": 5890,
      "plume_axis_px": 68.5
    },
    "burst_04": {
      "flow_direction": "down",
      "reynolds_number": 5890,
      "plume_axis_px": 76.5
    },
    "burst_05": {
      "flow_direction": "left",
      "reynolds_number": 11300,
      "plume_axis_px": 128.5
    },
    "burst_06": {
      "flow_direction": null,
      "reynolds_number": null,
      "plume_axis_px": null
    },
    "burst_07": {
      "flow_direction": "left",
      "reynolds_number": 5890,
      "plume_axis_px": 66.5
    },
    "burst_08": {
      "flow_direction": "right",
      "reynolds_number": 11300,
      "plume_axis_px": 90.5
    }
  }
}
EOF
