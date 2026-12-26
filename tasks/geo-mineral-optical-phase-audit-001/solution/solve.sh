#!/usr/bin/env bash
set -euo pipefail
w="${VLE_WORKSPACE_DIR:-/workspace}"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python "$(dirname "$0")/reference.py" "$w/assets" "$w/answer.json"
