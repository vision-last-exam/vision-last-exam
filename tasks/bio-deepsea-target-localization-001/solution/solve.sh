#!/bin/sh
set -eu
WORK=${VLE_WORKSPACE_DIR:-/workspace}
ASSETS=${VLE_ASSETS_DIR:-$WORK/assets}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 "$(dirname "$0")/reference.py" --assets "$ASSETS" --output "$WORK/answer.json"
