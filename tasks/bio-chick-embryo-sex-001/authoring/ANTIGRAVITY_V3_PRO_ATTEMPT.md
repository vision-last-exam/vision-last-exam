# Local Antigravity/Gemini pro final-V3 blind — 2026-12-29 20:58 to 2026-12-30 07:02 CST

**Outcome: COMPLETED. Valid final five-pair JSON received 2026-12-30 07:02:06 CST. Per-pair accuracy
1/5 = 20%; all-five reward = 0.** This was the same fresh blind conversation started on 2026-12-29,
continued after a Google API transport failure; not a second independent sample.

## What was used

- Local Google Antigravity desktop hub (`hub_55202.json`, language_server 2.35.0).
- `ag.py -C <blind_kit_v3> -m pro ...`; a short probe returned `OK-PRO`, and pro-alias metadata showed
  `modelName`/`planModel` = `MODEL_PLACEHOLDER_M562`, `apiProvider: API_PROVIDER_GOOGLE_GEMINI`.
- Blind conversation `c1efa604-70fa-4920-990c-4ed23916f986`, created 2026-12-29 20:58:23 CST.
  Prompt: query-only `blind_kit_v3` (300 anonymized eggs, 1,416 JPEGs, five 30-egg cohort pairs, no sex labels
  and no labelled reference set). Initial instruction SHA-256 `94715b8d2c9e110d3e87a2a361fec99ea0c7e10990f448ce36f6ed5022c54626`;
  kit `prompt.md` SHA-256 `40364379bc83a7dddd3c368eaeaebd7bc242d711a39cc4830a018e9b1ad8aa1b`.

## Timeline and outcome

- 2026-12-29 20:58–21:43: the agent read `prompt.md`, inspected the query directory, wrote/ran local Python
  image-analysis scripts and cohort analyses (127 steps, ~14 min), emitting interim planner text only.
  At ~21:12 the Google API stream aborted (`wsarecv: connection aborted`); retries exhausted eight
  OAuth/cloudcode timeouts/DNS failures. This was an infrastructure transport failure, **not** a model failure
  and not scored as an answer. `ag.py` returned early on interim planner text twice; the trajectory API was
  polled directly and the same conversation was continued.
- 2026-12-30 ~06:59: the same conversation was resumed (network-recovery continuation; continue existing
  analysis, same local-only constraints, finish required JSON; no labels, answer hints or new data). It ran
  12 more steps including a paired HH19→HH25 developmental trajectory check, and returned the final answer
  at **07:02:06 CST**. Trajectory went IDLE at **step 150**. `ag.py` again printed early interim text; the
  answer was read from the final trajectory/planner response and independently parsed against private GT.

## Returned answer (verbatim)

```json
{"female_cohort":{"pair_1":"B","pair_2":"B","pair_3":"B","pair_4":"B","pair_5":"B"}}
```

## Private GT and score

| Pair | Model answer | True female cohort | Correct? |
|---|---:|---:|---|
| pair_1 | B | B | yes |
| pair_2 | B | A | no |
| pair_3 | B | A | no |
| pair_4 | B | A | no |
| pair_5 | B | A | no |

**Per-pair: 1/5 = 20%.** All-five binary reward: **0**. Valid, complete JSON, a genuine model answer.
Model at final step: `MODEL_PLACEHOLDER_M562` / `API_PROVIDER_GOOGLE_GEMINI`; alias requested `-m pro`.

## Execution mode

The prompt instructed: work only in the local blind kit; no web search/internet/external information; do not
reuse previous conversation. It was **not OS-airgapped** and no network sandbox was enforced. **No web/search
tool call was observed** in the trajectory. The kit contains no labels and private GT was never in the solver
directory. The model used local file reading and local Python commands.

## Evidence files (source: `artifacts/vle_response_20261229/sexing/`; copies under `authoring/final_v3_blind_20261230/`)

- `BLIND_V3_RESULT.md` — result writeup.
- `blind_v3_answer_20261230.json` — exact final answer; SHA-256 `894fbf23fa4e772d9a7106c3cdcf4ab6e44fc4435a2016518c530d1e5331900f`.
- `blind_v3_result_20261230.json` — machine-readable answer, private GT, per-pair booleans, reward, metadata.
- `antigravity_v3_pro_final_trajectory_20261230_0702.json` — final IDLE trajectory (3,647,125 bytes),
  final planner response step index 150; SHA-256 `a17aae9b2c23db2a0950fc0c28d5d2dc9803e5e3f22207c1fcc1262b962e9ad6` (original; privacy-redacted copy, pass 1: `322ca14daff66d724f992f1a31f5d89b892399c166b0d4866f365b215d241686`; pass 2 (local-path redaction, current copy in repo): `a64a02e3eb3a4706b7e9f08c20f54feabe6a0de206d0b9ea888a4d407c59ca75`; see `REDACTIONS.md`).
- `antigravity_v3_pro_resume_20261230_0700_stdout.txt` / `_stderr.txt` / resume prompt/logs/poll evidence.
- Earlier attempt logs: `antigravity_v3_pro_r1_*`, `antigravity_blind_*`, `codex_auth_probe_*` and the
  `final_v3_blind_attempts_20261229/` mirror.

## Earlier failed channels (not model failures)

Local Codex 0.167 `gpt-6.3-astra` xhigh returned OAuth token-refresh 403; local Claude Code 2.1.355 had only
MCP OAuth (`api_error=no_credential`); the first Antigravity hub attempt failed because the app exited and no
hub came up. These infrastructure attempts are not counted as model failures and contributed no answer.

## Interpretation

A mainstream Gemini pro agentic model with local code access produced a valid answer and failed the
query-only version of the item (1/5 pairs, reward 0). This was a query-only blind, not the 951-label full
environment. *2026-12-31:* full-task runs now exist (`full_task_20261231/`). GPT-6-Astra passed 5/5 and Claude
Opus 5.5 scored 3/5, so this Gemini result is one of three self-evaluations, not evidence of frontier failure
on the full task. It does not remove the §2.1 #2/#5 supervised-ML/static-wrapper policy
risk. Prior diagnostic single-egg probes (Claude Opus 5.6 xhigh 6/16; GPT-6.3 Astra xhigh 6/16) are related
attribution evidence only.
