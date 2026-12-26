#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py="${VLE_PYTHON:-python3}"
"$py" "$here/reference.py" --workspace "$workspace" --output "$workspace/answer.json"
