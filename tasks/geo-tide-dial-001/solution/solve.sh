#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py="${VLE_PYTHON:-python3}"
"$py" "$here/solve.py" "$workspace" "$here/prompt.md" > "$workspace/answer.json"
