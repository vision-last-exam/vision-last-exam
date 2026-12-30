#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /workspace/answer.json
{
  "alignments": {
    "wrist_01": {
      "head": "head_A",
      "wrist": "left",
      "start_frame": 121
    },
    "wrist_02": {
      "head": "head_C",
      "wrist": "right",
      "start_frame": 18
    },
    "wrist_03": {
      "head": "head_F",
      "wrist": "right",
      "start_frame": 106
    },
    "wrist_04": {
      "head": "head_B",
      "wrist": "left",
      "start_frame": 58
    },
    "wrist_05": {
      "head": "head_E",
      "wrist": "right",
      "start_frame": 24
    },
    "wrist_06": {
      "head": "head_D",
      "wrist": "right",
      "start_frame": 74
    },
    "wrist_07": {
      "head": "head_A",
      "wrist": "right",
      "start_frame": 43
    },
    "wrist_08": {
      "head": "head_C",
      "wrist": "left",
      "start_frame": 92
    },
    "wrist_09": {
      "head": "head_F",
      "wrist": "left",
      "start_frame": 31
    },
    "wrist_10": {
      "head": "head_B",
      "wrist": "right",
      "start_frame": 136
    },
    "wrist_11": {
      "head": "head_D",
      "wrist": "left",
      "start_frame": 7
    },
    "wrist_12": {
      "head": "head_E",
      "wrist": "left",
      "start_frame": 85
    }
  }
}
JSON
