#!/usr/bin/env bash
# Harbor reference oracle delivery script (excluded from agent container image).
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "predictions": {
    "C01": {
      "fate": "apoptosis",
      "death_frame": 104
    },
    "C02": {
      "fate": "survival",
      "death_frame": null
    },
    "C03": {
      "fate": "survival",
      "death_frame": null
    },
    "C04": {
      "fate": "survival",
      "death_frame": null
    },
    "C05": {
      "fate": "apoptosis",
      "death_frame": 128
    },
    "C06": {
      "fate": "apoptosis",
      "death_frame": 135
    },
    "C07": {
      "fate": "survival",
      "death_frame": null
    },
    "C08": {
      "fate": "apoptosis",
      "death_frame": 104
    },
    "C09": {
      "fate": "necrosis",
      "death_frame": 136
    },
    "C10": {
      "fate": "necrosis",
      "death_frame": 79
    },
    "C11": {
      "fate": "necrosis",
      "death_frame": 81
    },
    "C12": {
      "fate": "necrosis",
      "death_frame": 155
    },
    "C13": {
      "fate": "apoptosis",
      "death_frame": 152
    },
    "C14": {
      "fate": "necrosis",
      "death_frame": 78
    },
    "C15": {
      "fate": "apoptosis",
      "death_frame": 145
    },
    "C16": {
      "fate": "necrosis",
      "death_frame": 40
    },
    "C17": {
      "fate": "necrosis",
      "death_frame": 130
    },
    "C18": {
      "fate": "survival",
      "death_frame": null
    },
    "C19": {
      "fate": "survival",
      "death_frame": null
    },
    "C20": {
      "fate": "necrosis",
      "death_frame": 81
    },
    "C21": {
      "fate": "necrosis",
      "death_frame": 103
    },
    "C22": {
      "fate": "apoptosis",
      "death_frame": 114
    },
    "C23": {
      "fate": "apoptosis",
      "death_frame": 148
    },
    "C24": {
      "fate": "apoptosis",
      "death_frame": 96
    }
  }
}
EOF
