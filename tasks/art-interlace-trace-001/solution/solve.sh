#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
python3 -I "$here/solve.py" "${VLE_WORKSPACE_DIR:-/workspace}"
