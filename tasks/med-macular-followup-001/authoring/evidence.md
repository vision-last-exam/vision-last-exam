# Visit pairing audit

## Evidence independent of registration

The [original registration study](https://doi.org/10.1016/j.compbiomed.2021.104529) addresses cross-modal registration. This task adds linkage across visits. The [data deposit](https://zenodo.org/records/24341396) specifies 86 eye-visit cases and two flow fields per case. The accompanying README defines the subject folder, visit and eye codes. We use the subset labelled ENF. There are 55 such acquisitions, including the two visits of this eye. Participants are never named. The key is the **same eye and visit**, not the eye alone.

To reproduce the export with Python 3.11 and Pillow, extract Dataset_FA_OCTA.zip and run `python rebuild.py /path/to/extracted /tmp/new-task 3` with a fresh output directory. The source file for A is `images/3/AGF INICIAL ENF.png`. Its same-key field is `images/3/INICIAL 3X3 SUPERF ENF.png`. The second acquisition is FINAL. Its dye image is withheld from this task. Source member CRCs were checked against the ZIP directory. An OpenCV pass decoded the original pixels separately, matched them by pixel hashes to the shuffled files and joined the directory keys with categories.csv. All 55 distinct fields matched one-to-one. During authoring both dye images matched after blanking only the bottom-left off-retina scales. Only A was exported for this version. The two keys yield A → 22 and B → 19. No segmentation, diagnosis or model answer defines the target.

## Recovering the single visit from the shipped observations

With NumPy and OpenCV, in a scratch folder run `python /path/to/authoring/residual.py /path/to/environment/assets`. This analysis never opens dye_B.png. A coarse vessel-direction search using A alone ranks 19 first (0.51642), 22 second (0.49198), and 20 third (0.40054). It then fits the two leading fields independently. A genuine local match should not require neighboring branches to slide in inconsistent directions. For the same local processing choices on each field, measure the median residual displacement around a shared similarity fit. Vary smoothing (1.25, 1.75, 2.25), neighborhood width (44 through 88 by fours) and maximum search offset (10, 14, 18). Field 22 has smaller residuals for 99 of these 108 correlated settings. The median over settings is 2.141 pixels for 22 versus 3.125 for 19. Thus B provides corroborating image evidence independent of that single-reference fit. Neither the parameter votes nor the discovery procedure set the answer.

The earlier two-reference version supplied the second dye image as well. It was solved. The current task models the missing-record setting in which only the index angiogram survives. The other angiogram is useful to audit the label separately. When compared jointly to the two flow scans, both available dye visits confirmed the same assignment across 15 tested smoothing and region choices. That second image is not read by the single-reference reconstruction or the oracle.

## Controls

The only scored quantity is an integer. Random success is 1/55. Conditional on already identifying the two scans from this eye, random selection between them succeeds half the time. A fixed first-index guess, choosing either extreme file size, standard gray-level or high-pass template matching, and ORB/SIFT ratio tests with geometric consensus at ratios 0.72, 0.82 and 0.90 do not recover the target on their own. This limited screen makes no claim about all possible algorithms. There are no sidecar records in the workspace.

This differs from retinal OCT fluid segmentation and crossing traces, CT/MR plane localization and changing the projection of a coronary angiogram. The most convincing alternative here is the **same eye from a different visit**. There are no batches of independently scored structures.


## Reproduction notes

Run the auxiliary scripts in a separate scratch directory with Python 3.11 and OpenCV 5.0.0 with NumPy. The search uses no archive identifiers. The two transforms are fitted independently. The local measurements are correlated sensitivity checks, not 108 independent patients. Use `python /path/to/authoring/shortcut.py /path/to/environment/assets` to reproduce the single-image baseline probes.
