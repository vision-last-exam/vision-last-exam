#!/bin/bash
set -eu
ws="${VLE_WORKSPACE_DIR:-/workspace}"
cat << 'JSON' > "$ws/answer.json"
{
  "title": "起风了"
}
JSON
