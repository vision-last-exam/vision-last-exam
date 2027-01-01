# GPT-6.3 Astra xhigh · v0.4.0

All three planned trials finished and scored 0. Each used a new Harbor 0.31.0 Docker workspace with the task networks disconnected, web search disabled and no retries. The solver could use a terminal and inspect images. The solution, verifier, authoring material and other trials were unavailable during inference.

| Trial | Reward | Diagnostic | Specific errors (submitted → reference) | Evidence |
|---|---:|---|---|---|
| 1 | 0 | 68/81 correct, 6 sign and 7 context errors (overlap possible) | A1.14 `oqVtu` → `oqMtu`, A4.6 `xuMoa` → `xuMte` | [Answer](./1/answer.json) · [Errors](./1/metrics.json) · [Run](./1/run.json) · [Score](./1/report.json) |
| 2 | 0 | 69/81 correct, 8 sign and 7 context errors (overlap possible) | A1.14 `oqVtu` → `oqMtu`, A4.6 `xiMde` → `xuMte` | [Answer](./2/answer.json) · [Errors](./2/metrics.json) · [Run](./2/run.json) · [Score](./2/report.json) |
| 3 | 0 | 68/81 correct, 7 sign and 10 context errors (overlap possible) | A1.14 `oqVtu` → `oqMtu`, A4.6 `xiMua` → `xuMte` | [Answer](./3/answer.json) · [Errors](./3/metrics.json) · [Run](./3/run.json) · [Score](./3/report.json) |

All three read A1 sign 14 as a superscript vowel (V) instead of a floating bar or curl (M), even with the attachment position fixed. Ten entries were wrong in all three runs. The fourth line of A also shows errors in the neighboring base letters.

Applying the former alignment and weighting to these new outputs gives 11, 10.5 and 11 points. All three would pass that rule. The new offsets also change the information available to the solver.

[File hashes and Harbor digests](tested-files.json) identify the exact tested snapshot, recorded in Git as `0cde258a575afc6bcf4ff2501392fc618efd95cf`. The subsequent evidence commit adds only reviewer files under `authoring/`. The full task digest may therefore differ. The prompt, inputs, solution and grader are byte-identical. Run `python3 -B authoring/replay.py` from the task directory to regrade the three answers and check all tested file hashes.
