#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"

export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1

"$py_bin" "$script_dir/reference_solver.py" \
  --workspace "$workspace" \
  --output "$workspace/answer.json"
