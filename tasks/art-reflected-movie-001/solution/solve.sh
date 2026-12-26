#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"title":"流浪地球2"}' > "$workspace/answer.json"
