# Local GPT-6.3 Astra High trial

**One blind attempt, reward 0.** An independent hosted Codex subagent was requested using `gpt-6.3-astra` and reasoning effort `high` with no inherited conversation. It was instructed to use only a stdin shell runner to a fresh Docker container. The task's ordinary installed packages and inspection of its local media were available. The container was offline, with no host mounts, no labels, no reference solution, no scoring tools and no external media. No scoring feedback was given before submission. This is a local experiment, not a leaderboard result or an estimate of the model's pass probability.

The container limits were 2 CPUs and 3072 MiB memory. Some runs shared a physical VM. The nominal time limit was 7200 seconds. 74 shell calls spanned 414.062 seconds from the start of the first call through the end of the last. This tool window does not measure inference billing. The prompt, labels, solver, scoring code and assets were checked against pretrial digests. Harbor 0.31.0 oracle and nop each completed without trial exceptions, respectively earning 1 and 0.

## Outcome and interpretation

The model made one valid submission. The measured positions were 18/21 correct, directed adjacencies 19/21 and pairwise order 229/231 including the fixed reference. Its final four stems were U J G H. The source order is U G H J. It matched the parked scraper before G but placed J on the wrong side of a completed return. Its submitted answer, measurement table and contact sheet replayed byte for byte. The words “human-annotated” in the submitted notes refer to model-entered observations. No human review of this case has yet occurred.

See authoring/astra-high/JOINS.md and warp_review/audit.md. Two separate post-submission optical checks confirm that warp 20 becomes covered relative to 19. In G1, relative depth is +3.48 px. In J1 it is −0.63 px. The sign persists in all 7 full G frames and 3 full J frames across 162 settings of one measurement. A second measurement with 36 settings per frame also separates the groups. The 16-to-21 gap separates the return in H2 and the seated weft in J. Raw footage within H's final second confirms the intervening change. The supplemental frames are independent of scoring and unnecessary for the public comparison. A tool adjustment can explain the agent's hand cues, but J before G would expose an already covered part of the shoulder, incompatible with the stated continuous build without dismantling. These checks used the known catalog order. They were not additional model trials, and no grading condition or public input changed. The archive is one production record with gaps and no independent second camera.

**Previous studies in this local topic**. v1.0.0 (reward 1), v2.0.0 (reward 1), v3.0.0 (reward 1), v4.0.0 (reward 1), v5.0.0 (reward 1), v6.0.0 (reward 1), v7.0.0 (reward 1), v8.0.0 (reward 1), v9.0.0 (reward 1). Each tested version has one independent submission. The original local packages have been retained. Only the current version would be considered in a new contribution. The versions are not pooled as independent challenges or trials of an identical task.

## Verification

A fresh replay of the submitted procedure earned reward 0. The two answer files were byte-identical. For replay, copy only the contents of [program](program/) into an otherwise clean task workspace with its supplied media. In that workspace run

```sh
python solve.py --submit
```

Replaying any recorded annotations or visual measurements does not repeat those visual decisions. This is a check on the same completed attempt.

To verify the archived input fingerprints and the frozen score without executing any solver-submitted code, run `python3 -B authoring/astra-high/verify.py` at the root of an unpacked copy of this task using the same task dependencies. Logs include tool timestamps without command contents.

[answer.json](answer.json) · [report.json](report.json) · [trial.json](trial.json) · [activity.csv](activity.csv) · [item_scores.json](item_scores.json) · [replay-report.json](replay-report.json)

The development agent and the independent evaluation agent were separately requested with GPT-6.3 Astra High. The local parent workflow handled isolation, grading and the subsequent audit. No human approval, formal acceptance or authorship credit is assumed.

## Trial identity

This local review copy uses `ind-tapestry-order-001`. The single blind trial ran under the development identifier `ind-fastener-lineage-001`. All solver-visible files, evaluation rules, reference files, solution, Dockerfile and license notice are byte-identical. Only the folder and the `task.name` value changed outside authoring. The version has been retained. No further model attempt took place.

The unmodified trial.json records the original name and digests. The local verify.py additionally checks the original metadata against its recorded digest and accepts exactly the one name substitution in task.toml. Compare tested-metadata.txt with the new file for the complete difference.
