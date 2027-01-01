#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WORKSPACE_DIR"
cat <<'EOF' > "$WORKSPACE_DIR/answer.json"
{
  "predictions": {
    "clip_01": { "cushions": ["B", "R", "T"], "c3_pos": 0.7470 },
    "clip_02": { "cushions": ["B", "R", "T"], "c3_pos": 0.9103 },
    "clip_03": { "cushions": ["T", "L", "B"], "c3_pos": 0.0947 },
    "clip_04": { "cushions": ["B", "T", "R"], "c3_pos": 0.2791 },
    "clip_05": { "cushions": ["L", "T", "R"], "c3_pos": 0.7310 },
    "clip_06": { "cushions": ["L", "T", "B"], "c3_pos": 0.8197 },
    "clip_07": { "cushions": ["B", "R", "T"], "c3_pos": 0.9481 },
    "clip_08": { "cushions": ["B", "L", "T"], "c3_pos": 0.5824 },
    "clip_09": { "cushions": ["R", "T", "L"], "c3_pos": 0.7155 },
    "clip_10": { "cushions": ["T", "B", "L"], "c3_pos": 0.6451 }
  }
}
EOF
