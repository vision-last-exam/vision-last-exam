#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
ws="${VLE_WORKSPACE_DIR:-/workspace}"
ws=$(cd "$ws" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "$tmp"
ln -s "$ws" public
cp "$here"/*.py .
"${VLE_PYTHON:-python3}" solve.py
cp answer.json "$ws/answer.json"
