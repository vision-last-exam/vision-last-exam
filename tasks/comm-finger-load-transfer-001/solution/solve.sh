#!/usr/bin/env bash
set -euo pipefail
directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
"${VLE_PYTHON:-python3}" -I "$directory/recover.py" "${VLE_WORKSPACE_DIR:-/workspace}"
