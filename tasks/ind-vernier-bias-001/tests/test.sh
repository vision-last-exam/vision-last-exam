#!/bin/bash
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
echo '{}' > /logs/verifier/report.json
python3 -I /tests/evaluate.py
