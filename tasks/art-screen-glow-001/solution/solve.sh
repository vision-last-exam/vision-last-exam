#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{
  "q1": {"title": "A Chinese Odyssey Part One: Pandora's Box", "start_s": 4652.58},
  "q2": {"title": "Avengers: Doomsday", "start_s": 1.25}
}
JSON
