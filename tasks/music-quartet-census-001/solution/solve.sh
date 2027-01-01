#!/usr/bin/env bash
set -euo pipefail
folder="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
"${VLE_PYTHON:-python3}" "$folder/recover.py" "${VLE_WORKSPACE_DIR:-/workspace}"
