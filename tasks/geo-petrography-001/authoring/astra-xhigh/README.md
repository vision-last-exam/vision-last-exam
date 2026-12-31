# GPT-6.3 Astra xhigh

GPT-6.3 Astra xhigh failed one blind trial on `74fad8cb` (reward 0). Mean IoU was 0.9307 in A and 0.5346 in B (each must reach 0.85). The lowest class IoU was 0.1977 in field B, label 4 (minimum 0.70). Only scored interiors enter these overlaps.

In B, 3,879 scored alkali feldspar samples were marked unknown and 760 were assigned to quartz. Quartz IoU was 0.4521, while hornblende reached 0.9541. The same format and sampling worked for A. The error is concentrated in tracing the two pale phases in B against the published mineral labels. Both maps were valid and graded without a timeout.

## Protocol

The tested revision is recorded in [run.json](run.json). Harbor 0.31.0 started a fresh Docker workspace. All container networks were disconnected before the solver received the original instruction. Web search was disabled. The solver could run commands and inspect images inside that workspace. It did not receive the reference, verifier, earlier answers or scoring feedback. The harness ran the submitted verifier after the agent finished, with no retry.

[Answer](answer.json) · [Grader report](report.json) · [Reward](reward.txt) · [Additional diagnostics](metrics.json)

The diagnostics are a separate breakdown of the saved answer. The reward comes from the task verifier. Indices for views, queries, entries and lines are one-based. The run record excludes private session data.

## Replay

From the task directory, in the task's Python environment, run

```sh
d=$(mktemp -d)
python3 -B tests/evaluate.py authoring/astra-xhigh/answer.json "$d"
diff -u authoring/astra-xhigh/reward.txt "$d/reward.txt"
diff -u authoring/astra-xhigh/report.json "$d/report.json"
```
