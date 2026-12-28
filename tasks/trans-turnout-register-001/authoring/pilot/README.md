# Earlier GPT-6.3 Astra xhigh pilot on the prose-only instructions

**One completed run on this presentation, reward 0.** The [submitted JSON](answer.json) was well formed and complete. The [original diagnostics](diagnostics.json) and [current verifier replay](report.json) agree. [Run metadata](run.json) describes the local setup. The number 4 in that record refers to the fourth presentation of these images. The first packaged release is 0.1.0.

| Check | Passed |
| --- | ---: |
| Exposure pairs with correct orientation | 49/49 |
| Complete site groups | 17/17 |
| Open sides | 17/17 |
| Crossings within 10 px | 49/49 |
| Horizontal rail positions within 8 px | 339/340 |

## The one miss

In [F09](../../environment/assets/F09.png), row 184, the right rail of the left route was reported at x = 117. The other three readings on that row each differ by one pixel. The projected X is just below this row. In the supplied coordinates the published marks on the disputed rail are (109, 177) and (136, 189), bracketed by (79, 167) and (158, 205).

The frozen PCHIP curve yields 126.04447 and the continuous centripetal Catmull–Rom curve used for the cross-check yields 126.15618. Both round to 126. The accepted interval is [118, 134]. The submitted reading misses it by one pixel. Changing just that entry to 118 on a temporary copy produces reward 1 in the verifier regression test.

A straight segment instead gives 124.75, rounding to 125. All 340 horizontal readings would pass with that alternative. The [sensitivity script](../validation/sensitivity.py) reproduces the comparison. This is a narrow measurement failure. A single trial does not show a persistent association failure or estimate the probability of success.

## Conditions

A fresh-context Codex subagent used GPT-6.3 Astra with xhigh effort. It received the English instruction and the 99 public input files in a separate local Windows workspace. The model ran online. The solver was instructed to use local files only, with web search and network access prohibited. No OS network isolation or Harbor container was used. There is no independent network audit. CPU, memory and time limits were instructions. The final answer file was written about 615 seconds after the start. No interim score or reference feedback was supplied.

The trial directory retained modification times from crop creation. Sorting these times could reveal same-exposure partners. They do not specify reflection, group, gap or rail position. The retained Python scripts contained no observed timestamp reads. Replaying the solver's second seam matcher with uniform times recovered 47/49 pairs with orientation, and the original layout script contains two explicit corrections for F15 and F47. This cannot establish what information was seen in every interaction.

The distribution normalizes file modification times and the Dockerfile repeats this after copying assets. The 98 PNGs, rows, reference and 8 px rail tolerance are unchanged. The packaged crossing limit is now 4 px, which this pilot also satisfies. The [trial wording](trial_instruction.md) described the schema in prose. The [packaged prompt](../../instruction.md) reorganizes that text, lists the input paths and rail order, adds a placeholder JSON array and requires a regular UTF-8 file. The submitted answer already met this requirement. This is a replay of the earlier trial, not a new run on the revised wording. The submitted answer was rescored without another model call. The normalization and rerun flags in the archived metadata describe the end of the pilot. Two subsequent [Harbor runs](../astra-xhigh/README.md) used the formatted prompt and normalized timestamps. Their results are reported separately.

Three earlier, different presentations of the same 49 exposures passed. They used single color images, then added the horizontal surveys, then split the color views into separate panels. This version used monochrome crops with new cut positions, randomly mirrored some near panels and retained the earlier measurement locations and tolerances. This initial series stopped at the first complete failure. These trials used different task presentations. The version numbers in the pilot metadata identify experiments only.

## Replay

Run from the task root. The command writes to a new temporary directory and leaves the submitted answer untouched.

```sh
out=$(mktemp -d)
python -I -B tests/evaluate.py --gt tests/gt.json --pred authoring/pilot/answer.json \
  --reward "$out/reward.txt" --report "$out/report.json"
```
