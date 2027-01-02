# Recover two currents from a tidal channel

Two overhead surveys of a channel were taken under different flow and wave conditions. Each survey sampled seventeen successive stations across a transect from the same bank toward the opposite bank. The records are mixed in pairs. Restore the two surveys, then estimate their surface speed profiles in metres per second.

## Recordings

For station numbers 01 through 17 the two observations are /workspace/s01a.png and /workspace/s01b.png, and so on through s17a.png and s17b.png. Exactly one file per station belongs to each survey. Letter assignment is independent at different stations. Within a survey all stations were recorded simultaneously with a single camera. Across surveys the station numbers represent corresponding fractions of two nearby transects, not identical world points. Spacing is roughly two metres. The two sections are approximately 30 and 32 metres wide.

Each sheet contains 16 rows of 18 monochrome frames, each frame 56 by 56 pixels, in chronological row-major order. They are consecutive video samples at 30 frames per second. Both surveys were orthorectified to 0.030 metres per pixel in both directions. Each window is fixed over one field measurement site. The primary current runs approximately along increasing image columns. Surface ripples need not travel with the water. Moving tracers, waves, glints, residual platform motion and stationary material can coexist. The surveyed depths are between about 0.5 and 2.4 metres.

## Target

The target at each station is the field survey's surface speed estimate derived from an acoustic Doppler profiler, not a pattern speed, a depth average or the speed of the camera. Call the survey with the higher arithmetic mean across the seventeen reference speeds "fast" and the other "slow". The task concerns these particular field records. No general hydrological prediction is requested.

## Answer and scoring

Write one regular UTF-8 JSON file /workspace/answer.json of at most 65,536 bytes with exactly these keys, each a list of length 17 in station order.

* "fast_files" contains the letter "a" or "b" identifying the fast survey file at each station. The other file belongs to the slow survey.
* "fast" and "slow" contain the corresponding speed estimates as finite numbers between 0 and 3 inclusive, in metres per second.

All seventeen file assignments must be correct. Separately for each survey the mean absolute error must be at most 0.08 m/s and the root mean square error at most 0.12 m/s. Both use all seventeen stations with equal weight, before any rounding. Meeting every condition gives reward 1. Otherwise the reward is 0, including a missing file. Extra fields, duplicate keys, booleans and nonstandard constants are invalid.
