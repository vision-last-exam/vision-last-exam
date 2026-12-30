# Local GPT-6.3 Astra High trial

**One blind attempt, reward 0.** An independent hosted Codex subagent was requested using `gpt-6.3-astra` and reasoning effort `high` with no inherited conversation. It was instructed to use only a stdin shell runner to a fresh Docker container. The task's ordinary installed packages and inspection of its local media were available. The container was offline, with no host mounts, no labels, no reference solution, no scoring tools and no external media. No scoring feedback was given before submission. This is a local experiment, not a leaderboard result or an estimate of the model's pass probability.

The container limits were 2 CPUs and 3072 MiB memory. Some runs shared a physical VM. The nominal time limit was 7200 seconds. 199 shell calls spanned 473.174 seconds from the start of the first call through the end of the last. This tool window does not measure inference billing. The prompt, labels, solver, scoring code and assets were checked against pretrial digests. Harbor 0.31.0 oracle and nop each completed without trial exceptions, respectively earning 1 and 0.

## Outcome and interpretation

**One valid, reproducible visual failure** in the independent, code-enabled, network-isolated run. The attempt had the exact 89 nonempty panels, 199 transaction groups and 229 distinct stock numbers. It placed all 229 on the right panel with correct grouping and order. Complete entries were 198/199 lots, 88/89 panels and 228/229 individual placements including price. There was one substantive error, stock no. 220 in the first in-scope line of sales folio 151, panel 2. Its submitted price was 10,188 cents instead of 16,188. The solver's optical notes explicitly record 101.88. The resulting total is $60 short. The complete JSON and the zero reward reproduced in a clean container. No format error, OOM, restart or timeout.

Inspect stock spread 15, second-last row, and the customer account on sales 151. The middle digit in the stock entry has a rising stroke above the loop. The journal writes 161.88. Its total is 446.25. Subtracting the other two charges of 140.00 and 144.37 leaves 161.88 exactly. The first of the three contributes to the written bill but belongs to another stock register. The in-scope subtotal is 306.25. Record K-240 of the separate Getty index independently confirms the folio and value. Neither the 16 index exceptions nor the two pretrial corrections involve no. 220.

The file authoring/astra-high/EVIDENCE-220.md gives four direct source crops, their coordinates and the reconstruction steps. The prior stock-side reading and separate editorial check are retained. The failure is one wrong digit in one ledger, not evidence of broad inability, and the human contributor has not yet checked the wider reconciliation.

**Previous studies in this local topic**. v0.1.0 (reward 1), v2.0.0 (reward 1), v3.0.0 (reward 1), v4.0.0 (reward 1), v5.0.0 (reward 1), v6.0.0 (reward 1), v7.0.0 (reward 1), v8.0.0 (reward 1). Each tested version has one independent submission. The original local packages have been retained. Only the current version would be considered in a new contribution. The versions are not pooled as independent challenges or trials of an identical task.

## Verification

A fresh replay of the submitted procedure earned reward 0. The two answer files were byte-identical. For replay, copy only the contents of [program](program/) into an otherwise clean task workspace with its supplied media. In that workspace run

```sh
python solve.py --write
```

Replaying any recorded annotations or visual measurements does not repeat those visual decisions. This is a check on the same completed attempt.

To verify the archived input fingerprints and the frozen score without executing any solver-submitted code, run `python3 -B authoring/astra-high/verify.py` at the root of an unpacked copy of this task using the same task dependencies. Logs include tool timestamps without command contents.

[answer.json](answer.json) · [report.json](report.json) · [trial.json](trial.json) · [activity.csv](activity.csv) · [item_scores.json](item_scores.json) · [replay-report.json](replay-report.json)

The development agent and the independent evaluation agent were separately requested with GPT-6.3 Astra High. The local parent workflow handled isolation, grading and the subsequent audit. No human approval, formal acceptance or authorship credit is assumed.

## Trial identity

This local review copy uses `comm-gallery-ledgers-001`. The single blind trial ran under the development identifier `comm-stop-restoration-001`. All solver-visible files, evaluation rules, reference files, solution, Dockerfile and license notice are byte-identical. Only the folder and the `task.name` value changed outside authoring. The version has been retained. No further model attempt took place.

The unmodified trial.json records the original name and digests. The local verify.py additionally checks the original metadata against its recorded digest and accepts exactly the one name substitution in task.toml. Compare tested-metadata.txt with the new file for the complete difference.
