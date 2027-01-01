## Archive and trial design

This is a reconstruction of a laboratory archive link. The experiment is described in [Lin et al.](https://doi.org/10.1029/2019JB019296), especially Table 1, the imaging methods and the velocity profiles. S2 contains twelve overhead films of impact and emplacement and twelve side films of the same designs. Their suffixes differ. Do not assume a common clock or identical breakage in the side films. S1 lists 22 velocity series. Take one per released overhead trial using the corresponding physical deposit in S3, as checked below. This leaves exactly twelve profiles. No video was removed based on the fit. The flags summarize the two kinds of pre-cut surfaces in the study, with no longitudinal count.

The tab and the first row inside S1 both say 0.2 s. The archive landing page says 0.1 s. We use the series as released and make no requirement to recover this time. The nominal film phase is a search interval. Frame numbers below are zero-based in each individual overhead file. The profile letters follow the identifiers of the corresponding S3 deposits in S1. The speeds themselves are image-derived PIV measurements, not a second motion sensor.

| Run | Overhead | Side | S1 column | Letter | Structural observation |
| --- | --- | --- | --- | --- | --- |
| 01 | D10-1 | D10-3 | R | I | One cross-cut before crushing. Intact thickness on each side. |
| 02 | D2-1 | D2-4 | D | F | Two superposed slabs separate along the slope. |
| 03 | D6-1 | D6-3 | K | H | Oblique transverse planes visible even on approach. |
| 04 | D11-1 | D11-3 | T | B | Longitudinal lanes in plan and stacked pieces from the side. |
| 05 | D12-1 | D12-3 | V | G | A transverse junction visible in plan and a second layer sliding above the bed. |
| 06 | D9-2 | D9-3 | Q | D | Side-by-side elongated pieces. No preparatory layering or front/back split. |
| 07 | D8-1 | D8-3 | O | A | Slanting end faces that separate before impact. |
| 08 | D5-1 | D5-3 | J | C | A grid in plan and several thickness levels moving past each other. |
| 09 | D3-1 | D3-3 | G | K | Three layers on approach. Cracks open on landing. |
| 10 | D7-1 | D7-3 | N | E | Short successive segments with square cuts. |
| 11 | D1-1 | D1-3 | B | J | One unbroken block entering the transition. |
| 12 | D4-1 | D4-3 | H | L | Multiple lanes with successive lengths, and layers sliding apart. |

### Checking a numbering discrepancy across releases

The film **D7-1.avi** corresponds geometrically to **D7-2** in the final survey archive. We keep the original source names. There is no claim about why the naming differs.

* In the penultimate frame, three conspicuous blocks at the start of the horizontal bed include a close, staggered lower pair and a separate upper piece. D7-2 has this arrangement as well as the very small outliers at the bottom. D7-1 has a different group and more large pieces far down the bed.
* Compare each late frame with **all 34 independent S3 colour orthophotos**, which the agent never sees. In physical coordinates, maximize correlation of local brightness residuals across translations at four adjacent magnifications. For 11 films the same-name image wins. For the remaining film D7-2 scores 0.819, the next best photograph 0.148 and D7-1 only 0.117. Over all films every winning score is above 0.81 and every runner-up below 0.22. This check uses no height matching or velocities.
* S1 also lists two candidate D7 trials. At a 19-pixel flow window the best speed fit for the two complete profiles gives 0.169 m/s for column M (D7-1) and 0.127 m/s for column N (D7-2). N is preferred across four flow windows and four band choices each, estimating the time separately. The profile for this film is thus N. Direct matching of all repeated profiles by unconstrained flow error alone would give other disagreements in the corpus. The photographs fix which repeats were filmed.
* The earlier development variant joined by the film name directly and did not use S3. Its D7 link is superseded. No film has been dropped and the correction is determined by the source evidence.

## Evidence available to a solver

Read the arrangement before impact, then follow the opening joints to distinguish planes from new fractures. The layer flag is present on runs 2, 4, 5, 8, 9 and 12. The transverse flag belongs to 1, 3, 5, 7, 8, 10 and 12. The two descriptors still leave 2! × 3! × 4! × 3! = 1,728 possible ledgers.

Estimate longitudinal motion between neighbouring plan tiles with dense optical flow. Compare with a narrow band around the centre, not a global outline or a single tracked particle. A fragment may stop almost completely while another is still travelling. The samples of a profile describe where these motion regimes occur **together**. Compare the observed shape to the measured series at two-pixel steps. Exclude blanks and retain true zero speeds. Treat the per-pair conversion as a positive fitted gain to absorb spatial and temporal averaging and the difference between surface flow and measured speed. There is no arbitrary shift, rescaling of x or reordering of samples.

For each run and profile, minimize the RMS discrepancy over nearby centre traces and frame pairs. Disallow incompatible pre-impact structures. Then find the minimum-cost bijection. The implementation includes the two sets of visual readings as explicit inputs to the computation. No source trial identifiers or letter assignments enter it.

The recovered profile labels in film order are **IFHBGDACKEJL**. Their midpoint frames are 206, 166, 206, 202, 194, 190, 174, 186, 186, 210, 182 and 162. These are fit estimates. The mean of the individual RMS values is 0.16958 m/s. The closest different mapping, HFIBGDACKEJL, exchanges runs 01 and 03 and gives 0.17172 m/s. In the impact sheets the former has a single transverse cut, the latter shows a sequence of oblique faces. Preserve the differences in the motion patterns after these cuts open.

### Reconnecting to survey space

The deposit models come from a different imaging system and measure height. The terminal frame has dust streaks and intensity changes inside the rocks. The boundary directions of large pieces offer more stable landmarks than absolute brightness. Reduce the movie frame by two to bring pixels to the nominal 3 mm survey pitch. Form smoothed outer products of intensity gradients in the two images to compare local edges without assuming they have the same polarity. Use the initial 675 mm of bed and central 420 mm from the height raster as a template, search the frame for the best offset and maximize total agreement with no duplicate map.

For runs 01–12 this gives **4, 10, 12, 5, 23, 25, 15, 7, 6, 14, 16, 11**. In particular map 14 has the three-block arrangement of run 10. Inverting the profile labels and looking up the map gives **[15, 5, 7, 25, 14, 10, 23, 12, 4, 16, 6, 11]** for A–L. The archived orthophotos are not used for this inference.

### Checks and limitations

The film-to-height step is much easier than the film-to-speed step. Camera resize factors from 0.47 through 0.54 at steps of 0.01 preserve all twelve map links. A scale of 0.46 misses two. Plain gradient magnitude also succeeds at half size. A common binary threshold fails. Neither surface matching nor a list of the pre-existing cuts gives the profile labels alone.

With the 19-pixel flow window, a common time puts E and A on the wrong runs. Keeping only the layer flag gives IFHGBDACKEJL, only the transverse flag GFHBIDACKEJL, neither GFHIBDACKEJL. A fixed speed conversion also fails. With separate times and fitted gains, 13 of 16 centre-band and smoothing settings at window 19 give the full correct sequence, and 14 of 16 at window 15. Some larger windows flip runs 01 and 03. These are in-archive sensitivity checks. The experiment was not designed to identify repeats by flow alone.

### Reproduce

Use the [open archive](https://doi.org/10.5281/zenodo.3685912). Place Dataset S1.xlsx and all extracted S2 and S3 files under SOURCE. The source recheck compares the complete original spreadsheet columns, 576 video frames and every reduced topographic cell. OpenCV 5.0 and Pillow 11.3 with a matching WebP codec were used for building and byte checks. The task image uses OpenCV 4.12. The first argument to confirm.py is the workbook directory and the second covers the extracted videos and heights.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE SOURCE
    python authoring/photo_check.py SOURCE
    python authoring/d7.py SOURCE
    python solution/infer.py environment/assets
    python authoring/audit.py environment/assets
