#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${WORKSPACE:-/workspace}"
OUTPUT="${OUTPUT:-${WORKSPACE}/answer.json}"

python3 "${SCRIPT_DIR}/reference_solver.py" \
  --workspace "${WORKSPACE}" \
  --output "${OUTPUT}"
