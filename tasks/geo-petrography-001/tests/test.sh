#!/bin/bash
set -eu
log=/logs/verifier
mkdir -p "$log"
python3 "$(dirname "$0")/evaluate.py" /workspace/answer.json "$log"
test -s "$log/reward.txt"
test -s "$log/report.json"
