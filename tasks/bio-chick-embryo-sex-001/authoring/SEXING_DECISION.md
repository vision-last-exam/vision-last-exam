# SEXING DECISION — bio-chick-embryo-sex-001

## 0. 2026-12-31 update: full-task frontier runs, sign-off, submission

**This section supersedes conflicting statements in §1–§4 below, which are kept as the 2026-12-29 record.**

- **Full-task self-evaluation (siai-0, 2026-12-30 13:33 EST).** Each agent got a fresh, byte-identical copy of
  the full task (951 labelled refs + 300 query), code execution, no web, and no GT, cache or earlier outputs on
  the host. Evidence: `full_task_20261231/`.
  - **GPT-6-Astra** (Codex CLI, xhigh, `workspace-write` sandbox): `B,A,A,A,A`, **5/5, reward 1**.
  - **Claude Opus 5.5** (Claude Code): `A,A,B,A,A`, **3/5, reward 0** (pair_1 and pair_3 wrong).
  - The earlier **Gemini** query-only run remains **1/5, reward 0**. A later remote Antigravity full-task
    attempt crashed with no answer; it is infrastructure and not counted.
- **How the pass happened.** Engineered vessel/texture summary features, linear-kernel ridge on the labels,
  then joint decoding of the 32 cohort assignments, with selection on simulated held-out cohorts. The agent's
  CNNs were at chance. 48 of its 108 grid configurations give the correct answer; the agent estimated 0.60
  all-five success.
- **Consequences for §1 below.**
  - "Frontier model failed" is no longer a basis for submission and is not claimed.
  - "Hand-crafted/tabular features fail (AUC ≤.54)" is true **per egg** only. With cohort-level joint
    decoding, a feature + ridge pipeline reached reward 1.
  - "Gate 6 not triggered" is **withdrawn**. Gate 6 is now the main risk and could auto-close the PR.
  - Latest main `4bdf83b` also adds the dual-anchor rule, §2.1 #4 "public-benchmark train/test collages", and
    prescreen Gate 18. The disclosed choice of draw 2 by highest exploratory reference P(all5) is relevant to
    Gate 18 (b).
  - Full analysis: `POLICY_COMPLIANCE.md` (2026-12-31 version).
- **Why still submit.** `TASK_DESIGN.md §2.2` welcomes passes with a rationale. The task is a hard, weak-signal,
  two-view, two-stage statistical decoding problem that humans cannot do by eye. One of two strong coding agents
  with the full environment solved it, with low self-estimated reliability. We submit it for human review as
  that kind of task, not as a frontier-failure item.
- **Human sign-off (2026-12-31).** Henry H. Shen approved submission and confirmed:
  - author order 1. Henry H. Shen, 2. Simon Mahler, with no additional authors;
  - "Allow edits by maintainers" checked;
  - the AI-use disclosure and human-ownership statement;
  - authorization to add these materials and open the PR.

  This is recorded from his direct written approval; no separate signed document exists.
- **Validation on latest main `4bdf83b` (2026-12-30 EST).** Validator PASSED; Harbor 0.31.0 oracle 1.000 / nop
  0.000; verifier robustness all 10 probes pass. Task assets, labels, GT, tests, solution, `instruction.md`
  and `task.toml` are unchanged from commit `ba4614e`; only `authoring/` docs and evidence were added or edited.

---

# 2026-12-29 response to updated VLE TASK_DESIGN (historical)

**Task:** `bio-chick-embryo-sex-001` (prior local packet 2026-12-28; branch `task/bio-chick-embryo-sex-001`,
baseline commit `e1e5cf32dae719922775cc5b6d729047a4d01ec2`, main at that time `81a6630`).
**Updated packet (2026-12-29): branch `task/bio-chick-embryo-sex-001` with local commit recorded in
`PR_READY/packet/COMMIT_HASH.txt`, under `PR_READY/` (standalone replay after adding Simon Mahler as
second author; task assets unchanged).**
**New context:** VLE main `f562e0b00e572a00b4fc67d43f6fb105f665f6bc` (2026-12-29); PR #305 CoastCam closed by
maintainer citing updated `docs/TASK_DESIGN.md §2.1 #2`.

## 1. Policy verdict (early)

**Not literally excluded by §2.1 #2, but residual policy risk is moderate-to-high.**

The updated §2.1 #2 excludes:

> "standard static-image classification wrappers that sample N independent still photos (zero-shot or with
> labeled reference anchors) from public classification datasets (species/birds, plant leaf disease, pollen,
> microfossils, histopathology, OCT, endoscopy benign/malignant, cell fluorescence/protein localization,
> sea-state grading) where per-item frontier accuracy is already high (`>=75%`) and `reward = 0` stems
> primarily from all-N exact-match stacking (`p^N`) without a genuine cross-image geometric, 3D, or physical
> bottleneck. (Hard fine-grained CV/microscopy tasks where both traditional ML and frontier models genuinely
> struggle remain eligible for human review.)"

Clause-by-clause: **(a)** public still-image dataset, two views, optional labeled anchors — partly fits;
**(b)** per-item frontier accuracy ≥75% — **not met** (diagnostic single-egg blind probe: Claude Opus 5.6
xhigh 6/16, GPT-6.3 Astra xhigh 6/16 = 37.5%, chance); **(c)** reward=0 from all-N exact-match stacking —
**not met**: the scored answer is 5 cohort-pair A/B decisions, random 1/32=3.125%; there is no all-N per-image
answer sheet. Our supervised reference succeeds at reward=1 via cohort averaging, while per-item accuracy is
only ~60%. The exception for hard fine-grained CV where traditional ML and frontier models genuinely struggle
fits its evidence profile — but eligibility is explicitly for human review, not automatic.

**Where it is fragile:**
- §2.1 #5 rejects tasks "solvable end-to-end ... by generic classical CV or tabular ML pipelines ... without
  genuine visual or physical understanding". Our reference is a standard torchvision GoogLeNet
  **initialised from ImageNet weights and fine-tuned on supplied labels** with standard optimiser/augmentation. A reviewer may judge that generic supervised ML on
  labelled anchors solves it; that is a judgement call we cannot settle. Mitigants: hand-crafted/tabular
  features fail (AUC ≤.54); metadata chance; both-day two-view multi-seed training is required (HH19-only V3
  2/5 vs both-day 4/5); the per-item signal is weak even for the trained model.
- New §2.2 requires a mainstream frontier self-evaluation with per-item breakdown. **This is now satisfied on
  the final V3 cohort item:** Google Gemini pro via the local Antigravity hub returned a valid five-pair answer
  on the query-only kit at 2026-12-30 07:02:06 CST and scored **1/5 pairs correct, reward 0** (details §3).
  *[Superseded 2026-12-31, see §0: full-task agentic runs now exist. GPT-6-Astra passed 5/5 without a CNN,
  using features + ridge + joint cohort decoding; Claude Opus 5.5 scored 3/5.]* At the time the completed
  blind was query-only (no labelled reference set). A model success would not by itself mean the task is invalid, but reviewers may see it as
  supervised-ML rather than superhuman visual intelligence.
- **No maintainer pre-approval; no promise the parenthetical exception will be applied.** The earlier claim
  "V3 PASS" is our pre-registered internal evidence rule, *not* VLE acceptance.

**New f562 prescreen rubric (§ gates):** no high-confidence auto-reject gate is supported by our evidence:
Gate 6 requires a standard *tabular* ML solution (ours at the time: hand/tabular AUC ≤.541, CNN needed;
*superseded 2026-12-31: the GPT-6-Astra full-task pass used ridge on summary features, see §0*); Gate 9 requires
per-item frontier ≥75% (ours: single-egg diagnostic 6/16=37.5%; final V3 cohort 1/5=20% pairs). The new
§2.2 frontier self-evaluation is now present, so Gate 5 should be satisfied. Remaining exposure is bounce-only
Gate 10 (`routine_static_or_disallowed_pattern`) and human policy judgement on supervised decoding. Full clause
read in `POLICY_COMPLIANCE.md`.

**Recommended stance to Henry:** submit/PR only after sign-off, with an honest description as an **agentic
fine-grained supervised-decoding task on a weak vascular phenotype**, not as a "hard visual perception" or
"frontier failure" item. Include the §2.1 #2/#5 analysis and per-item disclosure. If a strict
"no standard supervised classification" bar is intended, this task is at risk; be ready to withdraw rather
than argue the slogan.

## 2. Changes made for the 2026-12-29 review

- Added `POLICY_COMPLIANCE.md`, this decision, and a policy/per-item-disclosure section to `PR_BODY.md`.
- Corrected wording where needed: no "near-information-free". The final-task blind was completed on 2026-12-30
  (Gemini pro, 1/5 pairs, reward 0); per-item numbers are 1/5 for the final V3 cohort item and 6/16 for the
  earlier diagnostic single-egg probe.
- No change to task assets, labels, GT, evaluator, task.toml, Dockerfile or reference scores; the prior packet's
  evidence and commits remain valid. Validator + Harbor rechecked after docs changes (see `VALIDATION_20261229.md`).
- Created new working folder `artifacts/vle_response_20261229/sexing/`; prior `artifacts/sexing_vle_sprint/`
  untouched as baseline. Updated packet copy is under `PR_READY/` (same commit/branch with docs amended).
- Completed the final V3 blind with a mainstream frontier model through the local Antigravity/Gemini hub (below).

## 3. Final-V3 flagship blind — COMPLETED: Gemini pro, 1/5 pairs, reward 0

**Valid final answer received 2026-12-30 07:02:06 CST** in the same fresh blind conversation
`c1efa604-70fa-4920-990c-4ed23916f986`, via the local Google Antigravity hub (`hub_55202.json`), pro
alias requested with `-m pro`. Trajectory step metadata: `modelName`/`planModel` =
`MODEL_PLACEHOLDER_M562`, `apiProvider: API_PROVIDER_GOOGLE_GEMINI`. The final planner-response was step
150. The model was given the query-only V3 blind kit (300 eggs, 1416 JPEGs, five 30-egg pairs, no labels and
no labelled reference set; kit prompt sha256 `40364379…aa1b`; initial instruction sha256
`94715b8d…c54626`). It could read local files and run local code.

Verbatim answer:

```json
{"female_cohort":{"pair_1":"B","pair_2":"B","pair_3":"B","pair_4":"B","pair_5":"B"}}
```

Private GT `tests/gt.json` = `B,A,A,A,A`. Per pair: pair_1 **correct** (B=B); pair_2 wrong (B vs A);
pair_3 wrong (B vs A); pair_4 wrong (B vs A); pair_5 wrong (B vs A). **Per-pair accuracy 1/5 = 20%;
reward = 0** under the all-five rule. This is a syntactically valid, complete, genuine model answer.

Provenance of the run: started 2026-12-29 20:58:23 CST; after 127 analysis steps the Google API transport
failed at ~21:12 (`wsarecv` connection aborted; subsequent OAuth/cloudcode timeouts) with only interim planner
text. On 2026-12-30 06:59 CST the **same conversation** was resumed with a network-recovery continuation
(continue existing analysis, same local-only constraints, finish required JSON; no labels, answer hints or new
data). It ran 12 more steps including a paired HH19→HH25 developmental trajectory check and returned the answer
at 07:02:06; trajectory went IDLE. This is a continuation of the original blind run, not a second independent
sample. Wrapper `ag.py` returned early on interim text; the answer was read from the trajectory API.

**Execution mode:** instructed to use only the local kit and **no web/internet**; execution was **not
OS-airgapped** (no sandbox network block). No web/search tool call was observed in the trajectory; the kit
contains no labels and private GT was never in the solver directory. Earlier failed attempts (local Codex
`gpt-6.3-astra` OAuth 403; Claude Code `no_credential`; first Antigravity hub start failure) are infrastructure
failures and are not counted as model failures. Evidence: `BLIND_V3_RESULT.md`,
`blind_v3_answer_20261230.json` (sha256 `894fbf23…900f`), `blind_v3_result_20261230.json`,
`antigravity_v3_pro_final_trajectory_20261230_0702.json` (original sha256 `a17aae9b…9ad6`; privacy-redacted copy `322ca14d…1686`, after the second path-redaction pass `a64a02e3…ca75`; see `REDACTIONS.md`), all copied to
`authoring/final_v3_blind_20261230/`; see `ANTIGRAVITY_V3_PRO_ATTEMPT.md`, `FRONTIER_BLINDS.md`.

## 4. Exact remaining blockers

1. **Human sign-off / consent**: submission-order authors are now recorded as **1. Henry H. Shen** and
   **2. Simon Mahler** (Stevens Institute of Technology; `smahler@stevens.edu`; dataset creator/data provider).
   His email was verified on the official Stevens lab contact page and Caltech Biophotonics Lab people page;
   the source PLOS One article lists his Stevens Biomedical Engineering affiliation. The paper citation is
   required whenever the data are used and is now included with authorship in `authoring/AUTHORSHIP.md`,
   PR body, NOTICE and packet README. *[Resolved 2026-12-31: Henry H. Shen confirmed author order, no
   additional authors, "Allow edits by maintainers", and submission; see §0.]*
2. **Policy risk under §2.1 #5 / spirit of #2** remains reviewer judgement, even though literal #2 criteria
   are not met. Do not overclaim.
3. No external PR/push/upload/email done as of 2026-12-29. *[2026-12-31: submission approved; PR branch
   prepared on main `4bdf83b`.]*

## Files
- `POLICY_COMPLIANCE.md` — full clause analysis.
- `evidence/TASK_DESIGN_main_f562.md`, `evidence/PR305_closed_excerpt.md` — sources.
- `blind_kit_v3/`, `blind_attempt_antigravity_prompt.txt(.sha256)`, `antigravity_blind_*`, `codex_auth_probe_*`.
- Completed final run: `BLIND_V3_RESULT.md`, `blind_v3_answer_20261230.json`,
  `blind_v3_result_20261230.json`, `antigravity_v3_pro_final_trajectory_20261230_0702.json`.
- `PR_READY/` — updated packet (same task; docs amended).
- baseline: `artifacts/sexing_vle_sprint/packet/` (2026-12-28).
