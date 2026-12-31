#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
exec "${VLE_PYTHON:-python3}" -I -B "$(dirname "$0")/recover.py" "${VLE_WORKSPACE_DIR:-/workspace}"
