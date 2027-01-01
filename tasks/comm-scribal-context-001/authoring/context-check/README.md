# Latin concordance · review evidence

Run `python3 -B authoring/context-check/replay.py` from the task directory with Pillow installed. The script first checks the eight source lines, attachment offsets and 81 entries via [audit.py](../audit.py). It then reads the submitted JPEG and all three saved v0.4.0 answers, and compares its output to [result.json](result.json). For the unchanged binary verdicts and input hashes run `python3 -B authoring/replay.py`. These are replays of the same trials.

## A1.14 · what the image supports

In [A.jpg](../../environment/assets/A.jpg), look just above the final o and crossed q of the first line. The right-hand short bar is the queried mark. The [transcription on line 13](../sample/10.txt#L13) gives o + U+0303 and ꝙ + U+0303, whereas the earlier ꝙ in the line takes raised a (U+0363). The code for the right-hand bar follows that distinction. All three answers gave V there.

| Mark | Pixel crop, left/top inclusive and right/bottom exclusive | Component widths at gray < 160 | At gray < 170 |
|---|---|---|---|
| A1.12 and A1.14, M and M | 2510,145 to 2700,198 | 53 and 52 | 115, joined |
| A1.6, V | 905,97 to 1030,141 | 97 | 98 |
| A3.4 and A3.6, M and V | 624,414 to 742,462 | 40 and 40 | 41 and 41 |

These manually located regions use the original resolution, 8-connected dark pixels and a 100-pixel minimum area per component. At 160 the two A1 spans end at x=2614 and begin at 2621, a six-column break. This helps separate the marks. The mixed pair on A3 shows why width alone cannot identify a vowel. The full sweep from 120 through 190 is included so the threshold dependence is visible. The transcription supplies the class. The image comparison does not uniquely prove it.

## B4.3 and B4.4 · one base-letter error

Both offsets are 30. The four base positions are 29, 30, 31 and 32, counted from one. Both entries copy e at position 32 as o in every answer. Grouping by page, line and position counts the same error once. Excluding padding leaves 317 slots at 222 positions. In these runs the counts of positions with any wrong copy and with all copies wrong coincide.

| Saved xhigh trial | Wrong entries / 81 | Wrong base slots → positions | Wrong signs / 81 | Wrong signs / 80, granting A1.14 and ignoring every letter |
|---|---:|---:|---:|---:|
| [1](../astra-xhigh/1/answer.json) | 13 | 11 → 10 | 6 | 5 |
| [2](../astra-xhigh/2/answer.json) | 12 | 15 → 14 | 8 | 7 |
| [3](../astra-xhigh/3/answer.json) | 13 | 15 → 12 | 7 | 6 |

The required deliverable is a complete lookup index. A bad copy makes the corresponding lookup unreliable even if another entry repeats that letter correctly. The binary check fails once on any incorrect field. Repetition inflates descriptive counts, so these 81 windows should never be treated as independent trials. Even removing all context and A1.14 leaves errors, including B1.8, B1.9 and B1.11 in every answer. Some are clustered in the same line and may share a cause. This sensitivity check measures neither trained-reader performance nor a human difficulty threshold.

Codex assisted with this analysis and replay. See [source credits](../README.md). The task and its scoring rule are unchanged.
