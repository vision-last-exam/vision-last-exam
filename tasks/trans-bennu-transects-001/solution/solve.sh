#!/bin/bash
set -eu
w=${VLE_WORKSPACE_DIR:-/workspace}
export OPENBLAS_NUM_THREADS=1
python3 "$(dirname "$0")/blind.py" "$w/assets" "$w/answer.json"
