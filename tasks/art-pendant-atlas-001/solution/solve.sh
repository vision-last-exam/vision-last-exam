#!/bin/bash
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
"${VLE_PYTHON:-python3}" "$(dirname "$0")/infer.py" "${VLE_WORKSPACE_DIR:-/workspace}" --write
