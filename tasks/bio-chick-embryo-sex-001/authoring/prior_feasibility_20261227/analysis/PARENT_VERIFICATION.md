# PARENT INDEPENDENT VERIFICATION — our best sexing result (2026-12-27 ~12:38 UTC)

Scope: I (sexing-vle-feas, parent) re-read the surviving code/JSON on siai-0 and the PC copies, re-checked provenance/licences/labels, and scored the blind probes. I did NOT modify the 12-14 artifacts.

## What survives (and what does not)
- `~/egg_staging_cnn/sexing/overnight_1214/` (copied from `/tmp/hshen14_sexview` on 12-17; its README says the out-of-fold score arrays `.npz` (~80 MB) and image caches were LOST when /tmp was wiped on 12-21). Remaining: programs + JSON summaries (nested.json, perstage.json, numbers.json, q/results.jsonl), plus `../out/s5_cnn_oof.npz` (ResNet18 S5 only) and `../out/s5_folds.json`.
- Therefore the GoogLeNet result numbers are a faithful summary JSON but cannot be recomputed exactly without re-downloading images and retraining. Hashes (sha256) I recorded:
  - nested.json 4939fd18…c45dcd; perstage.json 846090bd…25071e; q/results.jsonl 4ba9e517…564d9c; q_models9.py 53b96ced…37d7; nested.py fe4d5147…0a72; perstage.py 5dba6277…9a; s5_cnn_oof.npz 96eb8937…19e8; s5_folds.json 1e4fd85d…d40.

## Exact numbers (from perstage.json, produced by perstage.py)
| task | n eggs | accuracy mean ± sd over 10 folds (5 folds × 2 reps) | range | AUC [bootstrap CI] | ResNet18 baseline (same folds) |
|---|---|---|---|---|---|
| HH19 only | 1141 | 60.159 ± 3.137 % | 55.90–67.67 % | 0.64930 [0.61719, 0.68172] | 58.62 %, AUC 0.60679 |
| HH25 only | 919 | 60.120 ± 3.147 % | 54.45–64.25 % | 0.62979 [0.59380, 0.66484] | 56.40 %, AUC 0.58964 |
| both days (ours) | 1251 | 62.149 ± 2.211 % | 57.2–64.8 % | 0.65769 [0.62839, 0.68724] | 58.43 %, AUC 0.60748 |

(from nested.json, nested family/size selection inside each CV fold): rep0 pooled acc 0.62510 CI [0.59792,0.65228], AUC 0.65561 [0.62570,0.68535]; rep1 pooled acc 0.61791 [0.59153,0.64349], AUC 0.65647 [0.62569,0.68627]. Per-fold acc rep0 0.629/0.632/0.624/0.604/0.636; rep1 0.645/0.572/0.648/0.600/0.624.
- The ± in the headline is NOT a 95 % CI: perstage.py sets acc_mean=mean(10 fold accs), sd=np.std (ddof=0, population). Report text's "~59–65 %" corresponds to the nested per-rep bootstrap accuracy CIs above.
- AUC CI: bootstrap over eggs, 2000 resamples, rng seed 0, scores averaged over reps. Majority baseline 52.1 % (599 F / 652 M). Gain +10.0 points; AUC CI lower bound .628 > .5 under the protocol as computed.

## Protocol actually in the code (q_models9.py + nested.py + perstage.py + s1_cnn.py)
- Data: 1,251 eggs, 2,773 images (HH19 1553, HH25 1220), folds `out/s5_folds.json`, egg-grouped 5 folds × 2 repeats (rep0/rep1). No egg in both train and test within a fold.
- Inputs: GoogLeNet (torchvision `googlenet(weights=None)` then local ImageNet `googlenet-1378be20.pth` state; single-channel conv1), per-image q75-of-nonzero normalisation. Two view families: (a) heart-centred 2300-px square from the Mahler crop, 512→256 ("gnet", "gnet8"); (b) heart-centred wide whole-egg view, 256×256 from d256 whole-frame down-sample ("gnetwide", "gnetwide8", "gnetW_r224", "gnetW_aux", "gnetW_bs16").
- Training: one cycle, 30 epochs (EP=30 default), AdamW 3e-4 (backbone lr×BLR; BLK def 1), wd .05, bs32, no early stopping; augmentation any-angle rotate/flip/scale/γ (C.aug/_aug2; for wide variants e.g. rotation ±, scale 0.9-1.1). TTA for gnet*8: 8 transforms (4 rot90 × flip); others 4 (C.tta). Per-image probability, per-egg score = mean logit over that egg's images, sign>0 → female. No threshold tuning.
- Models came from `q/results.jsonl` (40 logged runs, many families). Final menus (families): r18 (S5+seeds), gnet heart, gnet8, gnetwide, gnetwide8, gnetW_r224, gnetW_aux, gnetW_bs16, dino etc. nested.py: for each repeat/fold, rank families by AUC on the 4 training folds; try ensemble sizes m=1,2,3 by training-fold AUC; pick best; apply once to held-out fold. perstage.py: same per-stage and both-days; final both-days score = mean of rep0+rep1 scores. This is proper nested selection for a FIXED menu.
- "both days": uses all available images of each egg at test (809 eggs both stages, 442 one stage). There is NO per-egg "selected best" cherry-pick in the code; `perstage.py` iterates every egg in the mask. The overnight report's Chinese "各自最好的做法" is loose wording, not an outcome-dependent per-egg choice.

## Honest caveats
1. **Residual selection / exploration bias**: the menu of families/configs/seeds was grown interactively (`q_models1..9`, 39 logged runs, same folds). Nested CV accounts for choosing among this menu, not for the menu having been built after seeing same-data outcomes. No untouched confirmation cohort exists for this GoogLeNet extension (the S4 500-egg confirmation set was for a different prereg test; the 12-14 S5 OOF did have full-pipeline permutation checks, but the GoogLeNet extension was not permutation-audited).
2. **Repeated CV / shared eggs**: rep0 and rep1 score the same 1251 eggs; the reported CIs treat eggs as independent and ignore seed/model-selection variability and the two-rep correlation. They likely understate uncertainty.
3. **No raw/OOF arrays**: numbers cannot be independently recomputed without retraining; exact 62.1 % reproduction pending.
4. **Data leak checks** from 12-14 S1: CNN score survives egg-ID block CV (0.556/0.569) and egg-ID spline/grade/lowQ controls (LR p<1e-4); metadata alone ≤0.547 AUC; but egg ID has a weak batch relation (egg-ID AUC ~0.53) and image features decode egg number; unrecorded acquisition confounds cannot be excluded (12-14 report limitation 1). Same caveat applies to GoogLeNet.
5. **Label direction** verified: Zenodo Readme says GT 0=Male 1=Female, but also has typo "GT for Male=0 - GT for Female=0". GitHub repo README (`anika24/lsci-egg-sex-classification`, master) says label 0=male/1=female; label counts (HH19 egg F 543/M 598; HH25 F 440/M 479) match 12-14 reports. Ground truth: day-11 gonad inspection + brain PCR. 
6. Overlapping stage labels: `Stage` column only 19 or 25 even though paper text mentions HH18-20/HH22-24 windows; folders are HH19/HH25.

## Licence/provenance (re-verified by parent)
- Zenodo record 20316359 v1 (2026-05-20), DOI 10.5281/zenodo.20316359, **CC-BY-4.0**, creator Mahler, Simon; files HH19.zip 16,945,729,185 B md5 d163f355aa4c98a67851177fa7d61d29; HH25.zip 13,445,316,719 B md5 e10567e7719df63f2d34b2b966c0ecf3; Readme.txt 1667 B md5 5b07a2aa5ac66b1c0ac07ebfb2659bab.
- PLOS One 21(6):e0323847, published 2026-06-26, CC-BY; Data Availability points to the Zenodo DOI. Ground-truth sex: gonad dissection at day 11 + brain PCR. Ethics: Caltech OLR/IACUC. Paper abstract explicitly calls per-day accuracy 56±4 (p=.28), 57±3 (p=.07), YOLO 55±2 (p=.13), 57±3 (p=.10) and says not achievable at sufficient accuracy for practical use — but this does not erase our above-chance reanalysis.
- Dataset readme is from BioPhotonics Lab, Caltech; attribution required (CC-BY). Redistribution/derivative with attribution is permitted. Derivatives must note changes.

## Independent parent blind probe (before correction)
- PREREG sha256 23e5ffca…; 4 refs (2F/2M) + 12 queries (6F/6M), HH19 512px heart crop; solver Claude **Opus 5.5** (account pc), 6/12 = chance, reward 0, p=1.0. Files `blind_parent_independent/`.

## Worker blind probes (worker's own PREREG sha256 fecbb720…)
- 8 refs (4F/4M) + 16 HH19 queries (8F/8M), 512px PNG; Claude Opus 5.5 (default) 6/16, 6/16; Codex gpt-6-astra (xhigh) 6/16, 8/16 — all reward 0 (worker's logs `blind/`).
- **Parent proper flagship gate run**: Claude **Opus 5.6**, `--effort xhigh` (requestedModel + modelUsage confirm claude-opus-5-6), fresh bare call with only Read, same worker 16-query kit: **6/16**, reward 0, two-sided binomial p=0.4545, 8F predicted; 22.7 s. Files `blind/claude56x_r1/` (`out.json`, `score.txt`). stderr had unrecognized_model pricing warning; output modelUsage confirms claude-opus-5-6. This is a genuine flagship failure at chance on the simple few-shot quiz.
- Model naming caveat: local Codex config is `gpt-6-astra` with `model_reasoning_effort=xhigh`; VLE docs currently name `GPT-6.3 Astra xhigh` — unconfirmed whether identical build.

## Updated VLE rules (as of ~12:18 UTC; see provenance/vle_main_20261227_T1220Z/)
- New-task queue OPEN now: reviewers.toml auto_assign includes "new-task"; docs/CONTRIBUTING.md + docs/TASK_DESIGN.md exist; 156 open PRs, 113 titled [Task]; 122 v0.1 tasks; no embryo/chick/sexing duplicate; new tasks merge to v0.2 staging; paper authorship deadline Jan 10, 2027 12:00 UTC+8. Requires >=1 flagship failure (Opus 5.6 xhigh or GPT-6.3 Astra xhigh) with visual attribution; random-guess <5%; ideal-observer solvability standard §3.1; unsolvable anti-patterns §3.4; 3-4 sentence Solvability Reason; AI-use disclosure; assets <=30MiB; Harbor 0.31.0 oracle=1/nop=0.

## Reframing after Henry's correction (in progress)
- Do not close NO-GO from paper; score relative to our own reanalysis baseline (62.1 % both-days / 60.2 % HH19) and ask whether LLMs beat/match our trained model on the same items. Worker's PREREG V2 is an in-task supervised decoding information-existence test (841 labelled HH19 train images → 300 balanced queries, reward≥171/300, ResNet18 reference, 5 draws, shortcut audit). At time of writing HH19 fetch is in progress (fast cached-index fetcher); V2 results pending. Few-shot V1 (quiz) is analytically underpowered at 62 % true accuracy: all-16 pass probability ≈ .62^16 ~ 5e-4; chance pass .5^16=1.5e-5.
