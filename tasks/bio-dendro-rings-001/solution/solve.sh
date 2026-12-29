#!/bin/sh
set -eu
WS="${VLE_WORKSPACE_DIR:-/workspace}"
cat << 'EOF' > "$WS/answer.json"
{
  "D01": 16,
  "D02": 17,
  "D03": 21,
  "D04": 17,
  "D05": 23,
  "D06": 17,
  "D07": 22,
  "D08": 23,
  "D09": 15,
  "D10": 22,
  "D11": 16,
  "D12": 17
}
EOF
