#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "assignments": {
    "doc_01": "scribe_10",
    "doc_02": "scribe_04",
    "doc_03": "scribe_02",
    "doc_04": "scribe_14",
    "doc_05": "scribe_25",
    "doc_06": "scribe_22",
    "doc_07": "scribe_01",
    "doc_08": "scribe_36",
    "doc_09": "scribe_19",
    "doc_10": "scribe_12",
    "doc_11": "scribe_15",
    "doc_12": "scribe_20",
    "doc_13": "scribe_06",
    "doc_14": "scribe_35",
    "doc_15": "scribe_33",
    "doc_16": "scribe_24",
    "doc_17": "scribe_05",
    "doc_18": "scribe_18",
    "doc_19": "scribe_08",
    "doc_20": "scribe_09",
    "doc_21": "scribe_21",
    "doc_22": "scribe_26",
    "doc_23": "scribe_07",
    "doc_24": "scribe_23",
    "doc_25": "scribe_28",
    "doc_26": "scribe_34",
    "doc_27": "scribe_16",
    "doc_28": "scribe_29",
    "doc_29": "scribe_13",
    "doc_30": "scribe_31",
    "doc_31": "scribe_27",
    "doc_32": "scribe_03",
    "doc_33": "scribe_32",
    "doc_34": "scribe_17",
    "doc_35": "scribe_30",
    "doc_36": "scribe_11"
  }
}
EOF
