#!/usr/bin/env bash
set -euo pipefail
base="$(cd "$(dirname "$0")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
python3 -I "$base/solve.py" "$workspace" > "$workspace/answer.json"
