# Reproduction

In /workspace run `OPENBLAS_NUM_THREADS=1 python solve.py` to recompute from PNGs and compare against answer.json. In a fresh copy without answer.json, `OPENBLAS_NUM_THREADS=1 python solve.py --submit` creates it exclusively. Run `OPENBLAS_NUM_THREADS=1 python audit.py` to perform the independent clockwise replay and write ledger.tsv, whose Source column gives packet stem followed by tile index. Run `python auditimages.py` to recreate the two visual reference sheets.

# Inputs and checks

The 52 Table 1 opener identities and 35 header suits and dealers are hand-transcribed in solve.py and checked visually using templates.png and headers_audit.png. Turned ranks and arrows are unused. Each card crop comes from a paired-border search around the compass seat. Mean-centered correlations at three blur levels with two template updates agreed on all 3744 card images before editorial corrections. The prescribed three changes are applied only after checking the printed values.

Each table had exactly 35 combinations of four packets forming complete decks, using every packet exactly once. Each set of four seat holdings matched uniquely at the other table. Follow-suit checks passed on the opener and on both plays of every board. The opener yielded 7 and 6 North-South wins. audit.py uses the same image reads and a separate sequential winner calculation to verify every link, capture and running total.
