# GPT-6.3 Astra offline evaluation

### Missed redaction in the fourth opening frame

GPT-6.3 Astra xhigh returned empty arrays for both `redactions` and `mask_owners` on [clip_04_0_D.jpg](../../environment/assets/clip_04_0_D.jpg). The final offline verifier assigned **reward 0**. The trajectory records the mask search and follow-up audit in `item_42`, `item_130` and `item_216`.

The omitted strip spans columns 23 through 30 and rows 51 and 52 in the 38 by 60 native crop. Its half-open rectangle is `[23, 51, 31, 53]`. Missing those 16 pixels exceeds the per-crop allowance of eight. The source lies outside this crop's overlap component, so the required owner list is `["outside"]`.

The visual cue is a narrow, flat band in the lower part of the image. Inverting the two Lanczos resize matrices with phase indices (1, 1) gives a mean of 90.01 and a standard deviation of 0.58 across those 16 samples, on the thumbnail intensity scale. The expected mask level is 30 + 0.75 × 80 = 90. The samples in the immediately preceding row over the same columns range from 144 to 189. The strip is detectable from its contrast and rectangular support even without a second crop of the same region.

To inspect the measurement, run this from the task directory.

```sh
PYTHONPATH=solution python3 - <<'PY'
from PIL import Image
import numpy as np
from reconstruct import inverse
im = np.asarray(Image.open("environment/assets/clip_04_0_D.jpg"), float)
grid = inverse(60, 97, ("lanczos", 1)) @ im @ inverse(38, 79, ("lanczos", 1)).T
strip = grid[51:53, 23:31]
print(strip.mean(), strip.std())
print(grid[50:54, 22:32].round(1))
PY
```

## All offline evaluations on this revision

Three independent GPT-6.3 Astra xhigh sessions used the same public input manifest and completed with web search and workspace networking disabled. Two received reward 1 and one received reward 0. The table shows errors per component. The columns are identified by the measured reconstruction PSNR. Each column corresponds to one saved answer.

| Component | Checks | 63.00 dB | 62.82 dB | 63.34 dB |
|---|---:|---:|---:|---:|
| Mask owners | 240 | 1 | 0 | 0 |
| Redactions | 240 | 1 | 0 | 0 |
| Order | 20 | 0 | 0 | 0 |
| Overlap identities | 154 | 0 | 0 | 0 |
| Overlap registration | 308 | 0 | 0 | 0 |
| Thumbnail parameters | 539 | 0 | 0 | 0 |
| Final lineup | 10 | 0 | 0 | 0 |
| Positioned sizes | 978 | 0 | 0 | 0 |
| Reflections | 20 | 0 | 0 | 0 |
| Radiance | 1 | 0 | 0 | 0 |

The two affected fields describe the same missed strip. The [component diagnostic](../components.py) rescored all saved answers with the patched verifier. The original verdicts and reconstruction measurements were unchanged. The [failed answer](failure/answer.json), [trajectory](failure/trajectory.jsonl), [report](failure/report.json) and [reward](failure/reward.txt) document the visual error above. The receipt records the verifier hashes at collection time on a2cd7b7.

## Protocol

Each trial started a fresh, ephemeral Codex CLI session with `gpt-6.3-astra`, reasoning effort `xhigh` and a 7,200-second limit. The Windows workspace contained the instruction and Dockerfile-staged public assets. Python packages were installed from the task's dependency list before the trial. Model inference ran through the host. The elevated Windows workspace sandbox ran commands as CodexSandboxOffline with firewall egress blocking, network access disabled and approvals set to never. Both preflight TCP connections on port 443 returned WSAEACCES (10013). Search, plugins, apps, saved memory and subagents were disabled. The trajectory records zero web searches.

Only the public task files were staged for the solver. A separate offline invocation of the task's Python evaluator scored the submitted files after the agent exited. The exported receipt and report were checked by rescoring the answer against the attached task files.

The failure directory includes `run.json` with CLI settings, timing, network probes, tool counts, scorer command and hashes. The trajectory lists completed public messages, tool calls, file changes and command results in event order. Host paths are normalized, command outputs are represented by length and SHA-256, and CLI startup notices are omitted. The root manifest hashes repository inputs. Each staged manifest records the actual trial bytes, including Windows line endings where applicable.

## Rescore the failed answer

From the task directory, stage the public assets in `workspace/` using the Dockerfile layout. Copy the trial's submission into that directory and run the same evaluator.

```sh
mkdir -p logs workspace
cp authoring/astra-xhigh/failure/answer.json workspace/
python3 tests/evaluate.py --gt tests/gt.json --pred workspace/answer.json --reward logs/reward.txt --report logs/report.json
cat logs/reward.txt
```
