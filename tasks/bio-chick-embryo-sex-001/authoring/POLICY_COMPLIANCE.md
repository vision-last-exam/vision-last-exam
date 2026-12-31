# Policy compliance — bio-chick-embryo-sex-001

**Current version: 2026-12-31.** Checked against `docs/TASK_DESIGN.md`, `docs/CONTRIBUTING.md` and
`.agents/skills/vle-review-pr/references/prescreen_rubric.md` at VLE main
`4bdf83b997ac2f07816acea11ae6242510161c59`. Earlier versions were checked at `f562e0b` (2026-12-29, copies
in `POLICY_SOURCES/`) and `81a6630` (2026-12-28). This version adds the two full-task frontier runs
(`full_task_20261231/`).

## What changed since the 2026-12-29 version

1. **New evidence: a frontier agent passed the full task.** GPT-6-Astra (Codex CLI, code execution, full
   951-label environment) answered `B,A,A,A,A`: 5/5, reward 1. Claude Opus 5.5 on the same setup scored 3/5,
   reward 0. Gemini (query-only kit) scored 1/5, reward 0. The record is now **1 pass and 2 failures**.
   The earlier statements "no full-environment frontier evaluation is claimed" and "a mainstream frontier
   model failed" are no longer the full picture. They have been replaced throughout.
2. **How it passed.** The passing method used engineered vessel/texture summary features, linear-kernel
   ridge regression on the supplied labels, joint decoding of the 32 cohort assignments, and model selection
   on held-out cohorts simulated from the reference set. It did not use a CNN; its own CNNs were at chance. 48
   of the agent's 108 grid configurations reproduce the answer, and it estimated 0.60 all-five success itself
   (`full_task_20261231/README.md`).
3. **Policy text changed between `f562e0b` and `4bdf83b`.** The relevant additions:
   - §2.1 now requires **both** anchors: (1) a superhuman visual/physical bottleneck **and** (2) genuine
     frontier difficulty. Frontier failure alone is not enough.
   - §2.1 #2 extends to classification/detection/segmentation wrappers. The ≥75% per-item and `p^N`
     conditions are unchanged.
   - §2.1 #4 now names "independent batch stacking / public-benchmark train/test collages".
   - §2.2 now requires the self-evaluation to run in an **airgapped agent harness with code execution**.
   - New §2.3 covers clean outputs: no "99/100" stacking at ≥90% per item, lean schemas.
   - The prescreen rubric grew from 13 to 18 gates. Gate 18 `public_dataset_collage_or_reverse_filtering`
     and Gate 15 `near_saturated_independent_stacking` are new and can auto-close. Gate 6 was reworded
     (example: RF/KNN on 407 in-slide anchors), and the dual-anchor rule names "supervised tabular ML on
     hundreds of in-slide training anchors" as not acceptable.

## Clause-by-clause (latest main)

| rule | this task | assessment |
|---|---|---|
| §2.1 dual anchor (1): superhuman visual bottleneck | Sex is not visually apparent to trained humans in day-3/4 LSCI vascular images. Per-egg decoding is weak even for trained models (AUC ≈.65) | arguable yes; reviewer judgement |
| §2.1 dual anchor (2): genuine frontier difficulty | 1 of 3 frontier runs passed (GPT-6-Astra 5/5); Claude Opus 5.5 3/5; Gemini 1/5. The passing agent estimated its own all-five success at 0.60 | **partial**: hard but not unsolved |
| §2.1 #2 static classification wrapper | per-item frontier accuracy on single eggs 6/16 = 37.5% (<75%); answer is 5 cohort decisions, not N independent labels | literal exclusion **not met**. The parenthetical ("both traditional ML and frontier models genuinely struggle") is now only **partly** true: both struggle per egg, but a frontier agent passed using traditional ML |
| §2.1 #4 public train/test collage | 951 labelled reference eggs + 300 query eggs from one public Zenodo dataset | **resembles the named pattern**; reviewer judgement |
| §2.1 #5 generic classical CV / tabular ML | GPT-6-Astra passed with summary features + ridge + joint cohort decoding | **main risk**; see Gate 6 |
| §2.2 self-evaluation in an airgapped code-enabled harness, per-item X/N | Codex CLI (`workspace-write` sandbox, network off by default) and Claude Code (no web tools; `pip` allowed), both with code execution, full task. Gemini Antigravity with code, query-only. X/5 reported for all three | **met**, with network isolation described exactly (neither is a hardware airgap) |
| §2.2 "high-quality passes still welcome with a brief rationale" | rationale given in PR body | applies |
| §2.3 clean outputs | 5 A/B fields; per-item ≈60%, not ≥90%; no free text | **met** |
| §4.2 random baseline <5% | 1/32 = 3.1% | **met** |

## Prescreen gates that could fire (latest rubric)

- **Gate 6 `tabular_ml_anchor_solvable` (can auto-close).** Its trigger is concrete evidence in `authoring/`
  that a standard supervised tabular model (the list includes Ridge) trained on provided anchors or local
  summary features solves the task end-to-end to reward 1 **across broad, untuned parameters**.
  `full_task_20261231/` is evidence of a Ridge-on-summary-features pipeline reaching reward 1. Our reading is
  that the "broad, untuned" condition is not met. The pass needs a non-standard joint cohort decoder on top of
  the ridge scores. Only 48/108 grid configurations pass, mostly failing on pair_1. The agent's own held-out
  estimate was 0.60 all-five. A per-egg ridge/logistic classifier with independent cohort averaging gave
  per-egg AUC ≤.57 in both agents' runs. **But this is the most likely reason for an automated reject.** We
  disclose the evidence rather than omit it, and accept that a reviewer may decide the other way.
- **Gate 18 `public_dataset_collage_or_reverse_filtering` (can auto-close).**
  - (a) Collage: reference and query come from the same public dataset. Unlike the cited Kuzushiji example,
    the items are real biological specimens shown as recorded, not re-stitched into an artificial format.
    The cohort structure is a statistical design, not a disguise. Reviewer judgement.
  - (b) Reverse filtering: the frozen query draw (draw 2 of five balanced random draws) was **chosen because
    it had the highest exploratory reference P(all5)** (.956). This was disclosed at the time in
    `PREREG_FULL_V3.md`. No eggs or cohorts were pruned; the pairs come from a fixed pre-registered seed.
    It is a draw-level selection, not the per-sample pruning described in the gate, but we name it so a
    reviewer can weigh it.
- **Gate 8 `saturated_frontier_eval` (bounce-only).** Not met: not every frontier trial passed (2 of 3 failed).
- **Gate 9 `saturated_static_classification_wrapper` (can auto-close).** Not met: no ≥75% per-item figure
  exists (single-egg 6/16).
- **Gate 15 `near_saturated_independent_stacking` (can auto-close).** Not met: N = 5 cohort decisions (<15),
  and per-item accuracy is not ≥90%.
- **Gate 5 `missing_frontier_self_eval_or_disclosure` (bounce-only).** Met: three code-enabled agent runs,
  with model, harness, network status and X/5 reported.
- **Gate 7 `classical_cv_or_screening_concern` (bounce-only).** Possible. The passing pipeline is classical
  feature engineering plus statistics, and the draw-level selection above could be read as screening.
- **Gate 10 `routine_static_or_disallowed_pattern` (bounce-only).** Possible under §2.1 #4.

## Residual risks

1. **Gate 6 / §2.1 #5.** A mainstream coding agent solved the task by supervised learning on the supplied
   labels with engineered features. This is the biggest risk, and it is higher than in the 2026-12-29
   assessment.
2. **Dual-anchor (2).** One frontier pass means difficulty is shown as "hard, not unsolved". Under the
   current text, a pass is allowed with a rationale. Reviewers will weigh it.
3. **Gate 18 / §2.1 #4.** Labelled train/test from one public dataset, plus the disclosed choice of draw 2 by
   reference P(all5).
4. **"Hard fine-grained" parenthetical.** It is for human review only; there is no safe harbour, and no
   maintainer pre-approval has been sought or given.
5. **Public labels.** The source labels are public on Zenodo. An agent with web access could try to match
   the resized images to the originals. Evaluation is expected to run with `web_search = 0`.

## Position taken in the PR

We describe the task as an agentic, weak-signal statistical decoding task: two views, two stages,
cohort-level aggregation. We do not describe it as a frontier-failure item or as pure visual perception. The
PR body reports the GPT-6-Astra pass first, explains how it was obtained, gives the sensitivity analysis, and
raises the Gate 6 / Gate 18 risks itself. If maintainers read §2.1 #5 as excluding tasks solvable by
supervised learning on supplied labels, we will withdraw.
