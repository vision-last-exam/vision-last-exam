#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
base="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "${VLE_WORKSPACE_DIR:-/workspace}"
exec "${VLE_PYTHON:-python3}" "$base/pair.py"
