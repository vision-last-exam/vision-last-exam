#!/usr/bin/env bash
set -euo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
"${VLE_PYTHON:-python3}" "$(dirname "$0")/read.py" "${VLE_WORKSPACE_DIR:-/workspace}"
