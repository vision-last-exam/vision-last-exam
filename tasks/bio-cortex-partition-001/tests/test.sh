#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
base="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# Writes /logs/verifier/reward.txt and /logs/verifier/report.json.
exec "${VLE_PYTHON:-python3}" "$base/evaluate.py"
