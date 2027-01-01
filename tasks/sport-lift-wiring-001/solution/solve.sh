#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
"${VLE_PYTHON:-python3}" -I -B "$here/restore.py" "${VLE_WORKSPACE_DIR:-/workspace}"
