#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "clips": {
    "clip_01": {
      "splice_frame": 134,
      "alias_freq_hz": 10.0288
    },
    "clip_02": {
      "splice_frame": null,
      "alias_freq_hz": 10.0289
    },
    "clip_03": {
      "splice_frame": 156,
      "alias_freq_hz": 9.9873
    },
    "clip_04": {
      "splice_frame": null,
      "alias_freq_hz": 10.0427
    },
    "clip_05": {
      "splice_frame": 98,
      "alias_freq_hz": 9.985
    },
    "clip_06": {
      "splice_frame": null,
      "alias_freq_hz": 9.9955
    },
    "clip_07": {
      "splice_frame": 171,
      "alias_freq_hz": 10.0444
    },
    "clip_08": {
      "splice_frame": null,
      "alias_freq_hz": 10.0763
    }
  }
}
EOF
