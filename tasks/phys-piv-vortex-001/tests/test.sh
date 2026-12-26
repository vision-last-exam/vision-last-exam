#!/usr/bin/env bash
set -euo pipefail

mkdir -p /logs/verifier

python3 /tests/evaluate.py \
  --pred /workspace/answer.json \
  --gt /tests/gt.json \
  --reward /logs/verifier/reward.txt \
  --report /logs/verifier/report.json
