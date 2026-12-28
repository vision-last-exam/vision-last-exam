# Proof-stack attribution

## Record and reproduction

The [Internet Archive item](https://archive.org/details/handbookofmathem00abra) is the May 1968 seventh printing of NBS Applied Mathematics Series 55. The material is confined to US Government numerical printing, not third-party illustrations. See `NOTICE` for publication credits, rights and the status of the flat reproductions. Internet Archive's nominal sampling is 386 ppi. No faces, headings, folios, formulas or complete table values are supplied.

Place `0161.jp2`, `0163.jp2`, `0164.jp2`, `0165.jp2` in a cache outside the task. Each URL is `https://archive.org/download/handbookofmathem00abra/handbookofmathem00abra_jp2.zip/handbookofmathem00abra_jp2%2Fhandbookofmathem00abra_NNNN.jp2` with the four-digit leaf index substituted. `build.py` pins all four SHA-256 values and all 20 native origins in `RECORDS`. Neither script makes network requests.

Use Python 3.12 with NumPy 2.2.6, SciPy 1.15.3 and Pillow 11.2.1 (OpenJPEG 2.5.3 for rebuilding). From this task directory, set `cache` to the directory above and run:

```sh
out=$(mktemp -d)
python -B authoring/build.py --cache "$cache" --out "$out"
diff -r environment/assets "$out/environment/assets"
cmp tests/gt.json "$out/tests/gt.json"
python -B authoring/check.py
```

Two separate builds yielded byte-identical copies of the 20 PNGs (615,755 bytes total) and the JSON log. The last command needs only the task, not the cache.

## What is real and what is controlled

On printed pages 143, 145, 146 and 147, use the cosine column of Table 4.6. In each page's first 50 entries the integer, decimal point and first fractional place all read `0.9`. Cut consecutive groups of ten, preserving the extra leading between the two five-row groups. Each origin `(x,y)` in the build indexes a 96 by 534 rectangle, right/down from the top left of the decoded full page. Columns `[6,85)` pass through the aperture. The rest is clear. A clipped linear contrast curve maps grayscale 170 and above to clear film and 35 and below to the heaviest ink. This suppresses paper texture and faint reverse-side traces. No digit synthesis, character recognition, calculated table entries, added registration marks or secret modulation. Variation comes from different physical impressions **and** the original page imaging, including JP2 coding; this is not an attribution to a particular printing machine.

The controlled part tests whether different reproductions of nominally identical print can be traced through a sequence of superimposed proofs when no original is available for comparison. It is a simulated contact printer, not a claim about NBS printing practice. Treat the strips as neutral-density positives in a four-slot pin jig under a collimated beam. At 386 samples/inch, a pitch is about 65.8 micrometres; 0.25 mm between planes and an effective internal ray angle of about 14.7 degrees give a one-pitch step. Use the exact digital step, with offsets −1, 0, 1, 2 and no wrap of ink. Straight rays neglect scattering and interreflections. Transmission through successive absorbers multiplies: each film contributes optical depth up to 0.68, leaving about half the light at its darkest and about 6.6% through four dark cores. A Gaussian optical spread of sigma 0.55 pixel precedes linear readout (black 3, clear 251), independent Gaussian read noise of sigma 1.35 levels, rounding and clipping. These are controlled parameters, not calibration claims about the archival camera.

An exposure schedule is drawn without reading pixel values. Each film visits each slot once. Each pair of proofs meets in at most one film, to test attribution without the confound of repeated subassemblies. Randomized minimum-cost matchings extend the schedule subject to the exclusion rule; unsuccessful partial schedules restart. `record` assigns actual crop IDs; `labels` independently shuffles exposure names. `ledger` records the ordered four proof numbers per film **before rendering**. The inverse indexing `order` then loads each proof by its four original crop IDs. Thus labels come from full-record membership and physical placement, never the decoder, a screen reading or a model. The original crops and their schedule uniquely determine the log.

## Evidence and difficulty

The distinctive feature is the *same edge irregularity embedded in four different mixtures* at one-pixel steps. Of 185,740 rays encountering at least one ink core (normalized density above 0.5), 118,344 encounter multiple cores and 24,539 encounter four. Even an enlarged page shows only one merged string. A reader has to distinguish systematic type shape from small thickness and displacement variations of unknown origin, at three relative lags, among 190 image pairs. The 200 visible lines yield no distinguishing transcription. This is a perceptual difficulty argument, not a timed human study.

Human review locations, zero-based `(x,y)` from the top left. Compare with the mean of all proofs at the same coordinate, not with an unexposed master:

- `P06.png`: fourth line, top of the decimal point near `(37,175)` (189 against 229.7). Check that the change is confined to the stroke and not a line label.
- `P11.png`: first zero, inner right wall near `(23,16)` (238 against 180.4). Zoom the counter to see how little this changes the nominal reading.
- `P17.png`: ninth line, nine near `(73,453)` (164 against 102.8). Inspect the gray transition, then compare adjacent rows. None of these isolated spots specifies a film.

`solution/solve.py` converts light to approximate optical density, takes a horizontal high-pass residual and subtracts the ensemble mean shape at every pixel. Whitening across proofs suppresses broad modes such as weight and scan alignment. The three directed lag products compare only overlapping columns. Every ordered quartet of distinct proofs receives the sum of its six corresponding pair scores. One quartet represents a possible film history, not a class learned from examples. Maximize total evidence with one use per slot per proof and at most one use of each unordered proof pair. The linear relaxation yields an integral optimum on these pixels. The initial local shortlist is only an acceleration: the dual check prices **all 116,280** ordered quartets, adding improving columns.

The offline control separately bounds the score of *every other legal registry*. A different registry must replace at least two histories because each slot column is a permutation. Limit the number retained to at most 18, relax integrality and use the dual upper bound including 20 times any positive residual pricing error. The true score is 21.79778 and the upper bound for alternatives is below 21.52827. This certifies uniqueness for the measured visual statistic, not arbitrary latent images or all possible noise realizations. Independent pixel subsets give the same unique winner: rows `[0,260)` and `[260,534)` have gaps above 0.084 and 0.197; columns `[0,50)` and `[50,96)` above 0.206 and 0.112. Additional seeded independent −1/0/+1 gray-level perturbations retain a gap above 0.253. PNG introduces no further lossy coding; no temporal sampling or subpixel position is graded. The requested IDs are exact.

`authoring/check.py` runs the executable oracle and verifier. Native oracle and reordered JSON scored 1, nop and 51 malformed or wrong submissions scored 0. Three independent maximum-weight bijections recovered 32/60 placements; separate best six-link histories 30/60 (9/20 complete); taking the modal LP row without pair exclusion 38/60 and without whitening 27/60. Reversing the light direction, shuffling labels and replacing the impressions with common mean type plus fresh noise each yielded zero complete histories. Every control failed the verifier, including a legal cyclic design without images. Three independently guessed permutations have success probability `1/(20!)^3`. Even given an unlabeled schedule, under uniform file relabeling the A-to-B permutation has neither fixed points nor two-cycles (the latter would repeat a pair). Its first two successors from any fixed label alone give 19 × 18 equiprobable ordered possibilities, an upper bound of 1/342 on blind success.

## Nearby work

`comm-paper-impressions-001` transcribes relief; `forensics-ballistics-match-001` uses labeled exemplars. Here there is no relief, transcription or exposed reference. A separate same-volume project `forensics-gutter-showthrough-001` used different leaves, Table 4.4, and diffuse reverse-side transmission to identify a numerical field; this task needs no reverse side, pagination or evaluation of functions. The decisive structure is repeated front-side ownership under a depth-dependent displacement, not [intra-image copy-move localization](https://github.com/vision-last-exam/vision-last-exam/pull/303), [shred assembly](https://github.com/vision-last-exam/vision-last-exam/pull/98), [ink chemistry](https://github.com/vision-last-exam/vision-last-exam/pull/206), [undertext](https://github.com/vision-last-exam/vision-last-exam/pull/271), [a coded halftone](https://github.com/vision-last-exam/vision-last-exam/pull/236) or [article continuation](https://github.com/vision-last-exam/vision-last-exam/pull/349).
