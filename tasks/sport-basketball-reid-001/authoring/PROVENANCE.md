# Source, attribution and local verification

Elton Alencar and Rosiane de Freitas (Universidade Federal do Amazonas), *UVY: a Dataset of Sport User-Generated Videos from YouTube for Multi-Object Tracking Evaluation*, Zenodo dataset DOI [10.5281/zenodo.21303900](https://doi.org/10.5281/zenodo.21303900), Creative Commons Attribution 4.0. The source describes collection of sports videos under Creative Commons CC BY licenses, with automatic detection and manual correction via CVAT. Source members: `UVY/basketball_V04/vid_HqjBrKOjtDM.mp4`, `UVY/basketball_V04/gt/gt.txt`, and accompanying `video_info.txt`. Original video credited as *Fan's Perspective of Stephen Curry Game Winner VS OKC (2016)*, [source video HqjBrKOjtDM](https://youtube.com/watch?v=HqjBrKOjtDM). The original video is not redistributed here. Only cropped still pixels with no audio are supplied. Annotation identity IDs are used only in constructing the grading key. All output crops are derived from source player boxes with upper quarter removed, and potentially overlapping annotated head regions masked. The cropped images exclude spectator stands and obvious faces. Each identity is a local label. Task adaptation licensed CC BY 4.0.

Source hashes (SHA-256):
- video: `497a28f497a66d8bedbc0359363a5571bb7b438297e715811830be3a6b0f1f67`
- annotations: `bb5bd76ca1b3937b77e4e26270abdb1763e84d91b33461a48d254b0428d3c0d0`

## Recovering overlap geometry

The five excerpts sample source frames (start, stride) = (109, 15), (199, 15), (298, 21), (397, 24) and (604, 21). Each has five samples. The truncated identity 6 is excluded in both nine-player excerpts. The ground truth combines 240 native mask unions and their owner sets, 20 two-axis reversal codes, the ten-way identity map from clip 05 to clip 01, 20 chronological snapshot placements, the native geometry of 163 positioned crops and 77 detached crops, and both player identities in every overlap. The 77 detached crops belong to 51 rooted components. The key derives each displacement from the two source crop corners rounded in the original UVY frame. Track IDs link the athletes across the four short gaps within each excerpt and all four gaps between consecutive excerpts.

### How to recover the archive

All 240 images are grayscale JPEG thumbnails, 79 by 97 pixels at quality 94. Every detached crop has lost its position and frame association. The generator recorded each horizontal reflection before resizing and the horizontal and vertical filters and subpixel phases separately. For a candidate native dimension n and thumbnail dimension m, the reference projects luminance onto the column space of the corresponding resize matrix. It divides the squared residual by (m - n) to the power 2.5 to penalize fitting compression artifacts with an excessively fine grid. It compares plausible grids under all nine filter pairs by projecting between the resize subspace and the JPEG quantization intervals in 8 by 8 DCT blocks. Let f be the fraction of thumbnail pixels in a candidate native grid. The grid cost after three iterations is (mean squared residual outside the intervals + 0.0002) times f cubed divided by (1 - f). The additive term penalizes high-dimensional grids that fit JPEG artifacts. The reference pads the image by repeating edge pixels at partial JPEG blocks. The search compares five eighth-pixel grid origins for the half-pixel trim on each axis. It expands from the top ten to the top twenty dimension, phase and filter candidates per axis when the score exceeds 0.00025 or a grid reaches its maximum allowed size.

The two pseudoinverses estimate the native image. A Fourier correlation search compares contrast-normalized residuals across integer displacements in both horizontal orientations. A maximum-weight forest propagates translations and reflections from the positioned crops to the detached crops. This step recovers the whole formation in each snapshot, including players connected only through another detached crop.

### Distinguishing redactions from jerseys

The 240 native crops contain 110 clipped rectangles in 93 images. They cover 19,511 pixels in total after merging intersections. The generator intersects each crop with the central 60% of each neighboring annotation box over the top 22% of the annotated height. It uses UVY categories 1 and 4 and excludes the crop owner. The native mask rectangles come directly from the rounded corners. The export step colors these regions at grayscale level 80. Neighboring body pixels can reach the same gray level.

After inversion the expected intensity inside a mask is 90 in the thumbnail intensity scale. For a native pixel with estimated intensity z, the reference scores mask membership by max(-20, 2.8 - (z - 90)^2 / 2). It finds the maximum-sum rectangle across all possible row intervals using cumulative column sums. If that sum reaches 32 it adds the rectangle and zeroes the scores inside it, up to three times. The test compares the pixel unions after reversing any horizontal mirror. A different rectangle decomposition of the same support costs nothing. The allowance of eight pixels covers clipped slivers such as the one-by-five strip in S08_B.jpg and is smaller than a three-by-three block. Across the archive the recovered support differs by six pixels, five in that strip and one in another crop.

Before computing clothing histograms, the solver uses the estimated support and recovered resize filters to shift each mask toward middle gray. This reduces the contribution of privacy blocks to the clothing comparison. The exported images remain unchanged.

### Resolving three redactions in one crop

The [S16 A crop](../environment/assets/S16_A.jpg) contains three distinct mask regions. A player with an unscaled lower-body crop of width w and height h has a redaction zone at approximately [0.2w, 0.8w) horizontally and [-h/3, -0.04h) vertically relative to that crop origin. Project this rectangle with the recovered displacement, then clip it to A's native 35 by 64 grid. The solver compares each fitted rectangle larger than eight pixels with the projected zones of the other component members. It uses the closest match with every edge less than two pixels away. Other sources receive the outside tag. The independent key derives membership from annotation IDs and the original overlap graph.

| Region in S16 A (left, top, right, bottom) | Crop sharing the frame | Native displacement from A | Clip 01 label |
|---|---|---|---|
| (9, 0, 25, 9) | U10166bf7bf | (+4, +11) | D |
| (27, 3, 35, 19) | U4662431e2b | (+21, +21) | B |
| (0, 27, 25, 44) | Ub914b8ed5b | (-15, +46) | F |

### Reconstructing the timeline

The horizontal coordinates have also lost their common origin. Subtracting the mean of the positioned players removes translation, and the vertical origin is scanline 240. Each snapshot may reverse either or both axes. The archive rounds both coordinates to a grid spaced 50 pixels horizontally and 32 pixels vertically. The solver uses these grid points only to estimate the formation, keeping the measured overlap displacements at the original resolution. For each hypothesis the reference flips just the positioned coordinates, then adds the registered offsets in the original image convention and recenters the complete formation. The opening frames fix the direction of each sequence. The reference jointly selects the order and both axis directions by scoring all four-snapshot paths from each opening frame. For each path it keeps the cheapest prefix ending in each sign and minimizes the sum of one-to-one transition costs over disjoint paths that cover all snapshots. The assignment cost is squared displacement plus 9,000 times the squared descriptor difference. It tracks individuals with extrapolated motion, three vertically stacked bands of luminance histograms and the native box dimensions. Mean track appearance and endpoint motion link the first four excerpts. Descriptor extraction first undoes the linear intensity mapping. With the same registration and no appearance term, the temporal assignment misplaces all four follow-up snapshots of clip 04 and misidentifies the axis code of S03. Weights of 8,000, 9,000 and 10,000 all yield the same source order and directions. The solver reads only the images and proposals.

### Measuring reconstruction of the shared scene

The original grayscale samples come from the UVY source stills, using Pillow's RGB-to-L conversion before resampling. The encoder records the unmirrored 8-bit samples of the detached crops. The verifier excludes all annotated mask regions and uses the original offsets to find pixels visible in at least two crops in a component. The 45,069 evaluated samples count each qualifying detached-crop position once. The prediction uses 1/256 gray-level steps so that rounding the submitted estimate adds at most 1/512 of a level.

A uniformly distributed rounding residual over one intensity step has a standard deviation of 1/sqrt(12), about 0.289 gray levels. The target of 59 dB corresponds to 0.286 levels RMS on the 0–255 scale. Registration lets the solver measure each shared point repeatedly under different scaling and compression errors. A simple average of the inverse-resized measurements yields 51.963 dB. To reproduce that control, in the local solution's radiance function replace the final Bayesian estimate with `restored = initial`, then run the same local entrypoints.

The reference reads the quantized coefficients from each supplied grayscale JPEG. For every connected component it initializes a shared intensity grid by averaging the registered crops. It then projects that grid through each observed mask, reflection, resize operator, intensity mapping and block DCT. It weights coefficient residuals by the inverse of 0.16 + (q/4) squared, where q is the JPEG quantization step, and backprojects the errors into the shared grid. After 20 updates, the solver tests 64 possible alignments of the source still's JPEG block grid on the joint estimate. It selects the alignment where unmasked 8 by 8 blocks have the strongest periodicity at the full-frame quantization intervals. The solution uses an approximate table for the FFmpeg source stills, common to all crops. The aligned coefficients cluster near multiples of those steps. The original and thumbnail grids have different origins and scales.

For each complete block the reference projects the coefficients to those levels and inverts the source transform. It combines this estimate with the joint thumbnail fit using a discrete probability distribution over nearby integer gray levels. The likelihood uses a 0.55-level noise scale for the joint estimate. The prior models rounding at the source, with a small broad tail to allow clipping and color-conversion differences. The posterior mean preserves fractional values. Partial blocks retain the joint estimate. This gives an RMS error of 0.275 gray levels. The solution uses only public files. The verifier takes its target samples and geometry from the separate source-derived key.

### Matching through the 111-frame gap

The last sample of clip 04 is source frame 493. Clip 05 starts at 604. Track IDs from the original annotations establish the final lineup independently of the image comparisons. The reference pools the last five available observations per player before the gap and the five observations per player after it. It compares four horizontal bands of 16-bin luminance histograms using a one-to-one assignment.

One contrast feature resolves a three-way ambiguity in this assignment. The public crop `U8fddd92df6.jpg` shows a two-digit marking on a dark jersey in its upper band. The reference uses the rectangle [35,67) by [0,20) as a template and searches the upper parts of all 50 final-clip images at three horizontal and three vertical scales, in both horizontal orientations. The strongest normalized correlation is 0.913 at `U0c2b0ea652.jpg`. The next crop scores 0.739. Extending the reference rectangle by two or four pixels on its sides and bottom keeps the same winner. In S15 the [first crop](../environment/assets/U8fddd92df6.jpg) is mirrored and displaced (+37, -24) from root A. In S14 the [second crop](../environment/assets/U0c2b0ea652.jpg) is unmirrored and displaced (-24, +44) from root C. The first belongs to clip 01 player B and the second to clip 05 player A. This establishes A to B across the two opening lineups. The remaining assignment uses the appearance profiles.

Run `python authoring/compare_order.py` from the task directory to reproduce both ablations and the template search. Removing the jersey constraint lets all ten profiles compete in the same assignment. The unconstrained assignment misassigns the opening identities A, B and F of clip 05. A single incorrect reflection, one incorrect resampling kernel, a one-pixel shift in a displacement or a swap of the two identities in one overlap earns zero.

### Local entrypoints
```sh
mkdir -p /tmp/basket-reference /tmp/basket-logs
cp -a environment/assets /tmp/basket-reference/assets
VLE_WORKSPACE_DIR=/tmp/basket-reference bash solution/solve.sh
VLE_WORKSPACE_DIR=/tmp/basket-reference VLE_LOG_DIR=/tmp/basket-logs bash tests/test.sh
```

## Separating footage ambiguity from thumbnail processing

**The same five players (A, B, C, F and H) are misassigned across all five histogram settings on the native crops, before the task applies resizing or JPEG compression.** The control supplies the true tracks and frame order, leaving only the identity assignment across a 111-frame gap. These five mismatches persist on the encoded thumbnails as well. A spatial cue lost in the histograms is the two-digit jersey marking visible across the gap.

The gap from source frame 493 to 604 changes the formation. To isolate this particular association problem, give the control the true within-clip tracks, order and orientations. It must still link the ten tracks in the final clip to the earlier lineup. For each player, compare the last five available earlier crops with the five final crops. Use the central 14/24 of each crop's width, split it into horizontal bands and average the square roots of the normalized intensity histograms. Match the two sets by minimum total squared distance.

The native condition uses grayscale pixels from before the task's mirroring, subpixel trimming, resizing, contrast remapping and JPEG encoding. The thumbnail condition undoes mirroring and the linear intensity map. Both keep the privacy masks and use the same descriptor directly on each pixel grid. As a provenance check, the control regenerates all 240 packaged JPEGs byte for byte.

| Horizontal bands | Intensity bins | Mismatched final tracks on native crops | Mismatched final tracks on thumbnails |
|---:|---:|---|---|
| 4 | 16 | A, B, C, F, H, U7e408d36ad | A, B, C, F, H, U7e408d36ad |
| 4 | 8 | A, B, C, F, H, U7e408d36ad | A, B, C, F, H, U7e408d36ad |
| 4 | 32 | A, B, C, F, H | A, B, C, F, H |
| 3 | 16 | A, B, C, F, H | A, B, C, F, H, U7e408d36ad |
| 5 | 16 | A, B, C, F, H | A, B, C, F, H, U7e408d36ad |

The native errors for A, B, C, F and H persist across all settings. This isolates a limitation of band histograms on the actual footage. The jersey comparison above supplies a spatial cue that these histograms discard. The earlier reference ablation additionally reconstructs and resizes each crop before extracting its descriptor, so it uses a different pixel grid.

To reproduce, follow [the regeneration steps](provenance/README.md) through `archive.py` and retain that intermediate task directory before running `overlap.py`. From the submitted task directory run `python authoring/native_control.py /path/to/intermediate/sport-basketball-reid-001` with the pinned dependencies. The raw frames and unencoded crops stay local.

## Verifier diagnostics

Run `python authoring/check_invalid.py` to exercise nested arrays and objects at depth 5,000, duplicate keys and missing files. Each case starts with empty output paths and must produce a fresh report and zero reward. For any saved submissions, run `python authoring/components.py path/to/answer.json` with one or more paths. The diagnostic uses the packaged scoring functions and verifies that the component totals equal the verifier's report.
