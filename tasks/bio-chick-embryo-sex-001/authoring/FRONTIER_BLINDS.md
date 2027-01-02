# Frontier-model blind evidence (sexing from the released Mahler LSCI images)

All runs below were blind to labels and used fresh sessions. Raw logs and SHA-256 hashes are in
`authoring/prior_feasibility_20261227/blind/` and `authoring/prior_feasibility_20261227/blind_parent_independent/`
(copied from the 2026-12-27 feasibility outbox).

## 1. Single-egg few-shot visual quiz (worker PREREG fecbb720…, 2026-12-27)

Kit: 8 labelled exemplars (4F / 4M) + 16 held-out HH19 queries (8F / 8M), 512×512 8-bit heart crops, neutral IDs.
Prompt: images are LSCI of day-3 chick embryo blood vessels, sex confirmed by PCR; exactly 8 F / 8 M among queries.
No algorithm, no reference training data beyond the 8 labelled images.

| solver (fresh, read-only) | correct /16 | reward (all-16 threshold ≥14) |
|---|---|---|
| Claude Opus 5.5 (`claude -p`), run 1 / run 2 | 6 / 6 | 0 / 0 |
| Codex `gpt-6-astra` config xhigh, run 1 / run 2 | 6 / 8 | 0 / 0 |
| **Claude Opus 5.6 xhigh** (parent; modelUsage=claude-opus-5-6, --effort xhigh) | **6** | 0 |
| **GPT-6.3 Astra xhigh** (`codex exec -m gpt-6.3-astra`, accepted; served id not echoed) | **6** | 0 |
| Parent independent kit (4 refs, 12 queries; Claude Opus 5.5) | 6/12 | 0 |

- Binomial two-sided p vs 0.5 for 6/16 = 0.4545 (or 0.895 for the one-sided used by worker);
  each model predicted 8 F (exactly the balanced prior), so constant-class/prediction bias cannot pass.
- Agreement: the five distinct LLM runs agree with each other on 10–14 of 16 items (chance ≈8) yet their
  majority vote is 6/16. They share a consistent but non-predictive visual cue.
- Same 16 items, supervised reference CNN (ResNet18, 3 seeds, trained on the other 1,117 HH19 eggs): **10/16**
  (AUC 0.703; per-seed 14/10/10). This shows an ordinary visual classifier can extract some signal; the LLMs did not.

## 2. Final V3 cohort item — earlier (2026-12-28) attempt, SUPERSEDED by the completed run in §5

A query-only blind kit for this item (300 query eggs, two views, no labels, same prompt) was built and handed to
the root agent, 2026-12-28 08:24 CST. Local flagship attempts failed for infrastructure/auth reasons, NOT model
failure: Claude Code 2.1.355 reported no credential (`api_error=no_credential`); Codex 0.167 with configured
`gpt-6.3-astra` / xhigh ran 275 s and stopped with an OAuth token-refresh 403, no answer file. At that time **no
valid flagship response on the final V3 cohort item had been obtained** (an evidence gap, not a failure result).
This was closed on 2026-12-30 — see §5 for the completed Gemini pro blind answer (1/5 pairs, reward 0).
The kit is available at local `artifacts/sexing_vle_sprint/blind_kit_v3.tar.gz` and DGX
`/home/antares/sexing_vle_sprint/blind_kit_v3.tar.gz` (4.8 MB). Raw auth-failure logs from the local attempts are in
`authoring/final_v3_blind_attempts/` (Claude `api_error=no_credential`, Codex OAuth refresh 403 / workspace routing timeouts).

## Interpretation / limitation

The flagship runs above were performed on the single-egg few-shot probe, not with the 951 labelled reference eggs
of the final task, because the lab server was offline and no remote Claude/Codex was available to the authoring
agent. They indicate that flagship models do not recover sex from the released images by visual inspection of a
few exemplars. (Full-task runs with the labelled references are in §6; there, one agent passed by training on
the labels.) On the final cohort item a solver without the reference labels has only the same per-egg images;
its per-egg signal is weak even for our trained CNN (full-data both-day ensemble per-item AUC .647 mean, accuracy
59.87%). The V3 information-existence evidence in REFERENCE_EVIDENCE.md shows our supervised reference passes the item.

## 3. 2026-12-29 re-attempt under the updated §2.2 (main f562e0b)

Updated §2.2 accepts any mainstream frontier vendor (GPT, Claude, Gemini, Qwen, …) and asks for model name,
execution mode, outcome and per-item X/N breakdown. We tried the available legitimate local channels on the
query-only V3 blind kit (300 eggs, 1416 JPEGs, no labels):
- **Local Codex 0.167 (`gpt-6.3-astra`, xhigh, read-only, ephemeral)** — retried 2026-12-29 19:42 CST; OAuth
  token refresh still `403 Forbidden`; no answer. Logs: `authoring/final_v3_blind_attempts_20261229/codex_auth_probe_*`.
- **Local Google Antigravity / Gemini agent hub** — installed (`Antigravity.exe`, language_server), but no hub
  running; `Antigravity.exe` exits immediately on direct launch and no `hub_*.json`/language_server appears;
  `ag.py` printed "no running Antigravity hub, starting the app..." then produced no response (bounded run;
  terminated). Direct launch also exited. No model response, so no served model id to report. Logs:
  `authoring/final_v3_blind_attempts_20261229/antigravity_blind_*`.
- **Local Claude Code 2.1.355** — credential file still only has `mcpOAuth`; prior `api_error=no_credential`.
  Not counted as a model failure.

**Result at 19:45 CST: invalid/infrastructure attempts only; no valid frontier response yet.** These early
attempts do not support a frontier-failure claim. The prior successful 6/16 single-egg probes (Claude Opus 5.6
xhigh, GPT-6.3 Astra xhigh) remain diagnostic-only evidence. Execution mode of those probes: instructed
read-only/no-web, **not OS-airgapped** (`web_search=0` was instructed, not network-enforced). A final-task run
was subsequently completed in §5.

### Later local Antigravity/Gemini pro attempt (20:58–21:43 CST, after hub became available)

The hub did come up later and **`-m pro`** succeeded in a probe. Probe metadata showed
`apiProvider: API_PROVIDER_GOOGLE_GEMINI`, `modelName`/`planModel` placeholder
`MODEL_PLACEHOLDER_M562`. A fresh final-V3 blind conversation
`c1efa604-70fa-4920-990c-4ed23916f986` then ran for **127 steps over ~14 minutes**,
reading the query-only kit (300 eggs/1,416 JPEGs, no labels) and running local Python
feature analyses. It emitted only interim progress updates, never the requested final
JSON. At ~21:12 the Google API stream aborted ("wsarecv: An established connection was
aborted"); continuing the same conversation exhausted eight retries with OAuth/cloudcode
endpoint timeouts/DNS failures and ended on an ERROR_MESSAGE. This is a transport
failure, not a model failure. The attempt was prompted no-web/read-only/fresh but was
**not OS-airgapped**; no web/search tool call was observed. The ag.py wrapper returned
early on interim text, but the hub status was checked directly as RUNNING and the same
conversation was continued; no second blind was started. Full details:
`authoring/ANTIGRAVITY_V3_PRO_ATTEMPT.md`.

At 21:43 CST there was still no final JSON; the conversation later completed on 2026-12-30 (see §5).

## 5. FINAL RESULT — Gemini pro via local Antigravity hub, completed 2026-12-30 07:02:06 CST

**Valid final five-pair JSON received. Per-pair accuracy 1/5 = 20%; all-five reward = 0.**

- Same conversation `c1efa604-70fa-4920-990c-4ed23916f986`, started 2026-12-29 20:58:23 CST on the
  query-only V3 kit (300 eggs, 1416 JPEGs, five 30-egg cohorts, no labels/reference set). `-m pro` was
  requested; final step metadata: `modelName`/`planModel` = `MODEL_PLACEHOLDER_M562`,
  `apiProvider: API_PROVIDER_GOOGLE_GEMINI`. Final answer at trajectory step **150**; status IDLE.
- After the 2026-12-29 21:12 Google API transport abort (127 steps, interim text only), the **same**
  conversation was resumed on 2026-12-30 at 06:59 CST with a network-recovery continuation (continue existing
  analysis, same local-only constraints, finish required JSON; no labels, answer hints or new data). It ran 12
  more steps incl. a paired HH19→HH25 developmental trajectory check and returned the answer. This is a
  continuation of the original blind run, not a second independent sample. `ag.py` returned early on interim
  planner text; the answer was collected from the trajectory API.
- Verbatim answer: `{"female_cohort":{"pair_1":"B","pair_2":"B","pair_3":"B","pair_4":"B","pair_5":"B"}}`.
  Private GT `tests/gt.json` = B,A,A,A,A. Pair 1 correct; pairs 2–5 wrong → **1/5 pairs correct, reward 0**.
- **Execution mode:** instructed no web / local kit only; **not OS-airgapped**; no web/search tool call observed.
  The kit has no labels and private GT was never in the solver directory.
- Files copied to `authoring/final_v3_blind_20261230/`: `BLIND_V3_RESULT.md`, `blind_v3_answer_20261230.json`
  (sha256 `894fbf23fa4e772d9a7106c3cdcf4ab6e44fc4435a2016518c530d1e5331900f`),
  `blind_v3_result_20261230.json`, `antigravity_v3_pro_final_trajectory_20261230_0702.json` (sha256
  `a17aae9b2c23db2a0950fc0c28d5d2dc9803e5e3f22207c1fcc1262b962e9ad6` (original; privacy-redacted copy, pass 1: `322ca14daff66d724f992f1a31f5d89b892399c166b0d4866f365b215d241686`; pass 2 (local-path redaction, current copy in repo): `a64a02e3eb3a4706b7e9f08c20f54feabe6a0de206d0b9ea888a4d407c59ca75`; see `REDACTIONS.md`)), resume logs.
- **Interpretation:** a mainstream Gemini pro agent with local code access produced a valid final answer and
  failed the query-only version of the item. It does not prove unlearnability. The full-task runs in §6 show
  that a frontier coding agent *with* the labelled references can pass.

## 6. Full-task runs with all 951 labelled references, 2026-12-30 13:33 EST (siai-0)

Fresh, byte-identical copies of the full task (`instruction.md`, `reference/` with labels, `query/`), local
code execution, an identical prompt for both agents, no web, and no GT, cache or earlier outputs on the host.

| model | harness | answer | per pair | reward |
|---|---|---|---|---|
| **GPT-6-Astra** (xhigh) | Codex CLI 0.172.0, `workspace-write` sandbox (network off by default) | `B,A,A,A,A` | **5/5** | **1** |
| **Claude Opus 5.5** | Claude Code `claude -p`, no web tools, `pip` allowed | `A,A,B,A,A` | **3/5** | 0 |

- GPT-6-Astra's own CNNs were at chance. It passed with engineered vessel/texture features, linear-kernel
  ridge on the labels, and joint 32-way cohort decoding, selected on simulated held-out cohorts. Its own
  estimate of all-five success was 0.60, and 48/108 of its grid configurations reproduce the answer.
- Claude Opus 5.5 reported a from-scratch CNN at AUC 0.50 and hand-crafted features at ≤0.54, and answered
  with low confidence.
- A remote Antigravity full-task attempt crashed with no answer (infrastructure; not counted).
- Full transcripts, scripts, hashes and the sensitivity analysis: `full_task_20261231/README.md`.

**Overall self-evaluation record on the final item: 1 pass (GPT-6-Astra, full task), 2 failures (Claude Opus
5.5 full task 3/5; Gemini query-only 1/5).**
