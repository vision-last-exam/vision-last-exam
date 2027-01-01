#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
ws="${VLE_WORKSPACE_DIR:-/workspace}"
"${VLE_PYTHON:-python3}" -B "$here/recover.py" "$ws" "$ws/answer.json"
