> Historical V1 evidence only. The replay instructions below apply to the [original checkout](https://github.com/cdb342/vision-last-exam/tree/f48e887daab91f8e6400fd2363e8247560eea8fe/tasks/comm-arabic-concordance-001). The [current trials](../trials/) use the combined register and index.

# GPT-6.3 Astra xhigh on the two-page concordance

**Two of three offline trials passed.** The original files in this folder are trial 1, retained at their original paths. Folders 2 and 3 contain the two follow-ups. All three used revision `19d974b76d1614f8296195f050aaf7e4084a1bdb`. The images, prompt, ground truth, grader and two-error allowance are unchanged. The earlier High trials are separate.

| Trial | Missing | Extra | Errors | Reward | Saved evidence |
|---|---|---|---:|---:|---|
| 1 | Q1 B3, Q5 B6 | None | 2 | 1 | [Answer](answer.json) · [Report](report.json) · [Run](run.json) · [Diff](metrics.json) |
| 2 | Q5 B6, Q8 B22 | Q8 B12 | 3 | 0 | [Answer](2/answer.json) · [Report](2/report.json) · [Run](2/run.json) · [Diff](2/metrics.json) |
| 3 | Q5 B6, Q8 A19 | None | 2 | 1 | [Answer](3/answer.json) · [Report](3/report.json) · [Run](3/run.json) · [Diff](3/metrics.json) |

## Where trial 2 lost credit

All entries except Q5 and Q8 agree with the source. Each missing or extra query–page–line association costs one error. The reference has 35 associations. Trial 2 reported 33 correct associations and one extra.

| Entry | Expected A / B | Submitted A / B | Cost |
|---|---|---|---:|
| Q5 `احتمال` | [31] / [2, 6] | [31] / [2] | 1 |
| Q8 `الطلاق` | [19] / [22] | [19] / [12] | 2 |

Count main text lines from the top of [A](../../environment/assets/A.jpg) and [B](../../environment/assets/B.jpg). The y ranges below locate each line's baseline in the supplied image, in pixels from the top. They are derived from the [RASAM 2 PAGE files and crop transforms](../README.md).

| Line | Baseline y | What to check |
|---|---:|---|
| B6 | 429–469 | In `وابدى احتمالات في تاويلهما`, Q5 matches the opening letters of the longer word `احتمالات`. All three trials found Q5 on B2 and Q7 on B6, but missed this embedded match. |
| B12 | 865–898 | This line includes `فقال لها ان`. There is no Q8 substring anywhere in the normalized line. Trial 2 alone listed B12 for Q8. |
| B22 | 1589–1614 | Q8 is visible in `على ان الطلاق بيد السيد`. The extra B12 and omitted B22 cost one error each. |
| B3 | 211–250 | Trial 1 missed Q1 in `لكان التناقض حاصلا`. |
| A19 | 1355–1356 | Trial 3 missed Q8 in `الى الطلاق فوجب`. |

The discrepancies concern embedded handwriting and line attribution. The answer alone cannot distinguish misreading a word from recording the wrong line number. Trial 2 completed normally with valid JSON. Correcting any one of its three discrepancies would bring it within the published allowance.

## Protocol and replay

Harbor 0.31.0 started a fresh Docker workspace for each blind trial. All container networks were disconnected before solving and web search was disabled. The solver could inspect the images and use local commands. It received no reference, verifier, previous answers or grading feedback. Each trial had zero retries. The run records omit private session data. The verifier produced the reports and rewards. The separate metrics files list the missing and extra associations.

From the task directory, run `python3 -B authoring/replay.py` to grade all three original answers and compare the reports, rewards and differences. To independently rebuild the index, save the two linked PAGE files as `311387.xml` and `311388.xml` in a separate directory and run `python3 -B authoring/replay.py XML_DIRECTORY`. This uses the queries in the prompt and sorts the 35 main-text lines per page by mean baseline height. It checks all 980 comparisons against the packaged reference without importing the generator.
