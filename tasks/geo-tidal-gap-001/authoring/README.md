# Measure a gap in a tidal channel from wind waves and foam

[PR #598](https://github.com/vision-last-exam/vision-last-exam/pull/598) estimates ice deformation from satellite maps. The river atlas in [PR #394](https://github.com/vision-last-exam/vision-last-exam/pull/394) relies on static crossings. The two patches here have no common pixels and no fixed surveyed landmarks. Two processes in the same water carry different information about a single missing displacement.

[Dolcetti, Winsemius and Peña-Haro](https://doi.org/10.5281/zenodo.21309008), B2 overhead movie from the Breskens tidal channel, MIT according to the deposit. The research group provided a rectified recording and a separate metric coordinate table. The score uses the table and the crop locations. No image-derived velocity, assumed wave speed or manual tracing determines the answer.

Estimate the intrinsic curvature of the two Doppler-shifted gravity-wave branches in the three-dimensional spectrum to recover metres per pixel. Fit the drifting bright tracer signal separately. Inspect vertical strips that face the gap as row-by-time images. Stepping inward on either side adds to the travel time, so shearing and stacking the strip correlation maps at the tracer speed reinforces one crossing. Convert the resulting centre spacing and transverse offset to metres. Two blind solves instead inferred the pixel shift from the spatially varying interpolation pattern of the source rectification. They too needed a physical scale.

## Field geometry

Run `python3 authoring/recompute.py DIR` on the archived videos directory with NumPy and OpenCV. It reads the 960 pairs from B2.mp4, compares them to channel.mp4 and averages the four central pixel coordinates for each patch in B2_ortho_coord.csv. The local coordinate grid has 1,159 rows while the encoded frame has 1,158. Any common one-row shift cancels in this difference. Local table y increases upwards, image y downwards. Use the metric coordinates themselves, whose pitch is 0.030 m. The comment labelling 0.03 as centimetres in the associated analysis notebook is inconsistent with the coordinate increments.

B2 is the wind-wave recording. B1, dominated by floating material, was examined separately. We inspected the wave spectra before drawing the hidden geometry. We drew an integer edge gap uniformly from 64 through 144 pixels and a signed row offset uniformly from −96 through 96 before fitting the displacement. There was one draw. See draw.json for the two crop origins. We also tried expanded margins in development without moving the centres. The supplied panels use the initial 224-pixel width. No frame interpolation, simulated wave or added marker is present.

The centre offset is (365, −25) pixels or (10.95, −0.75) m. A 0.45 m disk corresponds to 15 pixels at the measured pitch. This is a shared two-dimensional allowance, roughly four percent of the baseline. Even if the pitch is granted, any fixed guess under the independent integer draw covers at most 709 lattice positions out of 15,633 for a grid-centred guess. For an arbitrary continuous guess, cover each accepted lattice point with its disjoint unit square. The union lies inside a disk of radius 15 + √2/2, giving an upper bound below five percent.

## Recovery and checks

Run `python3 authoring/controls.py`. The strongest crests run against the drift. The supplied method estimates 0.03068 m per pixel from the dispersion relation, with an apparent streamwise drift of 14.52 pixels per second. Concentrating on bright material in smaller windows gives 12.31 pixels per second. Using the former speed for tracking fails at all four wave bands. A strip offset of zero also fails even with the correct transverse separation.

The reference predicts (10.862, −0.982) m, an error of 0.248 m. The four wave bands crossed with four brightness cuts give 16/16 passes at errors between 0.238 and 0.359 m. Varying strip width and normalization gives 9/12, including a wrong peak more than four metres away. The parameters were developed on this recording. Fitting the bright component over the whole panel instead of local windows can lock onto wave motion. The thresholds should not be interpreted as uncertainty bounds for a new river.
## Check against the withheld strip

Run `python3 authoring/short_baselines.py DIR` on the same source directory. This diagnostic extends the rows symmetrically to 352 pixels as well as opening up the gap. It has access to extra pixels. It is separate from the public solver. On each side average five columns. At separations of 18, 26, 34, 50 and 82 pixels, the best correlations occur after 36, 60, 72, 113 and 182 frames respectively, with row shifts of 24 to 28 pixels. Fitting distance against time through zero on these five points predicts a 324-frame delay at the original 146-pixel strip-centre distance. The observed delays need not be exactly linear in turbulent water.

The largest single-strip peak at 146 pixels occurs at 252 frames and −5 rows. The runner-up is at 345 frames and +27 rows, consistent with the short crossings in both dimensions. The row lag from a downstream tracer is roughly the negative of the crop-origin shift, plus any transverse drift. This is evidence against accepting the strongest isolated correlation. The check is not an independent recording.

In a separate decode of all 960 frame pairs the per-frame mean absolute difference between original green and the supplied compressed channel ranges from 0.85 to 1.77 grey levels. The median is 1.27.

## A counterexample to confident feature matching

Trial A found a tight feature consensus with a sensible velocity and nearly correct scale but a displacement intercept of (332.9, −12.37) pixels. From its saved matches, 50 lie within 4 pixels of the model rounded in its notes. Of these, 49 start below row 55 (larger row index), between rows 68.17 and 73.86. The remaining one starts at row 46.14. The 49 reproduce the reported residuals of 1.35 and 0.78 pixels. There are only seven distinct observation times on the left and sixteen on the right. They are repeated observations of a small region.

Run `python3 authoring/check_cluster.py DIR` with the original videos directory. The corresponding measurements in cluster.json are delay, two components of left minus right, left and right times in seconds, and two coordinates in each crop. Follow the two apparent matches independently through the withheld water by local normalized correlation on motion-compensated one-second medians. Over eighteen seconds the median separation is 24 to 28.5 pixels horizontally and 10 to 14 pixels vertically in four window sizes. This supports an association between neighbouring structures. The diagnostic can itself drift and does not establish identity of individual foam particles. None of the matches, fitted velocities or correlations is used as ground truth.

## Resampling as another way across the gap

The source rectification leaves a changing interpolation pattern. This is a legitimate image clue present before task preparation. Two successful solvers found it independently. Neither needed to follow any tracer. Both still estimated the missing physical scale by wave dispersion.

Run `python3 authoring/check_simple.py`. Even granting the true scale and the narrower support of the hidden draw, ordinary circular registration has mixed results. Compare the temporal mean, log variance and the log mean square of each spatial second difference. Use either the raw field or its residual after Gaussian smoothing with sigma 4 pixels. Vary the exponent of cross-spectrum normalization from zero to one in steps of 0.5. One of these 24 combinations passes, with error 0.095 m. The median is 1.670 m. The successful case is unnormalized correlation of high-passed log variance. Investigating it after the fact, five of eight filter widths pass on the full movie. At the original width neither half, none of the four quarters and none of the eight eighths passes. The overlapping diagnostics are not independent trials.

The more successful approach followed how the local resampling frequencies change across the two panels. Trial D recorded local gradients of phase using 57-pixel tapered windows on a 16-pixel stride on log energy of second differences after removing slow variation and block harmonics. Its peak search used a preliminary displacement estimate. The file local_waves.csv holds 473 measurements with panel, derivative direction, local x and y and the two frequency components. Run `python3 authoring/check_grid.py` to fit a phase polynomial per direction with a common panel shift. Degrees two to four, the entire sample or either checkerboard half, and three different starts give horizontal offsets between 366.49 and 368.56 pixels, vertical offsets between −24.18 and −21.10. This check reuses the trial measurements. It does not test the initial identification of the spectral ridges. In particular, a good displacement in pixels alone is not a metric answer.


## Frontier model self-evaluation

Separate Codex sessions received only the task instructions and assets. Each had a network-denied shell with Python, OpenCV, NumPy, SciPy and FFmpeg. Web search was disabled by instruction (web_search = 0). All attempts were graded after submission. Both models belong to the same family.

- GPT-6 Astra, run 1, reward 0. Estimated scale near 0.030 m/pixel from gravity-capillary dispersion. Used persistent bright features. The selected 49 matches had internal coordinate residuals of 1.35 and 0.78 pixels, but the estimated metric displacement missed by 1.04 m.
- GPT-6.2 Astra, run 1, reward 1. Inferred the pixel separation (365,-25) from two resampling phase systems aligned to within 0.04 cycles. Estimated 0.03025 m/px from ripple dispersion.
- GPT-6 Astra, run 2, reward 1. Associated four drifting features for a displacement of about (362, -30) px with three-pixel scatter. Gravity-capillary dispersion estimated the scale at 0.0305 m/px.
- GPT-6.2 Astra, run 2, reward 1. Estimated an offset near 367 pixels right and 24 up from the resampling structure. Recovered a 6.76 m view width by gravity-capillary wave dispersion. Separate fits gave 6.72 and 6.81 metres. Error 0.131 m.
