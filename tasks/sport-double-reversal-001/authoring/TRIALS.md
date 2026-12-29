# Frontier model trials

**Astra high and xhigh both marked the same crossing at frame 858, x = 3632.** Both gave B12 as the closing blue player. Astra high traced him back to B05, while xhigh correctly chose B04. Correcting that one opening ID makes the high submission pass. Sol high made the same blue error and also confused two white players.

## Blind scores

The model links open the unedited Harbor submissions. Each count uses the players named in that submission. A single incorrect link can therefore affect several measurements. All three answers were valid JSON and used legal shot times.

| Model and requested effort | Shots (s) | Complete pairs | Links | Gaps | Frames | Midpoints | Reward |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [GPT-6.1 Sol high](sol-high.json) | 23, 36, 43 | 2/4 | 6/8 | 5/8 | 5/8 | 5/8 | **0** |
| [GPT-6.3 Astra xhigh](astra-xhigh.json) | 23, 36, 44 | 4/4 | 8/8 | 8/8 | 8/8 | 8/8 | **1** |
| [GPT-6.3 Astra high](astra-high.json) | 22, 36, 44 | 3/4 | 7/8 | 6/8 | 6/8 | 6/8 | **0** |

## Where the tracks diverged

- **Blue, Sol row 2 and Astra high row 3.** At frame 477 the centers are 1 px apart horizontally and 5.5 px vertically. B05 accelerates to the right in front of B04, who slows down on the far side. W07/B05 are only 0.62 px apart in the second shot. For W07/B04 the gap is 109.04 px and the first crossing is at frame 858, x = 3630.31. Both Astra submissions located this crossing within 1.69 px.
- **White, Sol row 1.** W18 goes back to W05. Near frame 576, W05 stays close to the far touchline as W10 passes nearer the camera. Their centers are 1 px apart horizontally and 6 px vertically. Check head height and direction through frames 592–608. W10/B10 are just 40.44 px apart in the second shot.

All other rows passed. A separate video check given two candidates per disputed track selected B04 and W05. This was a guided check.

## Reproduce the diagnosis

Run `python -B authoring/replay_trial.py` from the task root. The [script](replay_trial.py) checks each answer hash, reward and row decision against the original Harbor reports. The task checksum and detailed counts above refer to the runs before GT compression. The compact verifier checks numerical details only for matching pairs at legal times. The script then uses the reference roster links to replace opening IDs in memory, keeping every number and closing ID fixed. Only the first table reports blind scores.

| Answer | Diagnostic edit | Complete pairs | Reward | Maximum gap / time / midpoint error |
| --- | --- | ---: | ---: | --- |
| Sol high | Correct either one of the two IDs | 3/4 | 0 | — |
| Sol high | W10 → W05 and B05 → B04 | 4/4 | 1 | 8.18 px / 2 frames / 4.44 px |
| Astra high | B05 → B04 | 4/4 | 1 | 3.46 px / 3 frames / 3.44 px |
| Astra xhigh | Original answer | 4/4 | 1 | 3.04 px / 3 frames / 4.44 px |

## Harbor run log

[Run log and full verifier reports](harbor_runs.json) · [Task and source checks](README.md)

| Model | Trial suffix | Tool calls | Agent seconds | Total seconds |
| --- | --- | ---: | ---: | ---: |
| Sol high | `YmZi5EZ` | 66 | 1796.37 | 1815.94 |
| Astra xhigh | `A6fJaLq` | 84 | 788.06 | 805.59 |
| Astra high | `Z3DQy9J` | 51 | 695.40 | 714.38 |

The log combines selected fields from Harbor’s `result.json` and the isolation checks with each complete `verifier/report.json`. Timestamps are UTC. The answer filenames, SHA-256 digests and requested Codex effort are supplied for review. Harbor records the model name. All three runs share a task checksum and finished without exceptions.

Each fresh Codex agent used the same instructions and a local command and image bridge to an offline Linux container. Local Harbor 0.31.0 allocated 4 CPUs, 8 GiB and 7,200 seconds. Only the videos and roster were present at launch. Inference ran online with `web_search = 0`. Grading began after submission with no feedback. There was one trial per setting, too few to estimate success rates.

An earlier single-roster pilot passed with Sol high. It lacked closing links and crossing marks and is excluded here.
