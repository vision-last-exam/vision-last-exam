#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat > "$workspace/answer.json" <<'JSON'
{
  "shots": [23, 36, 44],
  "pairs": [
    {"white": "W05", "blue": "B10", "gaps": [104, -199], "end": ["W18", "B19"], "crossings": [[732, 3325], [1008, 3601]]},
    {"white": "W06", "blue": "B06", "gaps": [91, -68], "end": ["W17", "B17"], "crossings": [[646, 3394], [958, 3565]]},
    {"white": "W07", "blue": "B04", "gaps": [-82, 109], "end": ["W11", "B12"], "crossings": [[858, 3630], [986, 3759]]},
    {"white": "W09", "blue": "B07", "gaps": [-83, 71], "end": ["W15", "B15"], "crossings": [[792, 3254], [1041, 3133]]}
  ]
}
JSON
