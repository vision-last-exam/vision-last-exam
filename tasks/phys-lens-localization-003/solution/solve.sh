#!/usr/bin/env bash
set -euo pipefail
base="$(dirname -- "$0")"
work="${VLE_WORKSPACE_DIR:-/workspace}"
"${VLE_PYTHON:-python3}" -B "$base/solve.py" "$work/assets" "$work/answer.json"
