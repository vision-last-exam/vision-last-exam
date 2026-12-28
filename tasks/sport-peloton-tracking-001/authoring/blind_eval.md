# sport-peloton-tracking-001 · Two checkpoints, not proof of a continuously preserved identity

## Historical model observations

Both GPT-6.3 Astra xhigh and Claude Opus 5.6 xhigh completed 28/28 on the 25 px version. The other recorded trials ended at the time or turn limit. No completed qualifying failure, and no new model evidence on the proposed revision.

These are prior observations, not a blind run on a newly frozen bundle. A timeout, filtering, a tool or provider error and a turn-limit stop are not scored visual failures. Reference solvers and baselines are not model trials.

## Evidence and remaining checks

The [BikeZ-ETH](https://doi.org/10.5281/zenodo.18098714) sequence contains 17 cyclists; 14 were selected for tracking (`path_px` = 955.9–1,536.4 px, `0.64–1.15` laps). Only frames 250 and 500 are graded. In response to human review `[Needs Fix]` (#307), the local verifier tightens the radius from 25.0 to 22.0 px, enforces strict Voronoi ownership (`own_sq < nearest_other_sq`) in exact `Decimal` arithmetic so all 14 acceptance regions are pairwise disjoint at both checkpoints (rejecting `rider_04`/`05` and `rider_07`/`12` final swaps, `rider_08`/`12` mid swap, and midpoint collapses), guards against `10^350` integer `OverflowError`, and includes `authoring/test_verifier_regressions.py`. Recheck image-to-track registration, unselected identities, and §2.2 flagship difficulty on the revised bundle.
