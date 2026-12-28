# ind-laser-meltpool-001 · Distinguish six deposition regimes from short SWIR sequences

## Historical model observations

GPT-6.3 Astra xhigh, `web_search=0`, normal stop, valid answer: reward 0, 23/24 in 27 turns. The single confusion was lack of fusion versus wire misalignment on run 19. Claude Opus 5.6 xhigh completed 24/24. No timeout or format failure is counted.

These are prior observations, not a blind run on a newly frozen bundle. A timeout, filtering, a tool or provider error and a turn-limit stop are not scored visual failures. Reference solvers and baselines are not model trials.

## Evidence and remaining checks

[Rosero-Montalvo, Martínez and Vaamonde](https://doi.org/10.5281/zenodo.19591106), `IR_DATASET_FULL.zip`. Sorted TIFF timestamps were split at gaps over 500 source timestamp units. Six class folders (GOOD and ERROR_I through ERROR_V) give the labels before feature extraction. The 6 references and 24 queries use 30 different (folder, run index) pairs, recorded in the private key. Use a common square-root intensity mapping; the figures above are feature separations on this set, not general temperature thresholds or an independent measure of physical sample quality.
