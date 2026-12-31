#!/usr/bin/env bash
set -euo pipefail
solver="$(cd "$(dirname "$0")" && pwd)"
cd "${VLE_WORKSPACE_DIR:-/workspace}"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"${VLE_PYTHON:-python3}" "$solver/reconstruct.py"
