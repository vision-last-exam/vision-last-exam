# Frontier model runs

Both runs used **gpt-6.3-astra** at **xhigh** in fresh Codex sessions. Harbor 0.31.0 ran the task in an airgapped Linux container with four CPUs, 8 GiB, an isolated internal network, one network member and no host mounts. Model inference ran on the host through an online service. The solver could only run shell commands and view images in the container. Web search was disabled. Each run started with the 98 PNGs and rows.json and had 7,200 seconds of active time. The run summaries retain selected launch, isolation, clock and tool counts. Each answer and original report is copied from its Harbor trial.

| Run | Crossing limit | Oriented pairs | Groups and sides | Crossings | Rail readings | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [Current](current/run.json) · [answer](current/answer.json) · [report](current/report.json) | 4 px | 49/49 | 17/17 | 48/49 | 340/340 | **reward = 0** |
| [Earlier](earlier/run.json) · [answer](earlier/answer.json) · [report](earlier/report.json) | 10 px | 49/49 | 17/17 | 49/49 | 340/340 | **reward = 1** |

## What failed

The current run completed with a valid answer after 1,163 seconds of active time with no retries. The only miss was the crossing in [F34](../../environment/assets/F34.png). The submitted point (201.1, 74.1) differs from the rounded reference (202, 70) by (−0.9, 4.1) pixels. Its squared distance is 17.62, above the inclusive limit of 16. The crossing is the projected intersection across a physical gap. The model correctly measured every requested rail position, including the rows in this photograph.

The [measurement audit](../validation/README.md#a-boundary-case) also compares the same submission with the continuous PCHIP intersection before reference rounding. Its F34 error would be 3.89731 px and all 49 crossings would pass. The recorded result therefore depends on the pixel-center convention.

This result is sensitive to how the centerlines are interpolated. Using the same published control points and the functions in [replay.py](../validation/replay.py), PCHIP, Steffen and the limited-slope cubic give (202, 70) for F34. Straight segments give (202, 71), which would put this reading inside the tolerance. The grading reference uses PCHIP throughout. A single near miss gives no estimate of the model's success rate.

## Chronology and replay

The earlier run passed with a maximum crossing error of 4.12311 px under its stated 10 px rule. The crossing tolerance was tightened after observing that pass. The [validation notes](../validation/README.md) document a maximum 3.61 px shift between PCHIP and linear crossing estimates over these images. The new 4 px rule was in the prompt and verifier before the fresh current run. Both runs used the same public files, grading key and 8 px horizontal tolerance. The earlier prompt differed only in the crossing limit. The reference solution was also revised between runs.

[Rescoring the earlier answer](earlier/replay-4px.json) at 4 px leaves 47/49 crossings within tolerance. F07 and F24 both miss by a distance of √17 px. This is a retrospective comparison of the same submission. The [prior prose-only pilot](../pilot/README.md) used different instructions and weaker isolation. Interrupted attempts are excluded from the completed runs.

From the task root, replay both submissions under the current verifier with the following commands.

```sh
out=$(mktemp -d)
for run in current earlier; do
  python -I -B tests/evaluate.py --gt tests/gt.json \
    --pred "authoring/astra-xhigh/$run/answer.json" \
    --reward "$out/$run-reward.txt" --report "$out/$run-report.json"
done
```
