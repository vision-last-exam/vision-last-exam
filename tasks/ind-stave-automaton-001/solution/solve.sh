#!/bin/sh
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
exec "${VLE_PYTHON:-python3}" "$(dirname "$0")/restore.py" "${VLE_WORKSPACE_DIR:-/workspace}"
