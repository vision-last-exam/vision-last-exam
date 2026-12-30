#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
exec "${VLE_PYTHON:-python3}" "$(dirname "$0")/rebuild.py" "${VLE_WORKSPACE_DIR:-/workspace}"
