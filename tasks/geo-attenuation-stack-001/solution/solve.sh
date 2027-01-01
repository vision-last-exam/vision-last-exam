#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
"${VLE_PYTHON:-python3}" "$here/solve.py" "${VLE_WORKSPACE_DIR:-/workspace}"
