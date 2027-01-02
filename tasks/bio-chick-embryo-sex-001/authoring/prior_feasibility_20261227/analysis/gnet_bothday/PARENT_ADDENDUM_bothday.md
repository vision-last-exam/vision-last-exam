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
