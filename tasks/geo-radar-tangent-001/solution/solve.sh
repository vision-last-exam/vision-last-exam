#!/usr/bin/env bash
set -euo pipefail
dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
"${VLE_PYTHON:-python3}" -I -B "$dir/solve.py" "${VLE_WORKSPACE_DIR:-/workspace}"
