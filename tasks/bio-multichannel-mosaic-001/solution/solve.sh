#!/usr/bin/env bash
# Harbor reference oracle delivery script (excluded from agent container image).
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "predictions": {
    "T01": {
      "board_id": "B2",
      "row": 1,
      "col": 2,
      "mirrored": true,
      "rot_cw_deg": 180
    },
    "T02": {
      "board_id": "B1",
      "row": 1,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 270
    },
    "T03": {
      "board_id": "B3",
      "row": 2,
      "col": 0,
      "mirrored": true,
      "rot_cw_deg": 180
    },
    "T04": {
      "board_id": "B1",
      "row": 3,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 270
    },
    "T05": {
      "board_id": "B3",
      "row": 1,
      "col": 2,
      "mirrored": false,
      "rot_cw_deg": 0
    },
    "T06": {
      "board_id": "B3",
      "row": 3,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 0
    },
    "T07": {
      "board_id": "B3",
      "row": 0,
      "col": 2,
      "mirrored": true,
      "rot_cw_deg": 0
    },
    "T08": {
      "board_id": "B1",
      "row": 2,
      "col": 0,
      "mirrored": true,
      "rot_cw_deg": 270
    },
    "T09": {
      "board_id": "B3",
      "row": 3,
      "col": 2,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T10": {
      "board_id": "B2",
      "row": 0,
      "col": 1,
      "mirrored": true,
      "rot_cw_deg": 270
    },
    "T11": {
      "board_id": "B1",
      "row": 0,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 180
    },
    "T12": {
      "board_id": "B3",
      "row": 0,
      "col": 3,
      "mirrored": false,
      "rot_cw_deg": 180
    },
    "T13": {
      "board_id": "B3",
      "row": 3,
      "col": 0,
      "mirrored": true,
      "rot_cw_deg": 270
    },
    "T14": {
      "board_id": "B1",
      "row": 2,
      "col": 2,
      "mirrored": false,
      "rot_cw_deg": 270
    },
    "T15": {
      "board_id": "B3",
      "row": 2,
      "col": 3,
      "mirrored": false,
      "rot_cw_deg": 180
    },
    "T16": {
      "board_id": "B1",
      "row": 1,
      "col": 1,
      "mirrored": false,
      "rot_cw_deg": 90
    },
    "T17": {
      "board_id": "B3",
      "row": 1,
      "col": 1,
      "mirrored": false,
      "rot_cw_deg": 90
    },
    "T18": {
      "board_id": "B2",
      "row": 3,
      "col": 0,
      "mirrored": false,
      "rot_cw_deg": 270
    },
    "T19": {
      "board_id": "B2",
      "row": 3,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T20": {
      "board_id": "B2",
      "row": 0,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T21": {
      "board_id": "B2",
      "row": 3,
      "col": 1,
      "mirrored": false,
      "rot_cw_deg": 0
    },
    "T22": {
      "board_id": "B2",
      "row": 3,
      "col": 2,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T23": {
      "board_id": "B1",
      "row": 2,
      "col": 1,
      "mirrored": false,
      "rot_cw_deg": 0
    },
    "T24": {
      "board_id": "B1",
      "row": 0,
      "col": 1,
      "mirrored": true,
      "rot_cw_deg": 0
    },
    "T25": {
      "board_id": "B2",
      "row": 1,
      "col": 1,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T26": {
      "board_id": "B2",
      "row": 2,
      "col": 0,
      "mirrored": false,
      "rot_cw_deg": 270
    },
    "T27": {
      "board_id": "B2",
      "row": 1,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T28": {
      "board_id": "B1",
      "row": 2,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 270
    },
    "T29": {
      "board_id": "B2",
      "row": 2,
      "col": 1,
      "mirrored": true,
      "rot_cw_deg": 270
    },
    "T30": {
      "board_id": "B1",
      "row": 1,
      "col": 0,
      "mirrored": false,
      "rot_cw_deg": 270
    },
    "T31": {
      "board_id": "B3",
      "row": 1,
      "col": 3,
      "mirrored": false,
      "rot_cw_deg": 180
    },
    "T32": {
      "board_id": "B3",
      "row": 0,
      "col": 1,
      "mirrored": true,
      "rot_cw_deg": 180
    },
    "T33": {
      "board_id": "B2",
      "row": 2,
      "col": 2,
      "mirrored": true,
      "rot_cw_deg": 180
    },
    "T34": {
      "board_id": "B3",
      "row": 3,
      "col": 1,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T35": {
      "board_id": "B3",
      "row": 2,
      "col": 2,
      "mirrored": false,
      "rot_cw_deg": 180
    },
    "T36": {
      "board_id": "B1",
      "row": 3,
      "col": 1,
      "mirrored": false,
      "rot_cw_deg": 90
    },
    "T37": {
      "board_id": "B2",
      "row": 1,
      "col": 0,
      "mirrored": false,
      "rot_cw_deg": 0
    },
    "T38": {
      "board_id": "B3",
      "row": 2,
      "col": 1,
      "mirrored": false,
      "rot_cw_deg": 0
    },
    "T39": {
      "board_id": "B1",
      "row": 0,
      "col": 2,
      "mirrored": true,
      "rot_cw_deg": 0
    },
    "T40": {
      "board_id": "B2",
      "row": 2,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T41": {
      "board_id": "B3",
      "row": 1,
      "col": 0,
      "mirrored": false,
      "rot_cw_deg": 90
    },
    "T42": {
      "board_id": "B2",
      "row": 0,
      "col": 2,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T43": {
      "board_id": "B1",
      "row": 3,
      "col": 2,
      "mirrored": true,
      "rot_cw_deg": 90
    },
    "T44": {
      "board_id": "B1",
      "row": 1,
      "col": 2,
      "mirrored": false,
      "rot_cw_deg": 90
    },
    "T45": {
      "board_id": "B1",
      "row": 3,
      "col": 0,
      "mirrored": false,
      "rot_cw_deg": 0
    }
  }
}
EOF
