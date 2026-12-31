#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"${VLE_PYTHON:-python3}" -I -B "$here/decode.py" "${VLE_WORKSPACE_DIR:-/workspace}"
