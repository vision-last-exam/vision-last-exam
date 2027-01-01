#!/usr/bin/env bash
set -euo pipefail
solution_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
"${VLE_PYTHON:-python3}" "$solution_dir/recover.py" "${VLE_WORKSPACE_DIR:-/workspace}"
