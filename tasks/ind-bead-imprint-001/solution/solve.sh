#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
"${VLE_PYTHON:-python3}" "$here/compute.py"
test -s "${VLE_WORKSPACE_DIR:-/workspace}/answer.json"
