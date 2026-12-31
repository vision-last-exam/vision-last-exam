# Local GPT-6.3 Astra High trial

**One blind attempt, reward 0.** An independent hosted Codex subagent was requested using `gpt-6.3-astra` and reasoning effort `high` with no inherited conversation. It was instructed to use only a stdin shell runner to a fresh Docker container. The task's ordinary installed packages and inspection of its local media were available. The container was offline, with no host mounts, no labels, no reference solution, no scoring tools and no external media. No scoring feedback was given before submission. This is a local experiment, not a leaderboard result or an estimate of the model's pass probability.

The container limits were 2 CPUs and 3072 MiB memory. Some runs shared a physical VM. The nominal time limit was 7200 seconds. 18 shell calls spanned 196.672 seconds from the start of the first call through the end of the last. This tool window does not measure inference billing. The prompt, labels, solver, scoring code and assets were checked against pretrial digests. Harbor 0.31.0 oracle and nop each completed without trial exceptions, respectively earning 1 and 0.

## Outcome and interpretation

A valid submission scored zero. It matched 245 of 245 packet associations, 1,820 of 1,820 cross-table links, 884 of 910 winning-card codes and six of 35 running balances. Only six boards were wholly correct. The independent container replay reproduced both the answer and the 910-row audit ledger byte for byte.

The solver read the three opener patterns H8, H9 and HT as HT, H8 and H9, respectively. The same misreading propagated to 210 appearances. On scored board 7, Table 1, trick 9, C20 tile 3, the four visible hearts are 10, 8, 6, 9 in compass order. The blind worksheet places the ten with East even though the north impression has four pips on each outside column and two in the middle. This leaves the winning *code* HT unchanged but gives the trick to the other team. The source reports three and two N–S tricks on the two tables. The submitted balance ends at +3 instead of +4. Replaying only a simultaneous renaming of those three ranks in the submitted observations reproduces all 3,010 fields. This is a diagnostic calculation with no second model trial.

See authoring/astra-high/READING.md for source-page and diagram coordinates, the complete discrepancy audit and instructions. The pixel lineage test independently re-identified all 323 files across 144 original pages without the permutation key. All six possible assignments of the three disputed ranks were checked against C20. Only one fits those pip counts. At the 210 affected appearances, closed-pip detection agreed at 208 and independent fixed-pattern comparison at 209. The three exceptions do not overlap and can be read in the original tiles. The provided supplementary excerpts are the League's separate score recap and round report, digitized by Google from the New York Public Library copy. They are excluded from the blind input. These failures are linked consequences of one systematic template reading, not independent observations.

**Previous studies in this local topic**. v0.1.0 (reward 1), v2.0.0 (reward 1), v3.0.0 (reward 1), v4.0.0 (reward 1), v5.0.0 (reward 1), v6.0.0 (reward 1), v7.0.0 (reward 1), v8.0.0 (reward 1). Each tested version has one independent submission. The original local packages have been retained. Only the current version would be considered in a new contribution. The versions are not pooled as independent challenges or trials of an identical task.

## Verification

A fresh replay of the submitted procedure earned reward 0. The two answer files were byte-identical. For replay, copy only the contents of [program](program/) into an otherwise clean task workspace with its supplied media. In that workspace run

```sh
OPENBLAS_NUM_THREADS=1 python solve.py --submit && OPENBLAS_NUM_THREADS=1 python audit.py
```

Replaying any recorded annotations or visual measurements does not repeat those visual decisions. This is a check on the same completed attempt.

To verify the archived input fingerprints and the frozen score without executing any solver-submitted code, run `python3 -B authoring/astra-high/verify.py` at the root of an unpacked copy of this task using the same task dependencies. Logs include tool timestamps without command contents.

[answer.json](answer.json) · [report.json](report.json) · [trial.json](trial.json) · [activity.csv](activity.csv) · [item_scores.json](item_scores.json) · [replay-report.json](replay-report.json)

The development agent and the independent evaluation agent were separately requested with GPT-6.3 Astra High. The local parent workflow handled isolation, grading and the subsequent audit. No human approval, formal acceptance or authorship credit is assumed.

## Trial identity

This local review copy uses `game-whist-collation-001`. The single blind trial ran under the development identifier `game-cubie-telemetry-001`. All solver-visible files, evaluation rules, reference files, solution, Dockerfile and license notice are byte-identical. Only the folder and the `task.name` value changed outside authoring. The version has been retained. No further model attempt took place.

The unmodified trial.json records the original name and digests. The local verify.py additionally checks the original metadata against its recorded digest and accepts exactly the one name substitution in task.toml. Compare tested-metadata.txt with the new file for the complete difference.
