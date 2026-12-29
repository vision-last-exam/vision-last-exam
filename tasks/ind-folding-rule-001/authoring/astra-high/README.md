# Single blind trial · GPT-6.3 Astra High

**Submitted reward 0. One valid submission.** The model recovered 436 numerical values. All individual errors were below 10°. The limit of 3.5° per-channel mean absolute error was exceeded in two of fourteen signals. [Original answer](answer.json), [per-channel errors](signals.csv), [model and input fingerprints](trial.json), [solver](solve.py) and [solver notes](SOLVER.md) are preserved. No answer or threshold was changed after submission.

| Take and hinge | Readings | Negative signed errors | Mean signed error | MAE | Maximum | MAE after removing any one reading |
|---|---:|---:|---:|---:|---:|---:|
| R05 clear | 24 | 23 | −3.952° | 3.964° | 6.379° | 3.859–4.130° |
| R07 clear | 13 | 13 | −3.571° | 3.571° | 5.786° | 3.386–3.758° |

## Interpretation

The error is systematic underestimation of the signed clear-end angles in the two darker, patterned scenes. A single outlier does not explain R05. The two scenes also differ in viewpoint and motion. This observation cannot isolate lighting as the cause. R07 is a narrow miss. Shifting reference times by −5 ms makes that signal pass. R05 still fails throughout the tested −10, −5, −1, 0, +1, +5 and +10 ms offsets. The uncorrected joint table gives the same two failing channels as the common-timestamp reconstruction. The clock anomaly affects the black end, while both misses are on the clear end.

**Important counterevidence.** The submission had a lower pooled MAE than the official reference method on this instance (1.232° versus 1.349°). In a separate post-hoc replay, replacing the solver's final blend with its own reduced-camera-correction fit, keeping the other processing unchanged, passes all fourteen signals. The worst signal mean is then 2.778°. Raising only the mean limit to 4° would likewise pass the original submission. Neither counterfactual was scored as a new model trial. These results support a calibration and solution-selection failure in this one submission. They do not establish a persistent inability to recover the motion. See [analysis](posthoc.json) and [alternate replay](alt_replay.json).

## Trial conditions

The selected model ID was `gpt-6.3-astra`, reasoning `high`. The independent Codex subagent did not inherit the author's conversation. Its prescribed shell runner forwarded commands on stdin to a Docker container with networking disabled, 2 CPUs, 3 GiB RAM, no host mounts and no solution or test directory. Hosted inference ran outside that container. Only the prompt and 16 task inputs were installed. No web search or scoring feedback was provided. The run had a 5,400-second limit. There were 64 shell invocations, with 911.974 seconds from the first to the end of the last. This is a local test, not an official leaderboard run. Token and billing data are unavailable.

The solver fitted projected reflector and edge observations, estimated registration and timing corrections, and blended several models. It inspected depth during development but its final code uses the color clips, calibration and center pose. Copying only the submitted solve.py into another clean offline container reproduced the answer and all 14 diagnostic CSVs byte for byte. Replaying code is not another model attempt.

## Commands from the task directory

```bash
python3 -B authoring/astra-high/check_trial.py
docker build -t folding-rule-trial environment
docker run --name folding-replay --network none --cpus=2 --memory=3072m -i folding-rule-trial python - < authoring/astra-high/solve.py
docker cp folding-replay:/workspace/answer.json /tmp/folding-replay.json
cmp /tmp/folding-replay.json authoring/astra-high/answer.json
```

To reproduce the one-line diagnostic, pass an unused file path such as `/tmp/alternative-fit.py` to check_trial.py. This writes the alternate code without changing solve.py. Run that file through the same Docker command with a different container name, then score its answer with tests/evaluate.py. The recorded submission is the only answer credited to the model.

The timing, leave-one-out and fixed-threshold diagnostics can be recreated with `python3 -B authoring/astra-high/recheck.py /tmp/rbo-cache` after the data rebuild. The per-frame CSV estimates have limited precision. Their column regrades in posthoc.json are approximate diagnostics. The separate alt_replay.json records the exact one-line program replay, including the original isolated-reversal handling.
