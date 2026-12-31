#!/usr/bin/env bash
# PREREG §2: 5 primary draws (nq=150/sex), secondary Q200 (nq=100/sex), then 1-seed CPU timing run.
set -u
cd /home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility/code
L=../analysis/v2/logs; mkdir -p $L
python3 v2_feas.py 0 --probe --seeds 3 --tag _probe > $L/probe.log 2>&1
for s in 0 1 2 3 4; do python3 v2_feas.py $s --nq 150 --seeds 3 --device cuda:0 > $L/draw${s}_nq150.log 2>&1; done
for s in 0 1 2 3 4; do python3 v2_feas.py $s --nq 100 --seeds 3 --device cuda:0 > $L/draw${s}_nq100.log 2>&1; done
CUDA_VISIBLE_DEVICES= python3 v2_feas.py 0 --nq 150 --seeds 1 --device cpu --threads 8 --tag _cpu8 > $L/draw0_cpu8.log 2>&1
python3 v3_cohort.py > $L/v3.log 2>&1
echo ALLDONE
