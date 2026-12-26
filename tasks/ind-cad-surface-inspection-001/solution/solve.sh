#!/bin/sh
set -eu
WORK=${VLE_WORKSPACE_DIR:-/workspace}
ASSETS=${VLE_ASSETS_DIR:-$WORK/assets}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 "$(dirname "$0")/joint_fit.py" "$ASSETS" "$WORK/poses.json"
python3 "$(dirname "$0")/ray_answer.py" "$ASSETS" "$WORK/poses.json" "$WORK/answer.json"
