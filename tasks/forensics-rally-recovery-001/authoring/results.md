# Checks on the release inputs

## From pixels to the path

| Test | Correct block starts / 147 | Whole sets / 21 |
|---|---:|---:|
| Video packet size, second frame, parent given | 11 | 0 |
| First-frame thumbnail, parent given | 16 | 0 |
| First-frame histogram, parent given | 9 | 0 |
| Local displacement and roll, parent given, nearest | 89 | 1 |
| Same with center-of-rotation correction | 124 | 8 |
| Joint placement with between-block motion | 146 | 20 |
| Joint placement with moving contour | 147 | 21 |
| RMS in 32 subintervals per slot, parent given | 10 | 0 |
| PCM at zero lag, parent given | 18 | 0 |
| Full circular time correlation, parents inferred | 39 | 0 |
| Full circular GCC-PHAT, parents inferred | 78 | 2 |
| Centered 1,920-bin log magnitude, parents inferred | 102 | 4 |
| Local phase, all parents and buffer heads searched | 147 | 21 |

All controls use the release files. The image and level controls get the true parent, a substantial advantage. Except for the two nearest-motion rows, controls impose disjoint slots by dynamic programming. The audio comparison searches all 3,840 circular shifts where applicable and can infer parents via maximum-weight assignment. The best magnitude control recovered all 21 sound parents. It left 45 incorrect placements and supplied no picture information. The two no-media controls use valid, disjoint block starts and fixed forward or reversed IDs. Both get 0 complete bridges and reward 0. There are no text, coordinate or timestamp sidecars.

**Video check.** The motion model alone resolves all 21 parents. It chooses start 3 in place of 1 on the third block of B11. At the mid-gap, the two edge extrapolations differ by 12.8 pixels for the recorded placement and 122.0 for the alternative. See [the held-out crop](geometry.png). The solver uses the same contour rule for all blocks. Across 904 line votes, kernel widths 4, 6, 10 and 20 px give gap estimates 96, 96, 97 and 98 px. The actual gap is 96. All four widths crossed with three contour weights (1.25, 1.50, 1.75) return the complete key. Holding the width and weight fixed, effective roll arms of 72, 80, 83.06 (estimated), 90 and 96 px all work. The smallest full-placement runner-up gap is 0.10916 cost units on B14. This is an empirical separation under the fitted model, not an uncertainty bound on camera pose.

**One frame makes a measurable difference.** A second estimator checks the two hypotheses for the sixth picture block of B21, A10 slot 17 versus 18. [Direct intensity registration](neighbor.py) uses no feature tracks. Fit a translation or rigid motion on the 80, 112, 144, 176, 208 or 256 rows nearest the gap. Compare the displacement of the crop center between the two B frames with that of each proposed A pair. At 112 rows, the translation residual is 0.256 px for 17 and 1.030 px for 18. Both full-height fits favor the wrong neighbor. Now register the first frame of each of the other six blocks to the disputed one. At every height under both models, at least five of the six displacement comparisons favor 17. The median residual is smaller for 17 in all 12 settings. This post-hoc comparison assumes the other six placements. It checks the observed error independently of the oracle's motion estimator.

**Audio check.** The native gain period inferred from A is 60 samples. Across B blocks the greatest energy coefficient of variation at the winning phase is 0.000048, versus at least 0.0157 at alternatives. This reveals the gain grid only. The best parent and slot beat all 439 other choices by at least 0.03246 normalized correlation units after searching cell rotations, with the narrowest gap on B3. Taking Hann-windowed bins from 18, 19, 20 or 21 through 30 gives all 147 starts. Starting at bin 0 gives 142 and bin 22 gives 146. Three new independent circular re-reads and permutations of every query preserve 147/147. This test depends on the two decoded channels of the original release. Lossy retranscoding or an unrelated stereo capture can change their coherence.

**Does file order matter?** In [five additional trials](reorder.py), independently permute all A and B records, shuffle both sets of seven blocks in every B record and rotate each sound buffer again. Apply these changes to the decoded release inputs. Run the unchanged estimator, including fresh tracking in the new order. Undo the relabeling on its output before opening the key. All five runs reproduced the exact chain. This checks dependence on file order and read offsets on the same exposures. No new capture is implied.

## Construction history

The first prototype deleted ordered bursts. A simple motion test recovered every picture placement. The next version used independently permuted picture and audio pairs but retained aligned waveforms. A zero-lag attack given the true parents recovered 138/147 sound starts. The final version keeps **all** windows, starts and permutations from that second version and introduces filtering, level control and independent buffer positions. No example was accepted or removed by comparing solver output to the key. The loss mechanism and solver were developed on this recording. In particular the silhouette term was added after observing the B11 failure and the phase band was tested on the released data. This is a solvability demonstration on a specific artifact, not a held-out generalization claim.

## Engineering checks

- Source rebuild matched both movies and the key byte for byte. The two assets total 19,455,557 bytes. Each was decoded from its first packet. Metadata inspection and the repository prompt audit found no source tags, example leaks or periodic labels.
- [Harbor](harbor.json) 0.31.0 on rootless Docker, two trials per agent. Oracle 1.0 twice and nop 0.0 twice. No trial errors or trial retries. The host lacks delegated CPU control, so the runs used `--cpus ignore`. The debug logs report skipped OS autodetection and a best-effort download of the absent nop answer. Separate Docker inspection confirmed linux/amd64. A network-disabled container verified input hashes and the absence of tests, solution and answer.
- Eight applicable strict JSON probes passed in the container. The answer schema consists entirely of arrays and integers, so the generic object-key probe does not apply. Separate regression tests exercise duplicate keys, invalid UTF-8, deep nesting, special files, overlapping blocks, wrong legal permutations and every integer position. All 12 shell checks and 11,659 direct checks passed, including 9,755 invalid submissions, 1,901 valid but wrong answers and three equivalent correct encodings.

## Frontier attempts

OpenLux returned `gpt-6.3-astra` for both requested reasoning settings. One fresh run per setting, no grader feedback, no model web tools, `web_search = 0`. The API orchestrator contacted the model. Each solver's Python ran in a separate network-isolated Linux namespace with just the two media files initially available. Calls could inspect decoded frames as PNGs. Each run allowed 32 Python rounds, 600 s per calculation and 7,200 s overall, including API time. Transport interruptions were retried from the last completed turn, without resetting the clock. From API request 19 on high and 18 on xhigh, only the latest tool images were sent with each request. All prior text and files were retained, and the model could request the saved PNGs again. The image count includes repeated views. The harness exposes PCM to Python, with no direct audio attachment. The harness logs image requests, Python exits, response model, asset digests and stop conditions in [runs.json](blind/runs.json). These are two observations. They cannot establish a population pass rate below 20%.

| Effort | Python calls | Views | Valid | Picture parents / 21 | Sound parents / 21 | Picture starts / 147 | Sound starts / 147 | Complete bridges / 21 | Reward |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| high | 32 | 40 | True | 21 | 21 | 146 | 147 | 20 | 0 |
| xhigh | 32 | 12 | True | 21 | 21 | 146 | 147 | 20 | 0 |

The hit columns compare slot numbers within a B record even if the parent was wrong. A complete bridge requires both correct parents and all fourteen correct starts.

Both runs produced the same valid JSON byte for byte. Their first saved answers appeared after calls 21 and 23 respectively. The 32 code-bearing responses differ at every corresponding turn. The per-turn digests, view counts, Python exits and file-presence flags in [the run record](blind/runs.json) let reviewers distinguish the runs without publishing private reasoning. One high calculation exited 137. Three xhigh calculations exited 1. Both continued, completed their last calculation and reached the round limit. The verifier used the answer file present at that limit.

Each run recovered the full chronology, all sound starts and 146 picture starts. The only difference from the ledger is the sixth picture block of B21. Both chose slot 18 in A10, one frame late. The direct-registration check above tests that exact alternative. The error matters because it changes which original exposures survived. A one-slot tolerance would accept both files. Neither the identical outputs nor the binary scores demonstrate a low population success rate. In particular the new audio processing defeats simple waveform shortcuts, but both models still solved the sound part.

On the earlier aligned-waveform version, high recovered 21/21 complete bridges and xhigh 20/21. On xhigh, the sixth picture block of B21 was one slot off. Both runs used different audio and are excluded from the table.
