# Sexing → Vision's Last Exam (VLE): feasibility report (2026-12-27, siai-0)

## Verdict

**NO-GO for a chick-embryo *sexing* VLE task built on Mahler's released data. Do not build or submit a sexing packet.**
This is not a rights problem: the data are CC-BY-4.0 and the labels are objective PCR results. The problem is the information limit, measured under pre-registration.

- **Our trained model does beat the frontier LLMs, but not by enough for any VLE-compliant design.**
  - On the same 16 blind items, our reference CNN gets 10/16 (AUC 0.70). The LLMs get 6/16 or 8/16: Claude Opus 5.6 xhigh 6, GPT-6.3 Astra xhigh 6, Claude Opus 5.5 6 and 6, gpt-6-astra 6 and 8.
  - That LLM-vs-model gap is exactly what Henry asked about.
- **What our model can do inside a VLE sandbox is too weak.**
  - Setup: 841 labelled HH19 eggs, one 256-px image each, inside the 30 MiB budget. Held-out AUC is **0.569 ± 0.042** over 5 pre-registered draws.
  - Our best-ever result is 0.649 (HH19) and 0.658 (both days). Those used more data and views per egg and an interactively grown model menu (see §3).
- **No sexing design passes its pre-registered existence check:**
  - **V1, few-shot labelled examples:** the VLE-standard form and Henry's preferred one. Analytically impossible: even a 62%-accurate solver passes ≤ 6%.
  - **V2, ≥171/300 accuracy threshold:** passes on 1 of 5 draws. It is also non-compliant with the new TASK_DESIGN §4.3.
  - **V3, cohort pairs** ("which of two 30-egg cohorts is female", 5 pairs, all must be correct): this is the compliant shape. P(all 5 correct) ≥ 0.90 on only 1 of 5 draws.
  - All shortcuts fail. There is no leak; the signal is simply too weak.
- Under the current VLE rules, especially the **ideal-observer standard** (§3.1: the workspace must let a deterministic inference chain *uniquely* recover ground truth) and **exact all-items scoring** (§4.3), no sexing design is defensible. Frontier failure would be guaranteed, but for the wrong reason: the items are close to information-free per egg. TASK_DESIGN §3.4 rejects exactly that ("irreversible many-to-one mapping").
- **Best honest uses of what we found:**
  1. **Paper / benchmark-style result, not a VLE item.** Our CNN is above chance, several frontier VLMs are at chance with labelled examples, and they agree with each other (10–14/16) on a non-predictive cue. That is a publishable negative-capability finding for the LSCI/IJCAI line.
  2. **A different VLE candidate from the same released data, not called sexing: same-egg cross-stage matching** (HH19 ↔ HH25 of the same eggs, exact bijection).
     - Label-free generic baselines reach 38–43% per item against 8.3% chance, but 0–1.5% exact 12/12. So the information is present and the task isn't trivial.
     - It needs its own feasibility round, and Henry should confirm scope with Mahler (§7).

Nothing was pushed, opened, posted or uploaded, and nobody was contacted. Henry's PC was read-only.

---

## 1. Released data, rights and provenance (details in `provenance/PROVENANCE.md`)

**The record:**
- Zenodo **10.5281/zenodo.20316359**, v1, published 2026-05-20, open access, **licence `cc-by-4.0`**. API JSON saved; accessed 2026-12-27 12:13 UTC.
- Creator: Simon Mahler (Stevens). The 13 article authors are listed in the description.
- The Readme says "Dataset belong to BioPhotonics Lab, California Institute of Technology".
- Files: HH19.zip 16,945,729,185 B, md5 `d163f355…7d61d29`; HH25.zip 13,445,316,719 B, md5 `e10567e7…ecf3`; Readme.txt md5 `5b07a2aa…bab` (re-downloaded, matches).

**The article:** *PLoS One* 21(6) e0323847.
- Licence: Creative Commons Attribution ("unrestricted use, distribution, and reproduction … provided the original author and source are credited").
- Data-availability statement points to the Zenodo DOI.

**Ground truth is objective:** "re-incubated until day 11 … sex was confirmed by breaking the eggs to directly examine the gonads and confirm the sex genetically by PCR" (W-repeat primers with an 18S control). Ethics: Caltech OLAR/IACUC.

**The labels are in the public release.** They are in `GT_labels_eggs.csv/.mat` inside each zip, plus a `Lower_quality/` CSV. I extracted them by HTTP range reads; copies and md5s are in `provenance/labels/`.
- Totals: 2,773 rows, 1,251 eggs, 599 female, 0 inconsistent eggs.
- HH19: 1,141 eggs (543 F / 598 M). HH25: 919 eggs (440 F / 479 M). 809 eggs have both stages. These match the 12-14 report exactly.
- Readme typo: "GT for Male=0 - GT for Female=0". The column definition (and the GitHub README, per the parent) says 1 = female.

**Privacy:** avian embryos only, no human subjects. The NIR LSCI frames show no people, text or visible shell-marker numbers in the frames I inspected, and they carry no PNG text chunks. That qualifies as `strict_zero_face`.

**Scope:**
- I used only the public zips and Readme. Images were range-fetched (one per egg per stage, CRC-checked, sha256 stored) into the `/tmp/hshen14_sexing_vle/cache` scratch area. No private or unreleased material was used.
- CC-BY-4.0 already permits derivatives with attribution, so Mahler's agreement is a courtesy, not a legal requirement. Attribution should name all authors and the Caltech BioPhotonics Lab, and must note the changes made.

## 2. VLE rules that apply (current, 2026-12-27)

**These supersede the stale queue facts** in `2026-12-27_vision_last_exam_submission/` (from the lead update and `/tmp/hshen14_vle_new/docs_*`):
- **The new-task queue is OPEN.** `reviewers.toml` has `auto_assign_categories = ["task-fix","new-task"]` (PR #170, 2026-12-27 04:06Z).
- New docs exist: `docs/CONTRIBUTING.md` and `docs/TASK_DESIGN.md`.
- PR title format is `[Task] <task-id>: <summary>`. New tasks merge to `v0.2` after 2/2 approvals.
- **Paper-authorship deadline: complete, merged PRs before 2027-01-10 12:00 UTC+8.**
- At the lead's scan (~12:20 UTC): 156 open PRs (113 `[Task]`). No embryo/chick/egg/LSCI task exists or is open.

**Gates in TASK_DESIGN:**
- §2.2: reward 0 on ≥ 1 flagship model (Claude Opus 5.6 xhigh or GPT-6.3 Astra xhigh), with visual failure attribution.
- §3.1: ideal-observer unique recoverability, plus objective GT.
- §3.2: a 3–4 sentence Solvability Reason.
- §3.4: unsolvable anti-patterns are rejected.
- §4.2: random-guess pass < 5%; bundle binary items under all-correct.
- §4.3: exact all-items match for discrete multi-item tasks; mandatory edge cases.

**Format** (from the advised-decision doc and the CoastCam packet, which validated with `validate_tasks.py` and Harbor 0.31.0 oracle = 1 / nop = 0):
- Harbor 1.4 layout: `task.toml`, `instruction.md`, `environment/{Dockerfile,assets/}`, `solution/solve.sh`, `tests/{test.sh,evaluate.py,gt.json}`, optional `authoring/`, `NOTICE`.
- Assets ≤ 30 MiB uncompressed. Id pattern `<domain>-<slug>-nnn`. `multi_image` modality, `audio_removed = true`, `strict_zero_face`. No answer-bearing filenames or metadata.

## 3. Our best prior result (verified; caveats matter)

The parent re-read the surviving 12-14 code and JSON (`analysis/PARENT_VERIFICATION.md`). I checked these numbers against `pc_copy/REPORT.md` and `pc_copy/feat/OVERNIGHT_REPORT.md`.

| model (egg-grouped 5-fold × 2) | eggs | accuracy | AUC [95% CI] |
|---|---|---|---|
| Mahler ResNetBiT, per day | — | 56 ± 4 / 57 ± 3 % | — |
| 12-14 ResNet18 MIL, both days | 1,251 | 58.1 % | 0.602 [0.569, 0.633] |
| GoogLeNet two-view ensemble, HH19 | 1,141 | 60.2 ± 3.1 % | 0.649 [0.617, 0.682] |
| GoogLeNet two-view ensemble, HH25 | 919 | 60.1 ± 3.1 % | 0.630 [0.594, 0.665] |
| GoogLeNet, both days | 1,251 | 62.1 ± 2.2 % | 0.658 [0.628, 0.687] |
| hand features / label-free / metadata | — | — | ≤ 0.541 / 0.498–0.518 / 0.512 |

**Caveats:**
- The ± values are fold SDs, not CIs.
- The model menu was grown interactively on the same folds. Nested CV covers selection *within* that menu, but there is no untouched confirmation set.
- The out-of-fold arrays were lost when /tmp was wiped, so the result can't be recomputed without retraining.
- Unrecorded acquisition-batch confounds can't be excluded: images decode egg number with R² 0.73, and metadata gives AUC ≤ 0.547.
- "Selected best per egg" in the overnight report is loose wording. The code does no per-egg cherry-picking.

## 4. Pre-registered evidence from today

- **Frozen PREREG:** `PREREG.md`, sha256 `fecbb720…` in `PREREG.sha256`.
- **Amendment 1** (`2835cc59…`): written before any V2 result, after reading Henry's correction and the new rules. It adds the compliant V3 design, the same-item model-vs-LLM comparison, and the GPT-6.3 attempt.
- **Amendment 2** (`a64588d0…`): the exploratory matching test, written after all sexing results were seen and disclosed as such.

### 4.1 Analytic pass probabilities (`analysis/power_designs.json`)

For n binary queries, I took the threshold k with random-guess pass < 1% and computed P(pass) for a solver of per-egg accuracy p:

| n | k | p = 0.55 | 0.58 | 0.60 | 0.62 | 0.65 |
|---|---|---|---|---|---|---|
| 12 | 11 | 0.008 | 0.014 | 0.020 | 0.027 | 0.042 |
| 24 | 19 | 0.013 | 0.026 | 0.040 | 0.060 | 0.104 |
| 100 | 63 | 0.065 | 0.181 | 0.307 | 0.462 | 0.702 |
| 300 | 171 | 0.262 | 0.660 | 0.868 | 0.967 | 0.998 |

- Any few-shot item the size of typical VLE tasks (≤ 24 queries) fails even for our best model.
- Requiring all 16 correct (§4.3) gives 0.62¹⁶ ≈ 5e-4.

### 4.2 Blind frontier probe, V1 few-shot (`blind/`)

**Kit:**
- 8 labelled exemplars (4 F / 4 M) and 16 queries (8 F / 8 M) from HH19, grade 5. Chosen by sha256 of egg id within the eggs cached at freeze time (egg ids ≤ ~289, a disclosed restriction).
- 512-px 8-bit heart crops with neutral names.
- The prompt explains LSCI, says sex was PCR-confirmed, and states the 8/8 balance.

**Runs:** each was a single fresh session with read-only tools. The two Codex runs executed 0 commands.

| solver | correct /16 | reward (≥ 14) |
|---|---|---|
| Claude Opus 5.5 (`claude -p`), r1 / r2 | 6 / 6 | 0 / 0 |
| Codex gpt-6-astra (config xhigh), r1 / r2 | 6 / 8 | 0 / 0 |
| **Claude Opus 5.6 xhigh** (parent run; modelUsage confirms claude-opus-5-6) | 6 | 0 |
| **GPT-6.3 Astra xhigh** (`codex exec -m gpt-6.3-astra`; accepted, served id not echoed) | 6 | 0 |
| Parent's independent probe, Opus 5.5 (4 refs + 12 q) | 6/12 | 0 |
| **Our reference CNN on the same 16 items** (ResNet18, 3 seeds, trained on the 1,117 other HH19 eggs) | **10** (AUC 0.703; seeds 14 / 10 / 10) | — |

- The LLMs agree with each other on 10–14 of 16 items (chance agreement ≈ 8), and their majority vote is 6/16. They share a consistent but non-predictive visual heuristic. That counts as a genuine perception failure, not prompt ambiguity.
- 16 items can't statistically separate 10/16 from 6/16; this comparison is descriptive, as pre-registered.

### 4.3 In-sandbox information-existence check, V2/V3 (`analysis/v2/`, `analysis/v3_cohort.json`)

**Setup:**
- Task-asset form: 256-px 8-bit PNG heart crops, ~21.7 KB each, so all 1,141 HH19 eggs come to ≈ 24 MiB (fits under 30 MiB).
- Per draw: 841 training eggs and 300 balanced query eggs.
- Reference solver R: ResNet18 ImageNet-init, 30 epochs, augmentation, 3-seed ensemble with TTA. It labels the top 150 scores as female.
- Shortcut audit: (a) raw 16-bit / full-frame image statistics plus heart position; (b) 8-bit PNG statistics and byte size; (c) metadata that would not be exposed in the task (egg ID, grade, Real_ID, lowQ).

| draw | R correct /300 (need 171) | R AUC | shortcut a | shortcut b | metadata | V3 P(all 5), m = 30 | V3 P(pair) |
|---|---|---|---|---|---|---|---|
| 0 | 168 | 0.565 | 164 | 156 | 152 | 0.274 | 0.823 |
| 1 | 160 | 0.537 | 148 | 142 | 128 | 0.064 | 0.715 |
| 2 | **174** | 0.630 | 148 | 154 | 136 | **0.908** | 0.982 |
| 3 | 146 | 0.526 | 144 | 146 | 140 | 0.025 | 0.664 |
| 4 | 170 | 0.587 | 134 | 162 | 152 | 0.580 | 0.911 |

**Results:**
- **V2 FAIL:** 1 of 5 draws pass; the rule required ≥ 4.
- **V3 FAIL:** 1 of 5 draws pass; the rule required ≥ 4.
- Shortcuts give P(all 5) ≤ 0.0015 on every draw.
- Secondary Q200 design (k = 117/200): 100, 104, 108, 104, 122 → 1 of 5.
- R's mean AUC is 0.569 ± 0.042, below the 12-14 ResNet18 HH19 figure (0.575–0.607). That run had ~913 training eggs and all images per egg.
- Even at our best AUC (0.65), V3 with m = 30 projects to P(all 5) ≈ 0.92. That's borderline, and only for an agent that rebuilds our full pipeline inside the sandbox.
- **What would change the verdict:** an in-sandbox decoder with AUC ≳ 0.70, giving P(all 5) ≈ 0.99. That would take far more eggs or a new acquisition with stronger signal, neither of which exists. Henry confirmed on 12-14 that no new data is coming.
- CPU-budget timing (draw 0, 1 seed, 8 CPU threads): **862 s (~14 min)**, with 170/300 correct and AUC 0.582. That fits easily within a VLE 2 h agent budget, so compute is not the bottleneck; the information is. On GPU, one seed takes ~33 s.

## 5. Why sexing fails the VLE standard (judgement)

- The GT is objective, but per egg the images carry only ~0.57–0.66 AUC of information, even for a trained CNN. No bundled all-correct design gives an ideal observer reliable success.
- Thresholded-accuracy designs break §4.3. Cohort designs are compliant, but they only work when the in-task decoder is much stronger than anything we can build.
- The frontier failures (all at chance) would therefore be uninformative. VLE's own anti-pattern (§3.4, "irreversible many-to-one mapping") and the earlier CoastCam/moon lessons both say a hardcoded oracle doesn't prove solvability.
- Honest framing for Henry: "LLMs < our trained model ≈ weak signal" is a result to publish, not a VLE item.

## 6. Limitations

- One reference recipe (ResNet18) was tested in-sandbox. The GoogLeNet two-view ensemble was not re-run, because its OOF arrays were lost and rebuilding the pipeline wasn't pre-registered.
- HH19 only for V2/V3.
- The probe pool covered eggs ≤ ~289.
- 16 probe items is a small sample.
- The GPT-6.3 served model id is unconfirmed; the CLI accepted the name.
- Parent processes restarted the fetcher mid-run; this didn't affect the data, which was CRC-checked.

## 7. Recommended next steps for Henry

1. **Don't submit a sexing task to VLE.** If Mahler wants the sexing problem visible, use it in the paper as an LLM-vs-trained-model negative-capability result. Possible extension: run the 300-query V2 kit through Opus 5.6 / GPT-6.3 with the 841 labelled eggs available as files. That's an agentic ML test, roughly 2 h of agent time per model.
2. **Optional VLE alternative: `bio-embryo-vessel-match-001`.** This is not sexing.
   - Task: match 6–8 HH19 images to shuffled HH25 images of the same eggs, all-correct. Random pass is 1/720 for 6 and 1/40,320 for 8. Use same-batch distractors.
   - GT: egg IDs, which are objective.
   - Assets: ≈ 16 images × ~20–100 KB, far under 30 MiB.
   - Evidence so far (`analysis/match_explore.json`, label-free, 200 random / 60 same-batch sets of 12):
     - Frozen-ResNet18 cosine + Hungarian: 38–43% per item, 0–1.5% exact.
     - Intensity statistics: 18–21% per item.
   - Next, in a bounded round with its own PREREG:
     - (a) A stronger reference matcher, e.g. vessel-skeleton plus heart-anchored registration, to show near-unique recoverability (§3.1).
     - (b) A blind Opus 5.6 / GPT-6.3 run.
     - (c) Confirm with Mahler that his agreement covers a non-sexing task from the same release. CC-BY allows it either way; this is courtesy.
   - Rough effort: half a day. The Jan 10 2027 deadline makes it feasible only if (a) succeeds quickly.
3. Credit all 13 authors and the Caltech BioPhotonics Lab in any derivative, and note the changes (CC-BY-4.0).

## Files
- `provenance/`: Zenodo JSON, Readme, PLoS XML, label CSVs, PROVENANCE.md, and the parent's VLE-main snapshot.
- `PREREG.md` plus `PREREG*.sha256`.
- `blind/`: kit, prompt, all raw runs, scores, `agreement.txt`, and the key under `key_private/`.
- `blind_parent_independent/`.
- `analysis/`: power, v2 per-draw JSON with scores, v3, match_explore, and the parent's verification.
- `code/`: fetcher, trainer, analyses.
- `pc_copy/`: 12-14 reports (read-only copies).
- Image cache (~2 GB scratch): `/tmp/hshen14_sexing_vle/cache`.


---

# PARENT ADDENDUM — both-day GoogLeNet reference reproduction (2026-12-27, after worker REPORT.md)

Author: sexing-vle-feas (parent). Trigger: Henry's correction / lead instruction to test the higher 12-14 result
(**both-days training + two-view/multi-seed GoogLeNet ensemble**, 60.2% HH19-only, 60.1% HH25-only, 62.15% both-days test),
not a weaker HH19-only single-seed substitute. This addendum extends `REPORT.md` (worker) and `analysis/PARENT_VERIFICATION.md`.

## Bottom line
I retrained the original-view GoogLeNet recipe on **both HH19+HH25 images of every non-query egg**, on the same five
frozen V2 query draws (300 HH19 eggs each), with pre-registered seeds 0–1 then a disclosed post-hoc seed 2–3 extension.
The reference is clearly **above chance** (8-member ens, mean HH19 accuracy **58.8%**, AUC **.618**; both-days-test
mean **58.9%**, AUC **.635**), but it **does not reproduce the prior 60.16% HH19-only / 62.15% both-days result**
(prior AUC .649/.658), and it does **not meet the V2 ≥171/300-on-≥4/5-draws bar** (all ensembles pass 3/5; the
pre-registered seeds 0–1 members pass 1–3/5). One **post-hoc** single member (wide seed 2) passed 4/5 by itself;
that is not confirmatory. **No submission-ready VLE packet is supported; the worker's overall NO-GO on a sexing
VLE item stands after this stronger test.** The honest positive finding is limited: a supervised model beats
chance and beats all tested frontier VLMs on the 16 blind items (10/16 vs 6–8/16), but the signal is too weak
for an ideal-observer VLE item.

## Pre-registration (before any both-day outcome)
`analysis/gnet_bothday/PREREG.md`, sha256 **2f3af5a70616b72866750c105fd70f128f3b811b4b9603a7bff4d2151b0a909d**
(frozen 2026-12-27 13:15:46 UTC, after V2 HH19-only results were known, before both-day training).
Two bug-fix amendments before any training outcome: run 1 KeyError on HH25-only egg during consistency assert;
run 2 assertion on training-set size assumed query eggs had no HH25 rows. Both fixed; no outcome was produced before
fixes. Script sha256 final 0634966d…343a. Seeds2–3 were run afterwards as a disclosed post-hoc extension.
Data: worker cache one highest-grade image per egg-stage: 1141 HH19 + 919 HH25 = 2060 images. **Prior 62.1 % used all
2773 images (multiple Real_ID / lower-quality images per egg), so this is a reduced-data reproduction.**
Training per draw: both-day images of all non-query eggs, n_train = 1539–1551 images. Query: the 300 HH19 query eggs
from `analysis/v2/draw{s}_nq150.json`. Views: `wide` = whole-egg heart-centred 256×256; `heart` = heart crop
512→avgpool→256, both normalised as q_models9/s1_cnn. GoogLeNet ImageNet init, 1ch, 30 epochs, bs32, AdamW 3e-4,
wd .05, OneCycle, s1-cnn/q_models9 aug + 4× TTA (C.tta). Seeds: torch.manual_seed(5000+97*seed+10*draw).
Not a pre-registered change to V2's frozen decision.

## Results — primary = HH19-only query accuracy out of 300 (pass per draw = ≥171)
| member (both-day trained) | HH19 correct on draws 0–4 | mean | pass draws | mean AUC | both-days-test correct | mean |
|---|---|---|---|---|---|---|
| wide seed0 (prereg) | 167,168,200,157,169 | 172.2 (57.4%) | 1/5 | .604 | 171,173,197,168,163 | 174.4 (58.1%) |
| heart seed0 (prereg) | 167,175,164,167,160 | 166.6 (55.5%) | 1/5 | .602 | 172,183,164,175,165 | 171.8 (57.3%) |
| wide seed1 (prereg) | 181,167,181,174,168 | 174.2 (58.1%) | 3/5 | .597 | 182,161,187,182,173 | 177.0 (59.0%) |
| heart seed1 (prereg) | 172,168,167,177,159 | 168.6 (56.2%) | 2/5 | .588 | 177,173,169,170,162 | 170.2 (56.7%) |
| wide0+heart0 (prereg ens) | 170,177,180,178,160 | 173.0 (57.7%) | 3/5 | .612 | 176,180,179,179,167 | 176.2 (58.7%) |
| wide0+heart0+wide1 (prereg) | 175,166,187,179,168 | 175.0 (58.3%) | 3/5 | .612 | 182,168,181,179,174 | 176.8 (58.9%) |
| wide0+heart0+wide1+heart1 (prereg ens) | 173,167,181,180,161 | 172.4 (57.5%) | 3/5 | .611 | 174,171,178,176,166 | 173.0 (57.7%) |
| **post-hoc** wide seed2 | 179,159,176,174,177 | 173.0 (57.7%) | **4/5** | .599 | 183,165,182,178,180 | 177.6 (59.2%) |
| post-hoc wide seed3 | 178,160,186,177,169 | 174.0 (58.0%) | 3/5 | .610 | 166,166,190,182,168 | 174.4 (58.1%) |
| post-hoc heart seed2 | 171,173,168,176,163 | 170.2 (56.7%) | 3/5 | .613 | 167,176,172,178,175 | 173.6 (57.9%) |
| post-hoc heart seed3 | 174,171,167,174,169 | 171.0 (57.0%) | 3/5 | .612 | 176,171,166,176,164 | 170.6 (56.9%) |
| **all 8 members** (wide+heart × seeds0–3) | 178,168,186,180,170 | **176.4 (58.8%)** | 3/5 | **.618** | 179,167,186,181,171 | **176.8 (58.9%)** |
| wide0–3 ensemble | 173,164,191,166,174 | 173.6 (57.9%) | 3/5 | .612 | 179,166,194,171,171 | 176.2 (58.7%) |
| heart0–3 ensemble | 170,170,168,173,160 | 168.2 (56.1%) | 1/5 | .614 | 177,177,167,180,164 | 173.0 (57.7%) |

- Per-draw AUC of the 8-member ensemble: HH19 **.618** mean; both-days **.635** mean. Prior reported .649 (HH19) / .658 (both days).
- Above chance? yes: 882/1500 correct = 58.8% vs 50% (z≈6.8 if draws were independent; draws reuse the same egg pool so indicative); mean AUC .618. Above the prior bar? **No** (58.8 vs 60.2 HH19 / 62.15 both days; AUC .618 vs .649/.658).
- The pre-registered seeds-0–1 result **fails** the V2 bar (no member/ensemble ≥4/5 draws). The post-hoc single wide seed2 is the only member meeting 4/5 — reported but NOT evidence for the pre-registered criterion.
- Training both days helps relative to HH19-only single seeds (HH19-only wide s0: 159,159,178,162,160 → both-day wide s0: 167,168,200,157,169), consistent in direction with prior but smaller than the full-data prior result.

## Limitations / what remains untested
- Cache has one highest-grade image per egg-stage (2060) not all 2773; prior 62.1 % also used a many-run nested family menu (~17 GoogLeNet runs), ours has 4 members per view-family and no nested family selection.
- OOF arrays from 12-14 are lost; exact prior 62.1 % not independently recomputable.
- With more images and larger ensembles the gap might close; within the remaining time/deadline this was not shown. But by VLE's ideal-observer standard (§3.1) and exact all-items rule (§4.3, where even 62 % accuracy cannot pass an all-correct 16-query item), a sexing VLE item is not defensible from this evidence.
- No shortcut re-audit was run for the both-day model; worker's V2 shortcut audit (raw stats, PNG8 stats, metadata all ~chance; none beat 171) used the same HH19 query images. No external upload/PR/contact.

## Files
- `analysis/gnet_bothday/PREREG.md`, `PREREG.sha256`, `AMEND1.txt`/AMEND2 (amendments), `run.log`, `run_seed23.log`, `results.jsonl`, `wide_s*_d*.json/.npz`, `heart_s*_d*.json/.npz`, `ensemble_summary.json`.
- `code/gnet_v2_ref.py` (HH19-only single-seed check), `code/gnet_bothday_ref.py` (this both-day script), `code/ensemble_bothday.py`.
- `REPORT.md` (worker, complete), `DONE`, `STATE.md`, `analysis/PARENT_VERIFICATION.md`, `blind/`, `analysis/v2/`, `analysis/v3_cohort.json`.
