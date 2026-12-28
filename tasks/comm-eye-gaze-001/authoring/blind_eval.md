# comm-eye-gaze-001 · Fixation targets and artificial crop translations

## Historical model observations

GPT-6.3 Astra xhigh returned 36/36 on the earlier wording. The historical Opus record contains a passing answer but also an API error flag; it is kept separate pending reconciliation. Other selected trials hit wall or turn limits. No completed qualifying failure is established.

These are prior observations, not a blind run on a newly frozen bundle. A timeout, filtering, a tool or provider error and a turn-limit stop are not scored visual failures. Reference solvers and baselines are not model trials.

## Evidence and remaining checks

The [eye-tracking recording](https://doi.org/10.5281/zenodo.13852050) has known fixation targets, not independently measured true gaze angles. Twelve calibration examples are supplied. The 36 queries were selected for low reference-estimator error. The varied origins (±34 horizontal and ±20 vertical pixels) are author-applied crop translations, not measured head translations. Grid snapping can explain very low error without continuous subpixel precision. Do not claim a clinical or assistive communication result from this selection.
