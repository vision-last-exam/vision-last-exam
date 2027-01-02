# Restoring two overlapping outages

## What changed

The [review of #601](https://github.com/vision-last-exam/vision-last-exam/pull/601#issuecomment-8244268382) found the moving-camera interpolation task saturated. Both old answers passed on replay. Here no target image remains after the cut, and the rest of the rally cannot be seen in stereo throughout.

During development, an easier version of this new task supplied A in full. All four blind trials passed with 4.91–5.20 px RMS. The current version also withholds two seconds of A spanning both contacts during the attack. Only B sees the complete play. The time grid, reference and pooled tolerance are unchanged. The earlier trials are excluded from the current scores.

## Source and ground truth

Use [VolliQ v2](https://www.kaggle.com/datasets/nhwanigasingha/volliq-multiangle-volleyball-dataset/versions/2) and see NOTICE for terms. From `volliq/M1/AN0k/frames/frame_NNNN.jpg` encode the following inclusive ranges at native resolution. Each clip uses its own x264 encode at CRF 17 with 4:2:0 chroma. The source stills have no audio. No encoded frame spans an outage.

| File | Camera | Source indices | Camera timeline |
| --- | --- | --- | --- |
| A1.mp4 | AN01 | 284–403 | 0–119 |
| A2.mp4 | AN01 | 464–495 | 180–211 |
| B.mp4 | AN02 | 284–495 | 0–211 |
| C.mp4 | AN03 | 284–375 | 0–91 |

The metadata duration is the full B timeline. The camera offsets are present in the source. The outages come from withholding ranges of real images. Wide match views incidentally show faces. Player motion matters for interpreting contact. No identity or facial judgment is requested.

Run `python authoring/rebuild.py /path/to/volliq/M1/AN03/frames` on the original stills. Source indices 386 through 490 every eighth frame give local indices 102 through 206. Reference centres use the visible yellow component of the ball, rounded to hundredths of a pixel. They come directly from the withheld images independently of the transfer model. [All 14 measurements](observations.jpg) are in time order, with each crop centred on the rounded measurement and the tick marks outside the ball. The component bounding-box midpoint differs by at most 1.91 pixels.

These are centre estimates for a patterned moving object. Three of the target frames also have class-0 boxes in the distributed labels. Their centres differ from the measurement by about 3.5, 3.9 and 8.6 pixels at local indices 142, 158 and 198. The 18 pixel path tolerance is roughly one ball diameter at these ranges and exceeds the observed localization differences. A uniform guess at even one sample must land within 18√14 pixels to have any chance. Its enclosing square gives a probability below 0.9%.

## Reference solution

1. Track the high moving yellow patch in each panel, ignoring persistent clutter. Fit the arcs on either side of the first reception to estimate the relative clocks. On the local decode the fitted contact times are 48.80, 48.56 and 50.99 in A, B and C.
2. Use the early flights and both ends of each net support as cross-view correspondences. The solver reads the support locations in a 1200-pixel-wide preview starting at native row 320, then converts to native pixels. A pair of linear numerators and a shared linear denominator in the four input coordinates approximate the mapping to C over this region of the court.
3. In B the changes of vertical velocity locate two contacts inside the missing portion of A. The ball on the short middle flight moves almost straight along B's viewing direction. In A it travels across the frame. Motion in B alone therefore understates the horizontal displacement.
4. Estimate A on the incoming and outgoing flights from A1 frames 96–119 and A2 local frames 0–25. Refine centres against the static background to reduce shifts from the spinning colour pattern. Extrapolate the horizontal coordinate and the difference in vertical coordinates between A and B to the two contacts. The difference cancels much of the common acceleration.
5. Between contacts, blend these predicted endpoints with perspective weighting. Under equal gravity, fitted vertical curvatures provide a rough relative magnification estimate. Their ratio is about 1.19. Using B for the vertical residual throughout transfers the observed middle arc. Project the resulting paired observations to C at the requested times.

The weights, gravity approximation and projection model need only recover the sampled image path within tolerance. A full metric 3D solution need not be unique. Calibration choices were developed with access to the withheld images. Only separate isolated sessions contribute blind evidence.

An independent check uses the 60 omitted frames of A, with no C coordinates involved in the comparison. Supply the original AN01 frames directory as a second argument to the rebuild command. This checks the hidden path itself before transfer into C. On the local decode the inferred path in A has 8.94 px RMS across all 60 frames, compared with 134.44 px for straight interpolation. The check suppresses static yellow regions by repeat position. Without this step a sign is picked up at source frames 446 and 447.

## Controls

Run `python authoring/audit.py`. Local results follow.

| Method | Pooled RMS in pixels |
| --- | ---: |
| Centre of frame, no video | 373.08 |
| Last visible position in C | 287.91 |
| Straight interpolation across the A outage | 141.14 |
| Affine transfer after motion recovery | 98.80 |
| Treat all recorder indices as simultaneous | 82.92 |
| Linear extrapolation on the outer flights | 25.91 |
| Quadratic outer flights, uniform progress between contacts | 17.28 |
| Quadratic outer flights, perspective weighting | 12.30 |

The constant-progress variant can narrowly pass. The essential steps here are restoring the separate flights and aligning the cameras. The reference passes with clock lags of 2.0 and 2.5 frames and fails at 1 and 3 frames. The Docker decode gives 10.59 px pooled RMS. In 100 perturbations of net landmarks, local passes number 100, 95 and 85 at independent Gaussian errors of 1, 2 and 4 pixels respectively.
