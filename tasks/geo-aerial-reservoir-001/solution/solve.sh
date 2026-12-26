#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"city":"中山市","reservoir":"长江水库"}' > "$workspace/answer.json"
