#!/bin/bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
exec "${VLE_PYTHON:-python3}" "$(dirname "$0")/recover.py" "${VLE_WORKSPACE_DIR:-/workspace}"
