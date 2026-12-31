# Independent blind trials

Each requested model ran once on this version at high effort in a fresh ephemeral Codex CLI session. The agent received only instruction.md and the public PNGs plus generic local workspace and runtime instructions. No solution, archive, controls, other runs or grading feedback was provided. Shell and local Python image processing were enabled. Web search was disabled (web_search=0) and sandboxed commands had no network. Model inference itself used the Codex service. This is a local code-enabled evaluation, separate from Harbor oracle and nop tests.

| Requested model | Wall time | Reward | Exact breakdown |
|---|---:|---:|---|
| gpt-6.3-astra | 149 s | 1 | site set 1/1, gain 1/1 |
| gpt-6.1-sol | 350 s | 1 | site set 1/1, gain 1/1 |
| gpt-5.6-luna | 5153 s | 0 | site set 0/1, gain 0/1 |

gpt-5.6-luna — Submitted 1200 sites with 0 correct out of 1 required. Submitted gain -15 versus 737 required.

### Failure analysis of tc3

The submitted JSON was valid. Luna produced 1,200 sites with zero overlap with the one correct site, and an incorrect gain. No score was lost to formatting or time limits. It returned before the 90-minute cutoff. Its own report flagged unresolved scan alignment.

There were two distinct errors. The saved row-based and column-based reconstructions disagreed at 36,006 of 36,864 crossings. Even allowing an arbitrary vertical translation, at most 177 row-grid sites agreed with the source terrain. Running an exhaustive priority-flood intervention search on that recovered grid still gives an incorrect optimum. Independently, the final search considered only the 1,200 deepest wet sites. Even if granted the correct grid, that shortlist excludes the true optimum, a dry site. This is evidence of both a failed visual reconstruction and a separate search heuristic error in this run. It does not imply the task is unsolved by stronger models. The two successful agents reported exact regeneration of all input pixels.

The two strongest tested configurations both inverted horizon profiles, reconciled their intersections and optimised the storage change. No success in 18 signal-based sorting runs given the line family, starts, orientations and privileged height evaluation. Giving the sorting algorithm the true height profiles raises this to 3/6. A solution need not place every line correctly to recover the winner. Results from individual runs within one model family do not estimate an overall pass rate. A successful reference reconstruction or a failed shortcut is insufficient evidence of a frontier bottleneck.

## Design history

Astra and Sol also passed a pilot with known line starts and extra corner information. The source raster and intervention rule were retained. Only the acquisition and the available calibration information changed.

## Reproduction

See self_eval.json for exact input hashes, runtime versions, wall times, requested model IDs, answer hashes and verifier counts. The blind runtime had SciPy 1.17.1, while the task Dockerfile pins 1.15.3. The run ceiling was 90 minutes. Elapsed times include service latency. They are not comparable hardware benchmarks.
