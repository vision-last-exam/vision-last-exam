# Two alternating windows into a moving cup

The nearest alternative swaps the commands for the two rows below. M08 and M14 have identical time, x and y samples. M08 also accelerates vertically. At camera ticks 17, 19 and 21 the right window in the first row (R04) rises from −0.7 to 14.5 to 17.1 mm relative to rest. In the second row (R03) it goes from −1.4 to 9.6 and back to 5.0 mm.

![Interleaved camera ticks for M08 and M14, the vertical drives and the four assignment costs](evidence.png)

The recorded pairing costs 6.3332 for these two trips. Exchanging the commands costs 6.4803. In the 15-trip fit, excluding each selected triple in turn and re-solving gives a minimum of 50.10976 and a next-best cost of 50.25688. The gap measures separation under this objective. The original recording identifiers supply the labels.

## Source and timing

[Di Leva et al.](https://zenodo.org/records/18800898) provide one video and one trajectory CSV with the same stem for each of 15 robot runs. All 15 runs retain the exact 24-frame intervals from [e5b628e](https://github.com/SelfGala/vision-last-exam/blob/e5b628e7767735fdcd0300f6539a2ee26b505d24/tasks/phys-cup-slosh-001/authoring/source.json). Each sheet now contains twelve views. Counting from zero at the start of the interval, the left window keeps even frames and the right keeps odd frames. Adjacent observations are 1001/24000 s apart. No pair of sheets shares a camera frame.

Resize to 480 × 270 pixels and keep rows 32–155. The left window uses columns 186–215 and the right uses 330–359, inclusive. The crops retain the original colour transitions, glare and occlusions. The three banks were shuffled again, independently. [source.json](source.json) records the source hashes, frame indices and output IDs.

## Reading the wave

1. Locate the bright-to-dark waterline in each column using cumulative contrast in blue and green. Measure the median height across the window and the change in height between its outer thirds. Omit the local change when an edge runs out of view.
2. Integrate both horizontal components of a damped wave driven by the motion log. For the first cylindrical mode, the radius and fill depth give a frequency near 18.9 rad/s and an effective length near 42 mm. Vertical acceleration modifies the restoring force through `g + a_z`.
3. At signed transverse radius `u` the higher intersection on the viewing chord has approximate height `sqrt(1-u²) |X| + u Y`. Use `u = ±0.5` for the centre and offset by `±10/144` for the two outer thirds. Predict the height and local rise at each window's own exposure time.
4. Each candidate triple uses a single start time. Compare the sum and difference of the height residuals across all 23 neighbouring ticks, then add the two within-window rise losses. Minimize over start times and assign each left window, right window and command exactly once.

## Which cues matter?

| Method | Recovered |
| --- | ---: |
| Thresholded area correlation across five thresholds and three sign choices, best result | 10/15 window pairs |
| Best triple for each left window independently | 7/15 complete trips |
| Previous simultaneous fit with interpolation to left or right ticks | 17/30 or 20/30 strips |
| Instantaneous tilt from acceleration | 12/30 strips |
| Dynamic fit without vertical acceleration | 18/30 strips |
| Heights alone | 22/30 strips |
| Local rises alone | 26/30 strips |
| Separate start times for height and local rise | 28/30 strips |
| Shared time, both cues | 30/30 strips |
| Five-mode integration at 1 ms steps with both cues | 30/30 strips |

Three groups of motion logs have identical timestamps and horizontal commands. They are (M01, M06), (M03, M09, M10) and (M08, M12, M14). Omitting vertical acceleration makes the candidate costs within each group identical for every pair of windows. Even with the window pairs fixed, swapping commands within these groups gives at least `2! × 3! × 3! = 72` equally good assignments. The 18/30 entry is one such optimum.

The five-mode calculation uses the first five roots of the derivative of the order-one Bessel function for a cylinder. It gives a different runner-up, exchanging L01 and L04, with a cost gap of 0.20924. Both calculations recover the same 15 recorded triples. [The diagnostics](diagnostic.json) include the individual controls.

## Blind evaluation

On the alternating windows, GPT-6.3 Astra xhigh and High each recovered all 15 window pairs and assigned every pair to the right command. Both scored 30/30 (reward 1). Both used simulated sloshing and tracked moving reflections across different exposures. The xhigh run also checked the fast turns with a second fluid model.

Each run used a fresh Codex CLI session with local Python enabled. Windows MXC blocked outbound connections, web search was disabled and the first Python socket check returned WSAEACCES (10013) before the model read the task. The same prompt and 46 input digests were used in both sessions. The two predictions are byte-identical. The per-run records include the arguments, probe, timestamps and output digest.

Both nonvisual controls score 2/30. The prompt-only rule matches numeric suffixes. The metadata-only rule ranks the complete command logs by duration and peak vertical load and ranks PNGs by byte count within each bank.

On the earlier simultaneous windows, Astra xhigh scored 30/30 both in the submitted trial and in a fresh network-blocked run. [runs.json](runs.json) keeps those results separate from the alternating-window evaluation.

## Reproduce

Run from the task root with Python 3.11, NumPy, SciPy and OpenCV.

```sh
python authoring/check.py --trips
python authoring/diagnostic.py
python authoring/evidence.py
python authoring/reconcile.py "SOURCE"
```

The first command verifies the input and answer hashes, replays the task verifier and prints recorded and predicted pairs. The next two reproduce the controls and the figure. For the final check, set `SOURCE` to the extracted `Dataset_MUBO_Paper` directory to verify all 15 video/CSV joins, all 360 colour crops and all 30 labels.
