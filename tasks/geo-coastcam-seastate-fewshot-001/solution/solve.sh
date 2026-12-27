#!/usr/bin/env bash
# Oracle solution for geo-coastcam-seastate-fewshot-001.
# The oracle writes the known ground-truth mapping to the declared artifact path.
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "answers": {
    "Q01": "MODERATE",
    "Q02": "SMOOTH",
    "Q03": "SMOOTH",
    "Q04": "MODERATE",
    "Q05": "SMOOTH",
    "Q06": "MODERATE",
    "Q07": "SMOOTH",
    "Q08": "MODERATE",
    "Q09": "SMOOTH",
    "Q10": "SMOOTH",
    "Q11": "MODERATE",
    "Q12": "SLIGHT",
    "Q13": "MODERATE",
    "Q14": "SLIGHT",
    "Q15": "SLIGHT",
    "Q16": "SLIGHT",
    "Q17": "MODERATE",
    "Q18": "SLIGHT",
    "Q19": "SMOOTH",
    "Q20": "MODERATE",
    "Q21": "SLIGHT",
    "Q22": "SLIGHT",
    "Q23": "SLIGHT",
    "Q24": "SMOOTH"
  }
}
EOF
