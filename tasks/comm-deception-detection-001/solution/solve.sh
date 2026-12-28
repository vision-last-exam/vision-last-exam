#!/usr/bin/env bash
set -euo pipefail

# Fixed oracle for verifier checks. Replay the recorded game results.
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "play_1": "lie",
  "play_2": "truth",
  "play_3": "truth",
  "play_4": "truth",
  "play_5": "truth",
  "play_6": "lie",
  "play_7": "lie",
  "play_8": "truth"
}
EOF
