# Reference evidence — full-data both-day GoogLeNet and V3 cohort design

All numbers are post-training measurements on the frozen V2 query draws (300 HH19 eggs each, 150F/150M,
never seen by the model that scored them) or on pre-registered simulations over frozen score arrays.
Training is on the **full 2,773 released images** of every non-query egg (all Real_ID, main + released
Lower_quality, HH19 + HH25; 2,065 images per draw; 951 reference eggs incl. 110 HH25-only). No test label
ever enters training or threshold selection; seed and 30 epochs fixed before outcomes (PREREG_FULL_V3).

## 2026-12-28 full-data four-member ensemble (wide/heart × seeds 0,1), draw 2 (the task item)

| member | both-day acc /300 | both-day AUC | HH19-only acc | HH19-only AUC |
|---|---|---|---|---|
| wide seed0 | 184 (61.33%) | .6637 | 188 (62.67%) | .6742 |
| heart seed0 | 190 (63.33%) | .6732 | 185 (61.67%) | .6594 |
| wide seed1 | 190 (63.33%) | .6677 | 199 (66.33%) | .6809 |
| heart seed1 | 177 (59.00%) | .6609 | 172 (57.33%) | .6657 |
| **mean-logit ensemble (4)** | **186 (62.00%)** | **.680** | **190 (63.33%)** | **.683** |

Both-day per-egg score = mean over all images of that egg of logit(TTA probability); ensemble = mean of member
scores. **V3 simulation (official worker method, R=20,000, rng seed 0, m=30): P(all5)=0.9685, per-pair=0.9937.**
**Actual frozen cohort item (draw2, RNG seed 20261228, answer BAAAA): 5/5 correct**, cohort mean-logit margins
(pair1..5): A .0309 vs B .4331 → B (+.402); A .4754 vs B .0231 → A (+.452); A .3701 vs B −.00009 → A (+.370);
A .4728 vs B .0584 → A (+.414); A .3418 vs B .0482 → A (+.294). Predicted B,A,A,A,A = truth.
Raw score npz/json: `out_full/`; evaluation: `ensemble_eval.json`; code `dgx_full_ensemble.py`, `dgx_eval_full.py`.

## Full-data four-member ensemble — all five frozen draws (completed 2026-12-28 09:45 CST)

| draw | both-day correct /300 | both-day acc | both-day AUC | HH19-only acc | HH19-only AUC | V3 P(all5) m30 both-day | per-pair | V3 P(all5) HH19-only |
|---|---|---|---|---|---|---|---|---|
| 0 | 178 | 59.33% | .6395 | 61.33% | .6332 | **.9198** | .9839 | .8524 |
| 1 | 169 | 56.33% | .6349 | 55.33% | .6177 | **.9475** | .9895 | .8729 |
| 2 (task item) | 186 | 62.00% | .6800 | 63.33% | .6832 | **.9685** | .9937 | .9698 |
| 3 | 187 | 62.33% | .6560 | 62.67% | .6379 | **.9685** | .9937 | .9163 |
| 4 | 178 | 59.33% | .6248 | 58.67% | .6040 | .7701 | .9529 | .6488 |
| **mean** | 179.6 | **59.87%** | **.6470** | **60.27%** | **.6352** | 4/5 ≥.90 | .9827 | 2/5 ≥.90 |

- **V3 information-existence PASS** by the worker's pre-registered rule (P(all5)≥.90 on ≥4/5 draws at m=30, shortcuts P(all5)<.20; shortcuts all ≤.0015). Both-day scores needed: HH19-only ensemble gives only 2/5.
- Per-egg accuracy (mean 59.87% both-day) is modest/close to the prior reported 62.15% (prior had a much larger 17-run ensemble; ours 4 members); the cohort aggregation is the statistical lever: per-pair accuracy .9827 → P(all5)=~.92–.97 on draws 0–3. Draw4 (harder query draw) .7701 is honestly below .90.
- All 4 members saved individually in `out_full/`; full evaluator output `out_full/ensemble_eval.json`; no retraining/seed selection after seeing draw results.
- Full-data per-draw accuracy range: both-day 56.33–62.33%, AUC .625–.680; every draw individually above chance, none leaked.

## Previous 2,060-subset both-day 8-member ensemble (2026-12-27; same V2 draws, one highest-grade image per egg-stage)

Eight members = wide+heart × seeds 0–3, both-day training, evaluated on the same 300-egg query draws:
- both-day-test correct [179,167,186,181,171] (mean 58.9%, AUC .635); HH19-only correct [178,168,186,180,170] (mean 58.8%, AUC .618).
- V3 P(all5) at m=30 (R=20000, rng seed0), both-day scores: [.9301,.9155,.9514,.9529,.6982] → 4/5 draws ≥.90 (draws 0–3), fails draw4 (.698).
- Actual frozen item draw2 RNG 20261228: 5/5 cohorts correct, margins .233,.358,.239,.169,.148.
- HH19-only scores for the same 8 members: P(all5)m30 = [.7964,.7195,.933,.878,.5323] → 2/5, so both-day training matters for reliable cohort decisions.
- Shortcut P(all5)m30 all ≤.0015 (rule <.20) in the worker's fixed simulation.

## Earlier independent tests (2026-12-27; honest negative results)

- Worker PREREG V2 (HH19-only ResNet18 reference, 841 labelled HH19 → 300 queries): correct [168,160,174,146,170] → 1/5 pass (needed 4/5); AUC [.565,.537,.630,.526,.587].
- Parent GoogLeNet-wide single-seed HH19-only: [159,159,178,162,160] → 1/5.
- Parent both-day single seeds (2060 subset) mean ~56-58% — below final 8-member ensemble.
- These explain why we moved to both-day training, multi-seed/two-view ensembles, and the cohort (V3) objective.

## Runtime / reproducibility
- DGX Spark GB10 shared GPU: 30 epochs × 2065 images, batch32, 4×TTA ~230 s per member (head+wide GoogLeNet, ImageNet init).
- Training seeds: seed member s at draw d = 5000+97*s+10*d (`dgx_full_ensemble.py`). Pre-registered members: wide0, heart0, wide1, heart1 for draws 0..4; seed2/3 only if time allowed (not run at time of writing).
- All released image caches: 2773 rows; `dgx_fetch_all.py` CRC-checked zip reads; `dgx_build_prep.py` exact s0_prep style h512/d256.
- Raw and per-draw scores are kept in `authoring/out_full/`; not in environment.
