#!/usr/bin/env bash
set -euo pipefail

# Reference transcription checked against the final canvas of each original clip.
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{
  "round1": "vision last exam",
  "round2": "benchmark",
  "round3": "chatgpt claude"
}
JSON
