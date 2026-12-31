#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "clip_a": {
    "S01": "E12",
    "S02": "E11",
    "S03": "E02",
    "S04": "E07",
    "S05": "E13",
    "S06": "E04",
    "S07": "E15",
    "S08": "E03",
    "S09": "E06",
    "S10": "E09",
    "S11": "E05",
    "S12": "E16",
    "S13": "E08",
    "S14": "E17",
    "S15": "E10",
    "S16": "E01",
    "S17": "E14"
  },
  "clip_b": {
    "S01": "E13",
    "S02": "E09",
    "S03": "E06",
    "S04": "E01",
    "S05": "E12",
    "S06": "E11",
    "S07": "E05",
    "S08": "E10",
    "S09": "E03",
    "S10": "E02",
    "S11": "E08",
    "S12": "E04",
    "S13": "E07"
  }
}
EOF
