#!/bin/bash
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
exec "${VLE_PYTHON:-python3}" "$(dirname "$0")/pack.py" "${VLE_WORKSPACE_DIR:-/workspace}"
