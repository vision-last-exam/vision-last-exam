#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"${VLE_PYTHON:-python3}" -I -B "$here/solve.py" --workspace "$workspace" --output "$workspace/answer.json"
