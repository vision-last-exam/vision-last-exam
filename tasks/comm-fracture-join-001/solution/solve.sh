#!/bin/bash
set -eu
cat > "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" <<'JSON'
{"mate": "F", "turn": 270, "third": "L"}
JSON
