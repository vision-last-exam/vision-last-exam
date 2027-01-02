# PARENT PREREG — both-day GoogLeNet reference reproduction on V2 query draws

Frozen: 2026-12-27 ~13:16 UTC (21:16 CST), BEFORE running any both-day reference. Author: sexing-vle-feas (parent), independent of the worker's frozen PREREG (`fecbb720…` + Amendment 1).

## Already known at freeze (disclosed)
- Prior 12-14 summaries (OOF arrays lost): GoogLeNet two-view multi-seed family ensemble, egg-grouped CV, both-day training: HH19-only test 60.16 %, HH25-only 60.12 %, both-days test 62.15 % (AUC .658). The headline 62.15 % is exploratory and not yet reproduced from raw.
- Worker PREREG V2 (ResNet18, HH19-only training, 841 labeled HH19 → 300 balanced HH19 queries, pass ≥171/300, 4/5 draws) finished: correct [168,160,174,146,170] → 1/5 → FAIL.
- Parent post-hoc GoogLeNet-wide single seed, HH19-only training on V2 draws: [159,159,178,162,160] → 1/5 → fail. AUC [.561,.569,.603,.570,.579].
- Worker V1 blind probes (Claude 5.5 6/16, 6/16; Codex gpt-6-astra 6/16, 8/16; Claude Opus 5.6 xhigh 6/16; GPT-6.3 Astra xhigh 6/16) all reward 0, chance; parent Opus 5.5 6/12. No both-day reference outcome known.

## Question
Using the original both-day GoogLeNet recipe, retrained on the available one-highest-grade-image-per-egg-stage cache (HH19 1141 + HH25 919 = 2060 images; prior 62.1 % used all 2773 images, so this is a slightly smaller training set), does a reachable supervised reference reliably clear the V2 300-query bar and approach the prior 60–62 % result?

## Fixed design
- Query sets: exactly the five PREREG-V2 draws s=0..4, each 300 HH19 eggs (150F/150M) from `analysis/v2/draw{s}_nq150.json` (`R.query_eggs`, `R.query_y`). Frozen. Primary metric = HH19-image-only accuracy on the 300 query eggs (same items as V2; threshold 171/300). Secondary = both-days-test accuracy on those same 300 eggs (where HH25 exists, mean logit over HH19+HH25 images), to compare to prior 62.15 %.
- Training set per draw = every other egg (841 eggs), using BOTH its HH19 and HH25 images from the worker cache (highest Grade, main folder before low-quality, lowest Real_ID; label-blind selection). Labels 0=male, 1=female; sex consistency across stages verified.
- Views: `wide` = q_models9.load_wide-style heart-centred whole-egg 256×256 (d256 256×336 centre strip → padded → crop around heart), per-image q75(nonzero) clip/q∈[0,4]/4; `heart` = s1_cnn.C.load-style heart crop 512→avgpool→256, same normalisation. GoogLeNet (torchvision, ImageNet local weights googlenet-1378be20.pth; conv1 summed to 1 channel; fc Dropout(.3)+Linear(1024,1)); 30 epochs, batch 32, AdamW lr 3e-4 (both params groups same lr), wd 0.05, OneCycle (pct_start=.1); augmentation as q_models9/s1_cnn C.aug (_aug2 for wide); TTA 4 rotations/flips as C.tta. This is the q_models9 recipe with the frozen V2 splits/seed convention.
- Seeds: torch.manual_seed(5000 + 97*seed + 10*draw), seed ∈ {0,1}. Fixed order: (wide,0) all draws → (heart,0) all draws → if time (wide,1) → (heart,1). Ensemble = mean probability across completed view×seed members (fixed, no outcome-based selection). Report single members and progressive ensembles W0, H0, W0+H0, +W1, +H1.
- Decision (matching V2): a member/ensemble "clears" if ≥171/300 correct on ≥4/5 draws. Also report mean accuracy/AUC over 5 draws, binomial p vs 0.5 (one-sided) for the mean, comparison to prior 60.16/62.15 % and majority 52.1 %. Shortcut sanity uses worker's fixed shortcut A/B scores on the same HH19 query images (already chance) and metadata not exposed; no re-selection.
- Timebox: stop by 23:00 CST; report whatever completed. No cherry-picking of seeds/draws; all outcomes logged, including failures. This is a new post-hoc reproduction check, not a change to V2's frozen decision.
- Honest limits: cache one image/egg/stage (not all 2773); no original OOF arrays; seed formula adapted to draws; no untouched data beyond query draws (labels used everywhere in CV).
