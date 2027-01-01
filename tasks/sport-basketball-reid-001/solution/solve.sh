#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
base="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
"${VLE_PYTHON:-python3}" "$base/reconstruct.py" "$workspace/assets" "$workspace/answer.json"
