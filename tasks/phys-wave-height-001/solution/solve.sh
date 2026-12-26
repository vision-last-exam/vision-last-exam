#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
"${VLE_PYTHON:-python3}" -B "$here/solve.py" "${VLE_WORKSPACE_DIR:-/workspace}"
