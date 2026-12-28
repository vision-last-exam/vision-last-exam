#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"${VLE_PYTHON:-python3}" -I -B "$here/solve.py" "${VLE_WORKSPACE_DIR:-/workspace}"
