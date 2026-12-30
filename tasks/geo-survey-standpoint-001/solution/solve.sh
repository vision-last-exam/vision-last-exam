#!/usr/bin/env bash
# Answer read from the images, as derived by authoring/reference_solver.py.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{
  "P01": {"aerial": "A14", "x": 598, "y": 972, "heading": 284.4},
  "P02": {"aerial": "A03", "x": 1481, "y": 1198, "heading": 30.4},
  "P03": {"aerial": "A04", "x": 1435, "y": 1070, "heading": 104.4},
  "P04": {"aerial": "A17", "x": 1401, "y": 1014, "heading": 147.9},
  "P05": {"aerial": "A07", "x": 1401, "y": 572, "heading": 193.3},
  "P06": {"aerial": "A20", "x": 752, "y": 1579, "heading": 305.7},
  "P07": {"aerial": "A16", "x": 851, "y": 1329, "heading": 135.4},
  "P08": {"aerial": "A10", "x": 648, "y": 782, "heading": 178.2}
}
JSON
