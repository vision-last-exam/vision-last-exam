#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > "${VLE_WORKSPACE_DIR:-/workspace}/answer.json"
{
  "scan_a": [
    {
      "slice": 51.85,
      "x": 188.43,
      "y": 338.25
    },
    {
      "slice": 57.68,
      "x": 120.0,
      "y": 322.87
    },
    {
      "slice": 63.94,
      "x": 92.67,
      "y": 271.38
    }
  ],
  "scan_b": [
    {
      "slice": 91.54,
      "x": 145.19,
      "y": 187.82
    },
    {
      "slice": 87.01,
      "x": 349.92,
      "y": 151.38
    }
  ],
  "scan_c": [],
  "scan_d": [
    {
      "slice": 32.45,
      "x": 156.84,
      "y": 182.45
    },
    {
      "slice": 88.21,
      "x": 190.87,
      "y": 191.76
    }
  ]
}
JSON
