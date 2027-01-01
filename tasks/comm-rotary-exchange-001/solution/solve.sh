#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
"${VLE_PYTHON:-python3}" "$here/recover.py" "${VLE_WORKSPACE_DIR:-/workspace}"
