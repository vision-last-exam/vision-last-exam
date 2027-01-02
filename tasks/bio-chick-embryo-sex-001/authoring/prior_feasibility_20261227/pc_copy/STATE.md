# STATE — 20261214_lsci_sexing (headless Claude PID 1327685, started 2026-12-14 02:40)

## Order of work (blinding)
Sex labels only via sx_common.load_meta(), which refuses unless PREREG.md matches out/prereg_sha256.txt.
Exception: S0 metadata-only audit (label-table columns, file time/size; no image content) ran before the freeze.
PREREG frozen 2026-12-14 05:30:09: PREREG.md sha256 9ccbe2903c4f341eba6cc5023634b6db762cb79fa9c88aa0fbd2ef55d10effc6;
candidates pkl sha256 c5e334e6c2fa592438f4384ded63491bbd6a23dae57e25bacb3c2f716fd4d4f2. All labelled image analyses ran after.

## Data / caches
- Download done, md5 OK (verify.txt ALLDONE 05:13). /tmp/hshen14_sex/data/{HH19,HH25}/{HH19,HH25}/ (+Lower_quality).
- Mahler images: 16-bit PNG 3000x4096 BFI-like, whole egg, FIXED elliptical zero mask; same scale as LG cam 3000.
- caches /tmp/hshen14_sex/cache: {HH19,HH25,LG}_d256 / _n256 (normalised) / _genc; HH*_h512 (heart crop); HH*_age (9 fold models)
- SSL: /tmp/hshen14_sex/ssl/ssl_r18.pt + ssl_r18_emb_{HH19,HH25,LG}_n256.npy (100 ep SimCLR)
- out/mahler_table.npz (build_table.py): per image egg/folder/meta, nuisances (+egg-ID spline), s2 (32 feats), genc, ssl.

## Results so far
- S0: 1251 eggs, 2773 img; 809 eggs both stages; Zenodo CSV == repo CSV (0 mismatches); mtimes = zip export (6 min window), no
  acquisition time. Metadata RF AUC 0.547, perm p 0.02 (egg-ID alone 0.532, p 0.10); logistic 0.50.
- Age model LG CV MAE 3.9 h; Mahler apparent age HH19 79.3 h, HH25 92.5 h.
- S4 (H2): no dip-bimodal direction among 123; top 3 AUC on 500 conf eggs 0.518 [0.469,0.569], 0.517, 0.498; Holm p 1. MDE AUC 0.573.
  LG projection: sides collapse (domain shift), PC1/IC1 track age (rho +-0.79).

- S1 CNN (ResNet18, heart crop 256, 5-fold x2): HH19 AUC 0.575 [0.542,0.609] acc 0.557; HH25 0.592 [0.555,0.630] acc 0.569.
  Block-stratified 0.574/0.588; LR beyond egg-ID spline p<1e-4; leave-batch-out CV 0.556 [0.525,0.588] / 0.569 [0.531,0.606].
  No duplicates across eggs; 1-NN sex agreement at chance. Residual AUC after all S2 features 0.558/0.562.
- S2: 4/72 p<0.05, min q 0.31; CV AUC 0.518 / 0.530. S3: asym_major change d +0.23 [0.11,0.38] q 0.03 (S3 family), 0.07 (S2+S3);
  replicates odd/even ID, weaker in discovery half. Other change CV AUC 0.527. H1b apparent age d -0.03 / -0.11 / gain -0.05 (ns);
  transfer: paired age gain 13.5 h (nominal 24) -> estimator compresses.
- S5: pooled CNN both stages 0.602 [0.569,0.633] acc 0.581 (block-strat 0.603); tabular <= 0.546; ensemble 0.571.
- S6: MDE d 0.17 (HH19)/0.19 (HH25)/0.20 (change) at alpha .05; image-feature test-retest r 0.2-0.48; egg ID decodable from
  images R2 0.73 (genc).
- figs: s0_meta, qc_s2_HH19, s2_forest, s3_change, s4_cand_1..3, s4_lg, roc.

- Codex review (/tmp/hshen14_sex/codex/review.md): headline numbers reproduced exactly; asym_major p=0.00084 (1e6 perms)
  -> q 0.058 (S3) / 0.119 (S2+S3): not significant; OOF tests not full-pipeline -> added full-pipeline permutation null:
  20 retrained HH25 CNNs with permuted labels AUC 0.493 +- 0.027 (max 0.537) vs observed 0.586 (z 3.4, p 1/21).
  Extension to 80 perms stopped at perm21 (another user's mahler_back.py took 17.6 GB on GPU 1; yielded).
- REPORT.md written (Chinese). DONE except outbox copy.

## Running / next (historical)
- s1_cnn.py both 2 30 (task bhb1aomhh) -> out/s1_cnn_both.json
- s5_cnn.py 30 (task b4jsuaa0h) -> out/s5_cnn_oof.npz
- s23_stats.py (task bqfrvi46z) -> out/s2_stats.json, s3_stats.json, tables
- then: s5_tab.py (after s5_cnn), S6 power bounds, figures, REPORT.md (Chinese), Codex review of stats, outbox copy.
