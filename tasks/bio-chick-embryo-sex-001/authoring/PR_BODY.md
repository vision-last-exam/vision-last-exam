## Summary

Cohort-level sexing of early chick embryos from released laser-speckle-contrast (LSCI) blood-flow images. In each of five pairs, one 30-egg cohort is entirely female and the other entirely male; the solver must name the female cohort in all five pairs. A labelled reference set of 951 eggs from the same release is provided.

- **Type:** [x] New Task (`1 PR = 1 Task`)  /  [ ] Task Fix (`task-fix`, batched by defect class)  /  [ ] Infra / Docs
- **Task ID(s):** `bio-chick-embryo-sex-001`
- **Authors (submission order):** 1. **Henry H. Shen**, Stevens Institute of Technology (`hshen14@stevens.edu`; submitting author and contact); 2. **Simon Mahler**, Stevens Institute of Technology (`smahler@stevens.edu`; co-author, dataset creator and data provider). No other authors. Confirmed by the submitting author on 2026-12-31 (`authoring/AUTHORSHIP.md`).
- **Domain / Capability & Novelty (New Tasks):** `D03 Life Sciences & Agri-Food` / `III. Super-Decoding`. The hidden variable is embryo sex, which is not visible to a human in day-3/day-4 vascular LSCI. The per-egg signal is weak (supervised per-egg AUC ≈.65), so the item is posed at cohort level: weak evidence from 30 eggs × 2 views × 2 developmental stages has to be combined into five exact A/B decisions. No existing VLE task uses chick embryos, LSCI vascular imaging or this cohort-aggregation design. Re-checked on 2026-12-30 against main `4bdf83b`: 122 frozen v0.1 tasks, 8 `bio-*`. Open and closed PRs searched for `chick`, `sexing`, `LSCI` gave no match. `embryo` matched only unrelated tasks (#554 3D live-cell cavitation, #449 embryo viability, #386 IVF blastocyst).
- **HF Asset PR (only if media > 30 MiB via `scripts/stage_large_assets.py`):** `N/A` — `environment/assets/` is 19.16 MiB of JPEGs in Git.

### Solvability, Ground Truth Provenance & Frontier Self-Evaluation (New Tasks — skip for Fix / Infra PRs)

- **Solvability Reason:** The signal is the vascular blood-flow pattern in two 256×256 LSCI views per egg (`heart` crop and heart-centred `wide` field), at HH19 and, where available, HH25. The 951 labelled reference eggs expose the same release's sex labels. Our reference solver is a torchvision GoogLeNet initialised from ImageNet weights and fine-tuned on the reference labels (two views × two seeds, both stages). It gives per-egg AUC .625–.680 across five frozen draws (mean .647; accuracy ≈60%). Averaging 30 same-sex eggs per cohort turns this into a reliable cohort decision: simulated P(all five pairs correct) = [.920, .948, .969, .969, .770] over 20,000 fixed-seed random cohort assignments per draw. On the frozen item the reference picks the correct female cohort in 5/5 pairs, with margins .29–.45. HH19-only data reaches the ≥.90 bar in only 2/5 draws, versus 4/5 with both stages. Random guessing passes with probability 1/32 = 3.1%. Details: `authoring/REFERENCE_EVIDENCE.md`, `authoring/PREREG_FULL_V3.md`, `authoring/SHORTCUT_AUDIT.md`.
- **Ground Truth Provenance:** Objective biological labels from the released Mahler et al. dataset. Embryos were incubated to day 11 and dissected; sex was assigned by gonad inspection and by PCR of brain tissue for the female-specific W chromosome (Caltech OLAR/IACUC-approved work). Data: Zenodo 10.5281/zenodo.20316359 v1, CC-BY-4.0. Article: Mahler S, Arora A, Readhead C, Yin S, Hari SN, Wang E, et al., *PLoS One* 21(6): e0323847 (2026), DOI 10.1371/journal.pone.0323847, CC-BY-4.0. Attribution and the list of changes are in `NOTICE` and `authoring/PROVENANCE.md`.
- **Frontier Model Self-Evaluation:** three completed runs: **1 pass, 2 failures**. Per pair, X/5 correct:

  | model | harness / code execution | data given | airgap | answer | per pair | reward |
  |---|---|---|---|---|---|---|
  | **GPT-6-Astra** (xhigh) | OpenAI Codex CLI 0.172.0 `codex exec`, `workspace-write` sandbox, code execution on | full task (951 labelled refs + 300 query) | sandbox network off by default, no network command in log; not a hardware airgap | `B,A,A,A,A` | **5/5** | **1** |
  | **Claude Opus 5.5** | Claude Code `claude -p`, Bash/Python allowed | full task | no web tools granted; `pip` allowed; not OS-isolated | `A,A,B,A,A` | **3/5** (pairs 1, 3 wrong) | 0 |
  | **Gemini (pro)** | Google Antigravity agent, local code execution | query-only kit (300 eggs, no labels) | instructed no-web, no web call observed; not OS-isolated | `B,B,B,B,B` | **1/5** (pairs 2–5 wrong) | 0 |

  The two full-task runs (2026-12-30 13:33 EST) used separate fresh copies of the task. `reference/`, `query/` and `instruction.md` were byte-identical to this PR, and both got the same prompt (local code allowed, use the labels freely, no web, no other directories). No ground truth, cache or earlier output was on the host at run time. Transcripts, prompts, answers, the agent-written scripts and hashes are in `authoring/full_task_20261231/`. The Gemini run is in `authoring/final_v3_blind_20261230/`. Earlier diagnostic single-egg probes (8 labelled exemplars + 16 queries) gave 6/16 per model (Claude Opus 5.6, GPT-6.3 Astra, Opus 5.5) and 6–8/16 (gpt-6-astra); our CNN scored 10/16 on the same items (`authoring/FRONTIER_BLINDS.md`).

  **Why we still submit after a pass.** GPT-6-Astra did not solve the task by looking at the images. Its own CNNs stayed at chance (per-egg AUC ≈.47). It extracted multi-scale vessel/texture statistics for each stage × view and fit linear-kernel ridge regression on the 951 labels. It then decoded all 32 A/B assignments jointly with a residual-covariance term that uses the all-female/all-male cohort guarantee. Finally it picked and ensembled configurations by simulating held-out cohorts from the reference set; its own estimate of all-five success was 0.60. Across its 108 saved grid configurations, 48 (44%) reproduce the correct answer, and most misses are on pair_1 (`authoring/full_task_20261231/analysis/`). Claude Opus 5.5 tried similar features with a less careful decoder and failed. So this task does not show frontier failure: one strong coding agent passes and one does not. What it measures is whether an agent can find a weak, two-view, two-stage biological signal and aggregate it with sound statistics. No human can do that by eye. `TASK_DESIGN.md §2.2` welcomes passes that come with a rationale, and we leave the judgement to reviewers. Policy risks are set out below rather than argued away.

## What the solver receives

`/workspace/reference/`: 951 labelled reference eggs (`labels.csv`: `egg_id,sex`) with their LSCI JPEGs. `/workspace/query/`: 300 unlabelled eggs in five pairs of 30-egg cohorts (`pair_1/A`, `pair_1/B`, …). Each pair has one all-female and one all-male cohort. Egg identifiers are anonymized; no original Egg ID, grade, realization ID, file timestamp or ZIP name is exposed. `instruction.md` gives only the data layout, the cohort guarantee, the exact answer schema and the scoring rule.

## Verification and anti-cheat

- `tests/evaluate.py` is offline, deterministic and strict about JSON: duplicate keys rejected, no NaN, 8 KiB cap, regular file only. The top-level key must be exactly `female_cohort`, holding exactly `pair_1`…`pair_5`, each `"A"` or `"B"`. Reward is 1 iff all five match `tests/gt.json`. Missing, empty, malformed, extra-key or wrong-type answers exit 0 with reward 0. Tested: oracle = 1; nop, all-A, one-wrong, lowercase, duplicate/extra/missing key and boolean all = 0 (`authoring/edge_case_test.txt`).
- Random-guess pass probability is 1/32 = 3.1%. All-A fails on pair_1.
- Only `tests/gt.json` and `authoring/private_mapping.json` contain the answers or original egg ids; neither is in `environment/`. `labels.csv` labels only the disjoint reference eggs. Images carry no EXIF or text metadata.
- Shortcut audit (20,000 simulations per draw) covered raw image statistics, 8-bit image statistics and file size, and the non-exposed metadata (Egg ID, grade, Real_ID, low-quality flag). Each gives P(all5) ≤ .0015 with per-egg AUC ≈.47–.52 (`authoring/SHORTCUT_AUDIT.md`). That audit covered single simple statistics. The GPT-6-Astra run shows that a richer engineered-feature model combined with joint cohort decoding *can* reach the item.
- Known limitation: the source labels are public on Zenodo. An agent with web access could try to match the resized query images to the original release. Egg IDs are anonymized, and the evaluation is meant to run with `web_search = 0`.

## Policy position under current `docs/TASK_DESIGN.md` (main `4bdf83b`)

We do not claim automatic eligibility. Our reading:

- **§2.1 #2 (static classification wrappers).** The literal exclusion needs per-item frontier accuracy ≥75% *and* failure mainly from all-N stacking. Per-item frontier accuracy on single eggs is 6/16 (37.5%). The answer is five cohort decisions, not N independent per-image labels. So the clause does not apply as written. Its parenthetical (hard fine-grained cases where *both* traditional ML and frontier models struggle) is now only partly true. Both models struggle per egg, but one frontier agent passed the item using a traditional feature + ridge pipeline.
- **§2.1 #5 / prescreen Gate 6 `tabular_ml_anchor_solvable`.** This is the main risk, and we flag it ourselves. `authoring/full_task_20261231/` shows a Ridge model on local summary features, plus a joint cohort decoder, reaching reward 1. Our view is that this is not "across broad, untuned parameters": 48/108 configurations pass, the agent estimated 60% all-five success, and the cohort decoder is essential. A reviewer may still reasonably call it a tabular-ML-solvable task.
- **Gate 18 `public_dataset_collage_or_reverse_filtering` / dual-anchor rule.** Reference and query eggs come from one public dataset, and the solver gets hundreds of labelled anchors. This is the shape this gate describes. On selection: the 300 query eggs are one of five earlier balanced random draws. We pre-registered **draw 2** as the item *because* it had the highest exploratory reference P(all5) (.956) of the five (`authoring/PREREG_FULL_V3.md`). That is a draw-level choice informed by our reference solver, and a reviewer may count it as selection. Individual eggs or cohorts were not pruned: the five 30-vs-30 pairs inside draw 2 come from a fixed pre-registered RNG seed (20261228), and the item was frozen before any frontier run. On the full-data ensemble, draw 2 ties for best of five (P(all5) = .969). Our argument for the superhuman-vision anchor is that sex is not visible to a trained human in these images at all.
- **§2.3 (clean outputs).** The schema has 5 A/B fields. No `p^N` stacking of near-solved items: per-item accuracy is ≈60%, not ≥90%.

If maintainers read §2.1 #5 as excluding any task solvable by supervised learning on supplied labels, this task does not fit and we will withdraw it without argument.

## Files

```
tasks/bio-chick-embryo-sex-001/
├── task.toml, instruction.md, NOTICE
├── environment/{Dockerfile,assets/}      # 19.16 MiB: 5,546 JPEGs + reference/labels.csv
├── solution/solve.sh                     # oracle -> 1
├── tests/{test.sh,evaluate.py,gt.json}
└── authoring/                            # provenance, reference solver code/scores, shortcut audit,
    ├── full_task_20261231/               #   full-task GPT-6-Astra / Claude Opus 5.5 runs
    ├── final_v3_blind_20261230/          #   query-only Gemini run
    ├── REDACTIONS.md                     #   privacy redaction of local permission allowlists in raw Antigravity dumps
    └── ...                               #   policy analysis, pre-registration, earlier probes
```

## Checklist

- [x] *(Task PRs)* `python3 scripts/validate_tasks.py tasks/bio-chick-embryo-sex-001` passes with `0 errors`. Re-run 2026-12-30 on main `4bdf83b`: `Validation PASSED (1 task(s) checked, 0 warning(s), v0.1 registry=122 frozen tasks)`.
- [x] *(Task PRs)* `harbor run -p tasks/bio-chick-embryo-sex-001 --agent oracle` (`= 1.0`) and `--agent nop` (`= 0.0`) pass. Harbor 0.31.0, re-run 2026-12-30 on main `4bdf83b`: oracle mean 1.000, nop mean 0.000 (1 trial each, 0 exceptions).
- [x] *(Task PRs)* All tolerances, units, and schema rules in `tests/evaluate.py` are stated in `instruction.md` (no leaked GT values in examples), and invalid JSON exits `0` with `reward = 0`. `scripts/check_verifier_robustness.py` on main `4bdf83b`: all 10 probes pass (empty, malformed, null/wrong root, NaN/±Inf, duplicate and nested-duplicate keys, unpaired surrogate).
- [x] *(Task PRs)* Media is uncompressed, `<= 30 MiB` total in Git, stripped of URLs/IDs/GPS/EXIF; no audio (`audio_removed = true`), `strict_zero_face`.
- [x] *(New Tasks)* Meets [docs/TASK_DESIGN.md](https://github.com/vision-last-exam/vision-last-exam/blob/main/docs/TASK_DESIGN.md): no near-duplicate, random-guess chance 3.1% (< 5%), `Solvability Reason`, self-evaluation on 3 mainstream frontier models (1 pass, 2 fail; disclosed above), no vendor-written work or undisclosed COI. The §2.1 #5 / Gate 6 risk is disclosed above for human review.
- [x] **"Allow edits by maintainers"** is checked on this PR.
- [x] **AI usage disclosure** (tools/models used and what the human verified): AI coding agents helped with task design, reference-model experiments and drafting. Claude Code ran the 2026-12-27 feasibility round, a DeepSeek coding agent and local shell assistance built the 2026-12-28/29 packet, and Claude Opus 5.5 (Claude Code) did this final evidence integration and rebase. The frontier self-evaluations above are separate, independent agent runs. Dataset licence, authorship, reference scores, and validator/Harbor outputs were checked by the human submitter, who submits and owns this PR. Final human sign-off on author order, AI-use disclosure and submission: Henry H. Shen, 2026-12-31. No vendor-written task or benchmark material; no undisclosed conflict of interest.

**Citation for the data whenever used:** Mahler S, Arora A, Readhead C, Yin S, Hari SN, Wang E, et al. *Detection of non-invasive sexing of early chick embryos in intact eggs using laser speckle contrast imaging and deep neural networks.* PLoS One 21(6): e0323847 (2026). DOI 10.1371/journal.pone.0323847; dataset Zenodo DOI 10.5281/zenodo.20316359 (CC-BY-4.0). Data courtesy of the Caltech BioPhotonics Lab.

## Reproduce

- Assets: `authoring/code/dgx_fetch_all.py` (Zenodo range reads), then `dgx_build_prep.py`, then `dgx_build_assets.py`. `dgx_audit_assets.py` audits the output.
- Reference scores: `authoring/code/dgx_full_ensemble.py`, `dgx_eval_full.py`. Outputs are in `authoring/out_full/`, `authoring/ensemble_eval.json` and `authoring/v3_bothday_official.json`.
- Frontier-run sensitivity: `python3 authoring/full_task_20261231/analysis/grid_pass.py authoring/full_task_20261231/analysis/query_transductive_*.json`.
