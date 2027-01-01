#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
exec "${VLE_PYTHON:-python3}" -B "$here/solve.py" "$workspace" "$workspace/answer.json"
