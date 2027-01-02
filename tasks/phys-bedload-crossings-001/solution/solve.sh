#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
"${VLE_PYTHON:-python3}" -I -B "$here/solve.py" "$workspace"
