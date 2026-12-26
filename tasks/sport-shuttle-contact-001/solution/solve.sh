#!/usr/bin/env bash
set -euo pipefail
"${VLE_PYTHON:-python3}" "$(dirname "$0")/solve.py" "${VLE_WORKSPACE_DIR:-/workspace}"
