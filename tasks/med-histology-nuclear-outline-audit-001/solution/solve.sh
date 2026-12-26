#!/usr/bin/env bash
set -euo pipefail
w="${VLE_WORKSPACE_DIR:-/workspace}"
python "$(dirname "$0")/reference.py" "$w/assets" "$w/answer.json"
