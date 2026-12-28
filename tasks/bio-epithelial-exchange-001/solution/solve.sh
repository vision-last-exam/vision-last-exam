#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec "${VLE_PYTHON:-python3}" -I -B "$here/solve.py" "${VLE_WORKSPACE_DIR:-/workspace}"
