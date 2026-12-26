#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${WORKSPACE:-/workspace}"
OUTPUT="${OUTPUT:-${WORKSPACE}/answer.json}"
PY_BIN="${VLE_PYTHON:-python3}"

export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1

"${PY_BIN}" "${SCRIPT_DIR}/reference_solver.py" \
  --workspace "${WORKSPACE}" \
  --output "${OUTPUT}"
