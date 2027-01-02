# Cross-map registration

CornOrb 20542091. Four bilateral keratoconus examinations with absolute astigmatism at least four dioptres in each eye. The instrument table and acquisition IDs give the exact bijections independently of visual similarity. No labels were predicted by a model. A fixed centred sampling grid at 0.075 mm intervals uses a median of saturated pixels over 13 by 13 windows followed by a three-sample median filter. This attenuates grid lines and removes numeric labels. The common field is normalized using the source grid pitch (one tenth of frame width per mm). Image spectra are qualitative. Match ectatic protrusions and saddle orientations, then check the thinnest point, relative thickness and axes against the instrument records. Pairwise ambiguity still needs review.

Second version. Identical exclusion regions across all 32 panels remove missing-data fingerprints. Separate curvature and thickness permutations require independent structure matching. The common aperture has radius 2.775 mm. A vote from acquisition metadata alone cannot identify any shuffled file. These are the same eyes as in the development run, not an independent cohort.

## Source checks

Use Python 3.12, Pillow, NumPy and SciPy. Place the extracted PNG maps together, named by patient code, side and map type separated by underscores. A fully excluded window may produce an expected all-NaN warning.

```sh
python authoring/replay.py /path/to/maps /path/to/measurements.csv
```

## Blind pilot and ambiguity checks

The pilot scored exact acquisition matches. It does not test keratoconus classification. A uniform guess at one full eight-way permutation succeeds with probability 1/40,320. Three independent permutations give 1/(40,320 cubed). Neither the statement-only identity assignment nor matching image byte-size ranks with identity record order passed. All 32 sampled panels have identical exclusion masks. For each of the anterior and posterior maps, normalized pixel correlation using red, blue, red minus blue, hue or brightness with global matching recovered at most one of eight simultaneous K and P matches. These controls do not exclude every shortcut.

GPT-6.3 Astra solved all eight eyes. The seven computation steps replayed with matching standard output in a fresh offline solver container. The solve used ordered display colours and a fitted anterior surface to evaluate relative radial slope against the curvature pattern, correcting for nuisance trends. A full assignment can discriminate between nearby meridians better than assigning the nearest reported angle separately. The solver's final three-decimal curvature residual matrix is in `pilot-residuals.csv` with rows E1 to E8 and columns K1 to K8. Lower is better. The best joint cost was 3.104. The second best was 3.220 and exchanged E3 and E5. Their 0.116 difference exceeds the maximum 0.008 uncertainty from comparing two eight-entry sums rounded to three decimals. This establishes uniqueness under that fitted cost, without establishing uniqueness for every reconstruction method.

GPT-6.1 Sol and Gemini-4-Neon both exchanged these two K panels while getting every P and R assignment right. A separate exploratory hue-based approximation in `radial.py` reproduced all curvature assignments for only one of twelve polynomial order and aperture settings. Its purpose is to assess sensitivity, with no use in grading or case selection. No scoring changes, reordering or sample exclusion followed this analysis. Robust visual identifiability still requires independent review. Run the optional diagnostic with NumPy, SciPy and OpenCV from the task root.
