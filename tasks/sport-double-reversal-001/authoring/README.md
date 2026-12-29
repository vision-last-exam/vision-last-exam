# Four pairs in one football replay

**[Frontier model trials and error analysis](TRIALS.md)** · [Harbor log and verifier reports](harbor_runs.json) · [Replay the three submissions](replay_trial.py)

GPT-6.3 Astra xhigh passed. Astra high and GPT-6.1 Sol high both assigned the same blue player to the wrong opening teammate. The trial notes identify the relevant frames and show what happens when only that label changes.

## Solvability

Track the players between the rosters at frames 235 and 1401, using shoulder height and direction of travel before and after the blue overlap near frame 477 and the white overlap near frame 576. Compare 25-frame mean horizontal positions in the two shots and each of the ten hold blocks, then slide the window one frame at a time to find the first strict change to the target order and the players’ horizontal midpoint for each transition. Exhaustive search over 20,825 time triples in the published tracks yields one set of four disjoint pairs and eight valid edits, all with the same eight crossing marks. Guided measurements from the video for one such edit had maximum errors of 4.10 px for the signed gaps, 3 frames for crossing times and 4.44 px for midpoints, well within the respective limits of 14 px, 12 frames and 20 px.

The first guided check used selected players, time intervals and a frame-1200 waypoint from an earlier draft. The second used known pairs. These checks measured visibility and error margins. Only the blind trials tested discovery from scratch.

## Why the pairing matters

Of 76 time triples with at least four qualifying pairs, 68 reuse a player. Each remaining triple has five candidate pairs. W06/B10 meets every motion condition but blocks both W06/B06 and W05/B10. All eight valid edits therefore use the same four pairs. The best minimum separation is 68.36 px. Every different assignment falls at or below 53.54 px. The 60 px threshold was chosen after examining the source geometry and before blind testing.

The best of 891 roster-only geometry settings recovered 7/8 target links. Three optical flow and six foreground tracking settings all failed to produce a passing edit.

## Source and checks

The two silent recordings are unchanged, renamed copies of [TeamTrack](https://www.kaggle.com/datasets/atomscott/teamtrack) from the [pinned TrackBench release](https://huggingface.co/datasets/trackbench/teamtrack/tree/284b3fc7318da887b4eefbeb935c23f2605c4008). See [NOTICE](../NOTICE). The published boxes include interpolation. In block 52 the video gives approximately −194 px for W09/B07 and the annotation gives −153.04 px. Both clear the hold threshold. Exact gap estimates are requested only for the two short shots.

The [compact ground truth](../tests/gt.json) stores the allowed choices for each shot, the four pairs, their closing IDs, signed gaps by shot and the eight crossing marks. All positions are in pixels. During the rebuild, exhaustive search checks that the allowed times form a complete Cartesian product, with one matching and identical crossing marks across all eight edits. This includes checking the 60 px separation in every hold block. The verifier compares the submitted integers against the exact references in hundredths of a pixel.

Run from the task root with Python 3.11. For the two source checks, install PyArrow and place `F_20200220_1_0030_0060.mp4`, `F_20200220_1_0060_0090.mp4` and `boxes.parquet` together in `SOURCE`. See the [opening ID map](ids.json).

- `python -B authoring/replay_trial.py` verifies the three submissions and reproduces the diagnostic edits.
- `python -B authoring/enumerate_play.py SOURCE` checks all 20,825 time triples and the competing pairings.
- `python -B authoring/rebuild.py SOURCE` compares both MP4s byte for byte, reconstructs the 40 roster boxes and 29,520 rolling sums from 30,000 published boxes, and checks the compact GT. Add `--write` to regenerate it.

Codex assisted with design, code, visual checks, testing and writing. All scoring data come from the published tracks.
