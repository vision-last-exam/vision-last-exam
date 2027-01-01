#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_a": {
      "S01": "E04",
      "S02": "E10",
      "S03": "E08",
      "S04": "E02",
      "S05": "E05",
      "S06": "E07",
      "S07": "E06",
      "S08": "E09",
      "S09": "E03",
      "S10": "E01"
    },
    "clip_b": {
      "S01": "E03",
      "S02": "E01",
      "S03": "E06",
      "S04": "E07",
      "S05": "E08",
      "S06": "E09",
      "S07": "E02",
      "S08": "E04",
      "S09": "E10",
      "S10": "E05"
    }
  }
}
EOF
