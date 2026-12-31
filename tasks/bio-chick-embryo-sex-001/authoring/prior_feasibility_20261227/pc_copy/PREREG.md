# PREREG — S4 label-blind dichotomy search (frozen 2026-12-14 05:30:09, before any image-based use of sex labels)

Frozen files: `out/s4_candidates.pkl` sha256 `c5e334e6c2fa592438f4384ded63491bbd6a23dae57e25bacb3c2f716fd4d4f2`; `out/s4_split.json` sha256 `04f982a54b140a54ae364bd31b5f0c490cc96c2d75235f8d297a18f62bf20fd4` (discovery 751 / confirmation 500 eggs, seed 20261214).
Search code: `code/s4_discover.py` (label-blind; imports no label function). Candidates evaluated: 123; eligible under the strict rule: 20.

Label-free observation at freeze time: dip test p < 0.05 for 0 of 123 candidates; all eligible candidates passed via dBIC > 10 only,
i.e. no direction shows a dip-test bimodality; the GMM split of a skewed unimodal score can still give dBIC > 10. Rule kept unchanged.

## Hypothesis H2
Under label-free representations of Mahler et al. LSCI images (R1 hand-crafted vessel features, R2 frozen growth-model
encoder, R3 SimCLR encoder), after regressing out stage, grade, Real_ID, lower-quality flag, brightness/contrast, egg/field size and an
egg-ID spline (batch proxy), if a balanced bimodal direction exists, then it aligns with sex on held-out (confirmation) eggs.

## Selection rule (fixed before unblinding; see s4_discover.py docstring)
Eligible: min mixing weight >= 0.35, bootstrap ARI (median of 50) >= 0.5, and (dip p < 0.05 on per-egg means or dBIC > 10).
Rank: kappa of HH19/HH25 same-side agreement (primary), then within-stage kappa. Fill to 3 with min weight >= 0.35 by kappa (flagged relaxed).

## Top 3 (all parameters)

### Rank 1: `R2_growthenc:PC1`
```
{
 "name": "R2_growthenc:PC1",
 "pi": 0.35980560658196376,
 "dbic": 24.245693587779897,
 "dip": 0.010009092174297709,
 "dip_p": 0.9331462323241037,
 "ari": 0.914711589942395,
 "ari_q10": 0.7550354191783328,
 "kap_pair": 0.29630148424474645,
 "n_pair": 481,
 "kap_within": 0.2502872997110584,
 "n_within": 528,
 "kap_pair_median_split": 0.2765062413121135,
 "gmm_means": [
  -6.804024005086923,
  12.106253880027053
 ],
 "gmm_sds": [
  14.720490268281013,
  20.193784653184547
 ],
 "gmm_w": [
  0.6401943934180362,
  0.35980560658196376
 ],
 "hi": 1,
 "rep": "R2_growthenc",
 "kind": "pc",
 "k": 0,
 "evr": 0.26123687916954075,
 "eligible": true,
 "rank": 1
}
```
### Rank 2: `R3_simclr:PC3`
```
{
 "name": "R3_simclr:PC3",
 "pi": 0.3911891121009313,
 "dbic": 29.833336436018726,
 "dip": 0.008278204455097152,
 "dip_p": 0.9917839018845184,
 "ari": 0.8614423388892019,
 "ari_q10": 0.7153395673341996,
 "kap_pair": 0.20895271528161044,
 "n_pair": 481,
 "kap_within": 0.10174732342256822,
 "n_within": 528,
 "kap_pair_median_split": 0.23908415034549876,
 "gmm_means": [
  3.7289387688103646,
  -2.396015372004154
 ],
 "gmm_sds": [
  6.6359362254202185,
  4.723754137031192
 ],
 "gmm_w": [
  0.3911891121009313,
  0.6088108878990688
 ],
 "hi": 0,
 "rep": "R3_simclr",
 "kind": "pc",
 "k": 2,
 "evr": 0.07762847094160905,
 "eligible": true,
 "rank": 2
}
```
### Rank 3: `R2_growthenc:IC1`
```
{
 "name": "R2_growthenc:IC1",
 "pi": 0.387443214295978,
 "dbic": 111.03732513085288,
 "dip": 0.006705980004827586,
 "dip_p": 0.9980223490430274,
 "ari": 0.8525568581581782,
 "ari_q10": 0.049476723498853584,
 "kap_pair": 0.1938503176469452,
 "n_pair": 481,
 "kap_within": -0.12025615527297583,
 "n_within": 528,
 "kap_pair_median_split": 0.09355379658644102,
 "gmm_means": [
  0.06247403381747831,
  -0.0987729089919337
 ],
 "gmm_sds": [
  0.6641337455601677,
  1.3666570216556186
 ],
 "gmm_w": [
  0.612556785704022,
  0.387443214295978
 ],
 "hi": 0,
 "rep": "R2_growthenc",
 "kind": "ic",
 "k": 0,
 "eligible": true,
 "rank": 3
}
```
Transform check (frozen transforms re-applied): [{"name": "R2_growthenc:PC1", "frac_high_side_disc": 0.22488038277511962, "score_sd_disc": 19.178673694548436}, {"name": "R3_simclr:PC3", "frac_high_side_disc": 0.24820574162679426, "score_sd_disc": 6.3044251935712285}, {"name": "R2_growthenc:IC1", "frac_high_side_disc": 0.812799043062201, "score_sd_disc": 1.0}]

## Scoring plan (code/s4_score.py; the only S4 access to labels is sx_common.load_meta(), which requires this file's sha256)
1. Unit = egg. Egg score = mean candidate score over all its images (both stages). Primary population: confirmation eggs.
2. Primary statistic per candidate: AUC(egg score, sex), two-sided permutation p (10,000 label permutations, |AUC-0.5|),
   bootstrap 95 % CI over eggs (2,000). Holm correction over the 3 candidates. Success = Holm p < 0.05 for at least one.
3. Secondary: AUC per stage (HH19 images only, HH25 only); side (frozen GMM) vs sex 2x2 table; discovery-egg AUC (not used for
   selection); alignment of each score with grade, stage, Real_ID, lower-quality, image q75 brightness, egg ID and Img_ID order
   (Spearman rho / AUC on confirmation images).
4. LG projection (no labels): frozen transforms applied to our 36 LG eggs (nuisances set to the discovery mean, LG brightness is in
   other units), within-egg side consistency over the time-lapse and the split across eggs, reported only.
5. Interpretation: AUC CI excluding 0.5 with Holm p < 0.05 -> H2 argued; otherwise H2 not supported at the detectable effect
   size (reported with the minimum detectable AUC for n confirmation eggs).
