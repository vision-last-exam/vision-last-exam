#!/bin/bash
set -u
cd /home/antares/sexing_vle_sprint/vle_repo || exit 1
H=/home/antares/sexing_vle_sprint/harbor_venv/bin/harbor
O=/home/antares/sexing_vle_sprint/harbor_results
mkdir -p "$O"
echo "$(date) START ORACLE" > "$O/status.txt"
"$H" run -p tasks/bio-chick-embryo-sex-001 --agent oracle -o "$O/jobs_oracle" > "$O/oracle.log" 2>&1
echo "oracle_rc=$?" >> "$O/status.txt"
echo "$(date) START NOP" >> "$O/status.txt"
"$H" run -p tasks/bio-chick-embryo-sex-001 --agent nop -o "$O/jobs_nop" > "$O/nop.log" 2>&1
echo "nop_rc=$?" >> "$O/status.txt"
echo "$(date) DONE" >> "$O/status.txt"
