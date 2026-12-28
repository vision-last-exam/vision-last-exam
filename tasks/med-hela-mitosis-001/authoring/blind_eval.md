# med-hela-mitosis-001 · Find every completed HeLa division in two DIC time-lapses

## Historical model observations

GPT-6.3 Astra xhigh, `web_search=0`, normal stop, valid answer: reward 0, 15 TP, 1 FP, 0 FN in 25 turns. Inspect the extra detection in sequence 02 near frame 70: the question is whether two daughters actually appear, not whether a cell rounds up. The original phrase “strictly inside” has been corrected to the inclusive bounds used by the grader.

These are prior observations, not a blind run on a newly frozen bundle. A timeout, filtering, a tool or provider error and a turn-limit stop are not scored visual failures. Reference solvers and baselines are not model trials.

## Evidence and remaining checks

The construction used CTC DIC-C2DH-HeLa **silver instance masks** from `mralbu/cell-tracking-challenge-2d`, sequences 02 then 01. Link a terminating mother to two newly appearing masks with more than 80 pixels each in the previous mask dilated by a 21×21 square. Check the inclusive interior ROI in the shipped key. An independent pass over [CTC TRA markers](https://doi.org/10.5281/zenodo.15608194) confirms 13 explicit parent→two-child events; two further same-frame one-to-two marker transitions in source 02 (frames 60, 69) have missing parent links, not certified gold links. The 15 marker-derived position estimates differ by at most 17.71 px. Review those two transitions against the DIC footage before representing them as verified lineages.
