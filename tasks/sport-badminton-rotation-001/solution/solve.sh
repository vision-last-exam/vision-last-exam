#!/usr/bin/env bash
set -euo pipefail
python3 "$(dirname "$0")/solve.py" "${VLE_WORKSPACE_DIR:-/workspace}"
