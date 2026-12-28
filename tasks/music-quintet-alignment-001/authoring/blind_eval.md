# music-quintet-alignment-001 · Align five-stave score systems with recorded quintet excerpts

## Historical model observations

GPT-6.3 Astra xhigh, `web_search=0`, valid complete bijection and normal stop: reward 0, 26/30 in 25 turns. Two exchanges involve scores 06/10 and 18/26. Inspect pitch differences in those similar passages rather than treating a complete permutation as sufficient.

These are prior observations, not a blind run on a newly frozen bundle. A timeout, filtering, a tool or provider error and a turn-limit stop are not scored visual failures. Reference solvers and baselines are not model trials.

## Evidence and remaining checks

[URMP](https://doi.org/10.5061/dryad.ng3r749), K.515, `44_K515_vn_vn_va_va_vc`, via URMP-I2VA-Retrieval. Query and corpus system IDs provide the associations before independent file-name permutations. The local rebuild of both shuffles reproduces 30/30 pairs; the original upstream Parquet files have not been independently reacquired. The solver uses printed systems and audio, not a performance-video cue. Duration-only matching with detected bar spans yields 7/30 and filename order 3/30. Masking meter numerals alone lowered recovery to 26/30, so notation extraction is not invariant under arbitrary redraws.
