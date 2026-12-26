#!/usr/bin/env bash
set -euo pipefail
dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$dir/field_index.py" "${VLE_WORKSPACE_DIR:-/workspace}"
