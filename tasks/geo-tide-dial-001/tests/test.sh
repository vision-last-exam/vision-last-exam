#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
out="${VLE_LOG_DIR:-/logs/verifier}"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py="${VLE_PYTHON:-python3}"
mkdir -p "$out"
rm -f "$out/reward.txt" "$out/report.json"
"$py" "$here/evaluate.py" "$workspace/answer.json" "$out/report.json" "$out/reward.txt"
