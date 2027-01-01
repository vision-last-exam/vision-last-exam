#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export VLE_PYTHON="${VLE_PYTHON:-python3}"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
cp -R "$here/../environment/assets" public
cp "$here/../solution/"*.py .
# Extract measurements before bringing in the answer key or source records.
"$VLE_PYTHON" solve.py
cp "$here/stability.py" .
"$VLE_PYTHON" stability.py
cp "$here/fragments.py" .
"$VLE_PYTHON" fragments.py
cp "$here/../tests/gt.json" key.json
cp -R "$here/blind" .
cp "$here/"*.sha256 "$here/"*.py "$here/"source.json .
"$VLE_PYTHON" audit.py
"$VLE_PYTHON" verify.py blind/answer.json
for file in answer.json blind/answer.json; do
  mkdir -p scores
  "$VLE_PYTHON" "$here/../tests/evaluate.py" "$file" scores
  cat scores/report.json
  if [[ $file == answer.json ]]; then expected=1; else expected=0; fi
  test "$(cat scores/reward.txt)" = "$expected"
done
