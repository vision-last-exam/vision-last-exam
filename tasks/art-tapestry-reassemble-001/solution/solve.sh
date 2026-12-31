#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "pieces": [
    {
      "id": 1,
      "row": 4,
      "col": 0,
      "rotation": 180
    },
    {
      "id": 2,
      "row": 0,
      "col": 2,
      "rotation": 90
    },
    {
      "id": 3,
      "row": 1,
      "col": 3,
      "rotation": 270
    },
    {
      "id": 4,
      "row": 3,
      "col": 2,
      "rotation": 90
    },
    {
      "id": 5,
      "row": 0,
      "col": 4,
      "rotation": 0
    },
    {
      "id": 6,
      "row": 0,
      "col": 0,
      "rotation": 0
    },
    {
      "id": 7,
      "row": 0,
      "col": 3,
      "rotation": 0
    },
    {
      "id": 8,
      "row": 4,
      "col": 3,
      "rotation": 90
    },
    {
      "id": 9,
      "row": 3,
      "col": 1,
      "rotation": 180
    },
    {
      "id": 10,
      "row": 2,
      "col": 1,
      "rotation": 90
    },
    {
      "id": 11,
      "row": 1,
      "col": 0,
      "rotation": 180
    },
    {
      "id": 12,
      "row": 3,
      "col": 3,
      "rotation": 270
    },
    {
      "id": 13,
      "row": 2,
      "col": 0,
      "rotation": 90
    },
    {
      "id": 14,
      "row": 1,
      "col": 4,
      "rotation": 270
    },
    {
      "id": 15,
      "row": 2,
      "col": 2,
      "rotation": 270
    },
    {
      "id": 16,
      "row": 4,
      "col": 1,
      "rotation": 270
    },
    {
      "id": 17,
      "row": 1,
      "col": 2,
      "rotation": 0
    },
    {
      "id": 18,
      "row": 4,
      "col": 4,
      "rotation": 0
    },
    {
      "id": 19,
      "row": 0,
      "col": 1,
      "rotation": 270
    },
    {
      "id": 20,
      "row": 2,
      "col": 4,
      "rotation": 180
    },
    {
      "id": 21,
      "row": 4,
      "col": 2,
      "rotation": 180
    },
    {
      "id": 22,
      "row": 3,
      "col": 0,
      "rotation": 90
    },
    {
      "id": 23,
      "row": 1,
      "col": 1,
      "rotation": 90
    },
    {
      "id": 24,
      "row": 3,
      "col": 4,
      "rotation": 0
    },
    {
      "id": 25,
      "row": 2,
      "col": 3,
      "rotation": 0
    }
  ]
}
EOF
