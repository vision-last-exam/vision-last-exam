# Reading the submitted photograph

**Correction after review.** The previous key carried over a version number
from Multimodal Inference Bench. The author confirmed that the photographed
note omits it during the reconstruction review. The photograph is
unchanged. The revised instruction, key, replay and grader all use the
photographed line. Inserting either `6.3` or `63` fails the exact comparison.

## Inspect the evidence before reading the key

[Numbered source photograph](index.png) · [Assembly with and without IDs](assembly.png) · [Three overlapping magnifications](detail.png) · [Five small marks](marks.png)

![Source pixels above and corresponding IDs below](assembly.png)

The upper panel uses nearest-neighbour samples from the JPEG. Dark blue
denotes empty space. The lower panel adds the traced outlines and IDs.
All 24 pieces bearing visible writing appear once. The visible side of 00
has no identifiable ink. Its gold outline shows a possible position along
the upper margin, with no bearing on the transcription.

### Check the line from left to right

| Region | What to compare in the source and assembly |
| --- | --- |
| Astra | The paired diagonals on 01 and 07 meet above the crossbar near source (600,590). Follow the curves on 06 and 22 across their shallow common edge. The longer diagonal tear toward 02 and the final letter on 09 fix the reading direction. |
| 猜 | The final Latin letter on 09 faces 08. The crossing strokes of 犭 are visible around source (810,610). The strokes on 21 sit above the right side of 08. The sloping lower edge of 08 meets 11 across the lower part of 青. |
| 不到 | The horizontal stroke continues across the long 21–19 boundary. Compare the three short lower strokes on 17. The bent mark on 19 sits over a small loop on 17. The long vertical and hook split across 16 and 24 form the right side of 到. |
| 我写 | Two short upper strokes on 16 face 15 and 14. The loop on 15 and crossed strokes near source (845,953) on 14 belong together. Piece 04 carries the cap above the bent lower stroke on 14. |
| 了啥 | The wavy stroke on 18 can resemble a 3 in isolation. Its lower end faces the small stroke at the right of 14. Its opposite edge carries a short stroke that closes the loop on 10. That loop sits to the left of the roof on 20 and the lower curve on 23. Moving 18 to the number position breaks both joins. |
| 吧？？ | The small loop on 05 and strokes on 12 and 13 lead to the two question marks. The first spans 12, 03 and 13. The second is visible on 03. |

### Why the decimal disappeared

The mark near (567,1254) on 21 and the speck near (803,637) on 08
both land within 猜. The short dash near (632,992) on 16 lands above
the crossing in 我. The isolated dots on 13 and 03 align below the
question marks. [These paired crops](marks.png) use the same transforms as
the overview. The candidate stem and loop of a 6 would require reusing
24 from 到 and 10 from 啥. There is no remaining pair of written digits
with a point between them in this arrangement.

The resulting line reads **Astra 猜不到我写了啥吧？？**. The grader compares
all letters and Chinese characters after NFKC, case folding and removal
of whitespace and Unicode punctuation. Digits remain significant.

## Reproduce the diagram

Run `python reconstruct.py` in this directory with NumPy and OpenCV
(tested on Python 3.11, NumPy 2.2.6 and OpenCV 5.1.0). It reads only
[placement.json](placement.json) and the shipped photograph. The script
checks the input hash, requires all IDs exactly once and rejects clipping
or overlapping raster masks. It regenerates the four PNGs and
[seams.csv](seams.csv). Only the JPEG goes into the solver workspace.

Source coordinates are pixels from the top left, with y increasing
downwards. Subtract the anchor, rotate clockwise by the recorded degrees,
then add the position and the common canvas offset (1030,198). All pieces
use the same scale. The script copies visible pixels without drawing
strokes, interpolating gaps or changing contrast in the reading panel.

The manual outlines and ink landmarks were developed from the image,
including exploratory traces from the earlier XHigh workspace. Candidate
joins were adjusted using boundary proximity, projected ink endpoints
and the fit of adjacent pieces. The CSV reports the Euclidean separation
of 27 selected landmark pairs in image pixels. Median separation is
7.02 px, ranging from 2.92 to 14.25 px. The largest is between 19 and
17. The sheet curls, the traces include some shadows, and gaps remain.
These are descriptive residuals from a proposed fit, not grading
tolerances. The placement was developed with knowledge of the earlier
answer. It supports inspection of the reading without proving uniqueness.
The Harbor oracle checks grading by replay.

## Provenance and overlap

Youxin Jiang photographed the physical note and released the image under
CC BY 4.0. The 1279 × 1706 JPEG is 97,015 bytes. Removing metadata and
trailing data preserved the decoded pixels. Its SHA-256 is
`09ce96cfdec3f7803a33eba288fc1e694908d98b1a52d0c0521478a08ba84bc9`.

The concept and much of the wording come from Multimodal Inference Bench.
Prior familiarity with that sentence could help. Neither the earlier
photograph nor its reveal image was used to place these fragments.
[VLE #98](https://github.com/vision-last-exam/vision-last-exam/pull/98)
uses DARPA cross-cut scans and asks three questions. Both tasks involve
matching edges and split handwriting. Here the output is a complete
mixed-script line from one photograph of irregular tears.

## Evaluation

The earlier OpenLux `gpt-6.3-astra` High and XHigh runs saw an instruction
that incorrectly specified digits. Both used 32 offline Python rounds.
Regrading their saved answers gives edit distances 12 and 11, respectively,
and reward 0 for both. These historical runs cannot measure performance
on the revised instruction.

Three fresh GPT-6 family Codex agents received only the revised instruction
and the released JPEG. Each was asked to use up to 32 shell calls and seven
minutes. SSH carried commands to separate network-disabled Python workspaces
with one CPU and 4 GiB of RAM each. No search or grading feedback was
provided. All three returned valid JSON. Counts are agent-reported shell
calls, including access to the instructions.

| Trial | Calls | Submitted text | Edit distance | Reward |
| --- | ---: | --- | ---: | ---: |
| A | 28 | Misa你好你会唱春天的故事吗 | 14 | 0 |
| B | 32 | GLM会写音乐吗 | 12 | 0 |
| C | 24 | Gemini 2 Pro 会取代 Sora 吗？ | 17 | 0 |

The submissions change both the Latin name and the Chinese words.
Ignoring punctuation cannot correct those errors. These short development
trials do not estimate performance at the full 7,200-second budget.

Static validation and all nine verifier robustness probes passed.
Harbor 0.31.0 on rootless Docker returned 1.0 for oracle and 0.0 for
nop with no retries or trial errors. The host required `--cpus ignore`.
