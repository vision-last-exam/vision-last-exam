#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$workspace"
"${VLE_PYTHON:-python3}" "$here/reference.py" "$workspace/answer.json"
