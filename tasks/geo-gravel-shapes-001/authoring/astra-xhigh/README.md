# GPT-6.3 Astra xhigh · v0.7.0

All three planned trials finished and scored 0. Each used a new Harbor 0.31.0 Docker workspace with the task networks disconnected, web search disabled and no retries. The solver could use a terminal and inspect images. The solution, verifier, authoring material and other trials were unavailable during inference.

| Trial | Reward | Diagnostic | Specific errors (submitted → reference) | Evidence |
|---|---:|---|---|---|
| 1 | 0 | 12/18 locations, 12/18 complete | 02 photo B → D, 13 photo D → B, 17 center (417, 48) → (199, 149) | [Answer](./1/answer.json) · [Errors](./1/metrics.json) · [Run](./1/run.json) · [Score](./1/report.json) |
| 2 | 0 | 16/18 locations, 16/18 complete | 13 photo E → B, 14 on E off by 192.1 px with the wrong mirror | [Answer](./2/answer.json) · [Errors](./2/metrics.json) · [Run](./2/run.json) · [Score](./2/report.json) |
| 3 | 0 | 14/18 locations, 13/18 complete | 01 on A off by 248.2 px, 13 mirror 1 → 0 and 267° → 155° | [Answer](./3/answer.json) · [Errors](./3/metrics.json) · [Run](./3/run.json) · [Score](./3/report.json) |

Cast 13, now included under the uniform selection rule, failed in all three runs. Two runs picked the wrong photograph. The third located it on B but reflected it and returned 267° instead of 155°. Other errors include source substitutions and large within-photo offsets.

Keeping the new targets but applying the former count thresholds gives 12/12, 16/16 and 14/13 locations/complete poses. Only trial 2 would pass. The earlier casts and labels cannot be paired with these new answers.

[File hashes and Harbor digests](tested-files.json) identify the exact tested snapshot, recorded in Git as `b3db05bd0a1a6c2cbf8600a55ad8a6ee74ccb7c1`. The subsequent evidence commit adds only reviewer files under `authoring/`. The full task digest may therefore differ. The prompt, inputs, solution and grader are byte-identical. Run `python3 -B authoring/replay.py` from the task directory to regrade the three answers and check all tested file hashes.
