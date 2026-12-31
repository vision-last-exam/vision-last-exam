# Full-task frontier self-evaluation, 2026-12-30/31 (siai-0)

Two mainstream coding agents were each given a fresh copy of the **full task**: `instruction.md`, the
951 labelled reference eggs and the 300 query eggs. Unlike the earlier Gemini run, this was not the
query-only kit, and both agents had local code execution. Results:

| agent / harness | answer | per pair | reward |
|---|---|---|---|
| **GPT-6-Astra**, OpenAI Codex CLI 0.172.0 `codex exec`, `reasoning_effort=xhigh`, `sandbox=workspace-write` | `B,A,A,A,A` | **5/5** | **1 (pass)** |
| **Claude Opus 5.5** (`claude-opus-5-5`), Claude Code `claude -p`, `--permission-mode acceptEdits` | `A,A,B,A,A` | **3/5** (pair_1, pair_3 wrong) | **0** |

Private GT (`tests/gt.json`): `B,A,A,A,A`. Both answers are valid JSON with exactly the required keys.

## Setup (identical for both runs)

- Host siai-0. Start times 2026-12-30 13:32:54 EST (Codex) and 13:32:59 EST (Claude), i.e. 2026-12-31 ~02:33
  China Standard Time. Codex finished ~13:50 EST; Claude finished ~13:41 EST.
- Separate fresh working copies: `/tmp/hshen14_sexing_vle_20261231/env_codex` and `.../env_claude`.
  `reference/` and `query/` are byte-identical to `environment/assets/` (`diff -rq` empty), and
  `instruction.md` is identical to the task's `instruction.md`. The only path change is that `/workspace/reference`
  becomes `./reference`, which the prompt states.
- The same prompt text went to both agents (`codex_gpt-6-astra/prompt.md`, sha256 `67fc0f69…893a`; embedded
  verbatim in `claude_opus-5-5/launch.sh`). It says: work only in the assigned folder, local Python/torch allowed,
  use the 951 labelled references in any way, no web/internet/external information/other directories, no
  previous conversation.
- No ground truth was present anywhere on siai-0 at run time. The only copies of this task's `tests/gt.json` and
  `authoring/private_mapping.json` on that host were extracted at 2026-12-30 20:22 EST, about 6.5 h after both
  runs finished (filesystem birth times). No cache or previous run outputs were placed in the working copies.
- **Network.** Codex ran inside its `workspace-write` sandbox, which disables network access by default; no
  override was configured, and the log shows no network command. Claude Code was not given web tools (the
  `--allowedTools` list has only Read/Edit/Write and a Bash allowlist), but `pip` was allowed and the run
  was not OS-network-isolated. Neither run is a hardware airgap. Both are agent harnesses with code execution
  and `web_search` effectively 0, as `TASK_DESIGN.md §2.2` asks.
- Neither failure is an infrastructure failure. Both runs completed and wrote `answer.json` themselves.

## How GPT-6-Astra solved it (from its own scripts and logs, `codex_gpt-6-astra/`)

The solve did not come from a CNN. Its CNNs trained from scratch stayed at per-egg AUC ≈0.46–0.49
(`solver_scripts/cnn.log`, `cnn_d4.log`). Per-egg logistic regression on HH25 features reached AUC ≈0.56–0.57
(`feature_models.log`). The answer came from these steps:

1. **Hand-engineered image features.** `extract_features.py`, `normalized_features.py` and `extract_shape.py`
   compute multi-scale high-pass, gradient, ridge and Laplacian statistics per region, intensity-normalised
   ratios, vessel density, shape and LBP features. These are averaged per egg for each of the four
   stage×view slots (HH19/HH25 × heart/wide).
2. **Linear-kernel ridge regression** on the 951 labelled references (`transductive.py`: `K = XXᵀ/n + 1`,
   ridge `alpha` ∈ {0.03…10}).
3. **Joint transductive cohort decoding.** All 2⁵ = 32 A/B sign assignments are scored jointly. The score
   combines the ridge mean with a residual-covariance coupling across the 300 query eggs (`strength` ∈ {0…3}).
   The decoder therefore uses the guarantee that each cohort is all-female or all-male.
4. **Model selection on simulated held-out cohorts** drawn from the reference set (15 repeats). The agent
   estimated a held-out per-pair accuracy of 0.88 and an all-five accuracy of only **0.60** for its final ensemble
   (`validation_report.json`). It then averaged three feature families with 4 configurations each
   (`finalize.py`).

### Sensitivity of the pass (our post-hoc analysis, `analysis/`)

We counted how many of the agent's own grid configurations (6 `alpha` × 6 `strength` per family, scored on
the real query) reproduce the GT (`analysis/grid_pass.py`, output in `analysis/grid_pass_output.txt`):

| feature family | configs giving exactly `B,A,A,A,A` | pair_1 correct |
|---|---|---|
| `egg_normalized` (pooled) | 8/36 (22%) | 13/36 |
| `egg_features` (raw) | 16/36 (44%) | 25/36 |
| `egg_shape` (log) | 24/36 (67%) | 33/36 |
| **all** | **48/108 (44%)** | 71/108 |

Pairs 2 and 4 are correct in every configuration. Most misses are on pair_1, which is a close call. The pass is
therefore real, but it is not robust across broad, untuned parameters. It depended on the agent's validation-based
selection and ensembling, and the agent itself estimated ~60% all-five success. This is our analysis of the
agent's saved outputs, not an extra model run.

## Claude Opus 5.5 (`claude_opus-5-5/`)

The agent reported a from-scratch CNN at AUC 0.50 and hand-crafted features peaking at AUC ≈0.54. It found
that an apparent shared sex axis disappeared under within-pair shuffling. It answered with low stated
confidence, using five correlated variants of one feature model. Prediction `A,A,B,A,A` gives 3/5 pairs and
reward 0. Only the final reply is preserved (`cc_run_output.txt`); the workdir was not archived into this
packet.

## What this means for the task

- A mainstream frontier coding agent **can** solve the full task with code execution: 1 of 2 full-task
  agents passed. Together with the query-only Gemini run (1/5 pairs, reward 0), the self-evaluation record
  is **1 pass and 2 failures across 3 runs**.
- The passing method is a supervised pipeline on the supplied labels: hand-engineered summary features, a ridge
  model, then group decoding. It is not visual inspection. This weakens our earlier statement that
  hand-crafted/tabular features fail. That statement held at the **per-egg** level (AUC ≤.57). With cohort-level
  joint decoding, a feature + ridge pipeline can reach the item. See `POLICY_COMPLIANCE.md` for the policy
  consequences, in particular prescreen Gate 6 `tabular_ml_anchor_solvable`.

## Files and hashes (sha256)

- `codex_gpt-6-astra/answer.json` `d6139268…5b25`; `final_reply.txt` `db0e0e4b…a86a`; `prompt.md` `67fc0f69…893a`;
  `codex_exec.log` `24a7bcb2…5862` (full agent transcript, 1,953 lines); `validation_report.json` `42e60593…aa50`;
  `RESULT.md`; `launch.sh`; `solver_scripts/` (all agent-written `.py` plus key logs).
- `claude_opus-5-5/answer.json` `40d2e7dd…addae`;
  `cc_run_output.txt` `5503e845…31f8`; `launch.sh` `15a2728e…6c33`; `RESULT.md`.
- `analysis/`: `grid_pass.py`, `grid_pass_output.txt`, `query_transductive_{results,raw,shape}.json`. These are
  compact query-level records (per-config prediction and marginals) extracted from the agent's transductive outputs.
