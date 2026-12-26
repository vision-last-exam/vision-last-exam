# VLE verifier checks and replay

Use the same answer bytes to compare two verifiers, including duplicate JSON names and precise decimal tokens. Regrade a saved answer without running the agent again, or view the recorded steps independently.

**Run only on trusted checkouts.** The runner executes the selected solution and verifier scripts directly on the host. Each run uses a separate workspace. These directories provide no sandboxing. Review both checkouts first. The timeline viewer never executes recorded actions.

Use Bash and Python 3.11+ on Linux or macOS. Run the examples from the repository root. Set `BASE` and `CANDIDATE` to paths to local checkouts, including reference masks. The v0.1 checks run without input videos. Use a clean virtual environment with NumPy, Pillow and SciPy for the tasks that use them. The runner itself uses the standard library. Optional screenshot embedding uses Pillow.

## Regression checks

Try a single task in the current checkout first.

```bash
python3 scripts/vle_replay.py check --common-only sport-cueball-leave-001
```

Expect five passes. To run the tool tests and compare revisions, use the following commands. The test suite is opt-in. It uses synthetic verifiers and trajectories.

```bash
python3 -m unittest discover -s scripts -p 'test_vle*.py' -v
python3 scripts/vle_replay.py --repo "$BASE" --output smoke.json check --common-only
python3 scripts/vle_replay.py --repo "$CANDIDATE" --baseline "$BASE" --output comparison.json check
python3 scripts/vle_replay.py --repo "$CANDIDATE" --baseline "$BASE" check med-ctpa-localize-001
```

The default task list comes from the baseline v0.1 registry, or the current one without a baseline. Explicit IDs let you check a subset or another release. The baseline supplies the oracle and the task-specific probe data. Both test shells receive the same answer or the same absence of an answer, in separate fresh directories. Without a baseline only one checkout is needed.

- Common checks exercise the oracle, reversed JSON object member order, a missing file, an array root and invalid JSON. Reordering preserves number tokens and array order. These expectations are for the object-based v0.1 tasks.
- Targeted checks in [vle_cases.py](vle_cases.py) cover 18 known tasks. They add 69 cases for precision boundaries, normalization collisions, literal duplicate names, invalid geometry, one-to-one matching and Unicode separators. They encode the intended fixes and will flag affected unpatched releases. Use `check --common-only` to separate baseline checks from pending repair proposals.
- To extend the suite, yield a task-local unique name, raw answer bytes and expected binary reward in `cases(task, oracle)`. Derive inputs from local task data. Avoid embedding reference answers. Include a failing example and a nearby valid control.

## Regrade archived submissions

```bash
python3 scripts/vle_replay.py --repo "$CANDIDATE" --baseline "$BASE" replay TASK_ID trial/
python3 scripts/vle_replay.py --repo "$CANDIDATE" replay TASK_ID saved.json --expected 0
python3 scripts/vle_replay.py --repo "$CANDIDATE" replay TASK_ID answer.json --asset mask.png
python3 scripts/vle_replay.py --repo "$CANDIDATE" --output audit.json batch trials.json
```

A trial directory can hold Harbor-style `artifacts/answer.json`, `verifier/reward.txt`, `agent/trajectory.json`, or a flat layout. Ambiguous layouts are rejected. An archived score is preserved as `recorded_reward`. It never sets the expected score. Only supply `--expected 0` or `--expected 1` when you have independently established the intended result.

For example, suppose a verifier once accepted duplicate keys and a new version rejects them. Without an expectation, comparing these checkouts reports `changed`. With `--expected 0`, it reports `fixed`. With only the new checkout and no expectation, it reports `observed` and retains the archived score for inspection. A trial directory without an answer is an error. Use the `missing` case in the common checks to test the deliberate absence of a submission.

Repeated `--asset` flags select local sidecars copied by basename. No files are inferred from paths embedded in an answer. Answer and report files are limited to 16 MiB each, sidecars to 64 MiB total.

Batch input is a JSON object containing `trials`. Paths are relative to the manifest directory. Each row needs a unique `id`, a `task` and a `source`. Optional fields are `expected` (integer 0 or 1), `trajectory`, `model` and `run` (nonempty strings), and `assets` (a list of files).

```json
{"trials":[
  {"id":"run-1","task":"med-ctpa-localize-001","source":"first-trial"},
  {"id":"run-2","task":"sport-tennis-serve-001","source":"second/answer.json","expected":0}
]}
```

## View saved steps

```bash
python3 scripts/vle_timeline.py trajectory.json --task TASK_ID --html replay.html
python3 scripts/vle_timeline.py runs.json --task TASK_ID --model MODEL --run RUN_ID --images frames --html frames.html
```

The viewer reads Harbor ATIF steps or a VLE website replay object or list. Selection must match exactly one run. Website runs without IDs use their one-based position within the selected task and model. For ATIF, `--run` matches `session_id` and `--model` matches `agent.model_name`. Parallel tool results retain their recorded order and are linked by call ID when available. The viewer omits dedicated reasoning fields, ATIF tool arguments and ATIF multimedia.

Playback uses the recorded step duration, limited to 0.25–30 seconds, or three seconds by default. With explicit `--images`, a VLE website replay may include static PNG, JPEG and WebP screenshots and normalized cursor coordinates. Only simple relative paths under the selected root are allowed. Local links, external URLs and animation are rejected. Images are re-encoded as PNG, limited to 8 MiB input per file, 16 megapixels, 8192 pixels per side and a 32 MiB embedding budget. Exported HTML works offline.

A timeline alone cannot prove what the verifier received. Supply the saved answer separately. ATIF files may lack a task name, so the caller is responsible for the pairing. Use `--trajectory FILE` and optional `--model MODEL` and `--run ID` with the replay command. By default the report includes only the step count. `--show-steps` includes visible text. Limit input traces to 64 MiB. Displayed text fields are truncated at 4096 characters. Inspect exports before sharing, since user-visible messages, observations and images can contain sensitive information.

## Reports and exit codes

A JSON report goes to stdout or a new file specified by `--output`. A summary goes to stderr. Use `--jobs` for concurrency (default 4) and `--timeout` for the per-script limit in seconds (default 60). Flags shared by all commands go before the subcommand. Each record contains SHA-256 digests of the verifier file set, answer bytes when present, selected assets and the oracle script when used. Pin checkout revisions and dependencies separately. The digests omit the operating system, dependencies and environment assets.

| Exit | Meaning |
|---|---|
| 0 | All expectations met, or no unexpected change in observational mode. |
| 1 | A mismatch, regression or unexplained change was detected. |
| 2 | Invalid invocation, failed script, timeout, missing output, inconsistent report or another run error. |

`fixed` means the current result newly matches the expectation. `regression` is the reverse. `pass` and `mismatch` indicate agreement and disagreement without a reward change. Without an expectation the statuses are `observed` or `changed`. Inspect individual task errors even if an error occurs before any case can run. A successful check can correspond to a correct reward of zero. A verifier error never counts as a rejected answer.
