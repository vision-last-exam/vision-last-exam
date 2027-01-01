## Independent reference

The [native ALMA CO-CAVITY atlas](https://doi.org/10.5281/zenodo.20447959) records all three products under the same CAVITY identifier on the same page. Use all 33 rows classified as detections in [De Daniloff et al., Appendix B, detection column](https://arxiv.org/html/2605.23399v1). The authors require integrated signal to noise above five. The two tentative cases (26668, 49935) and six non-detections (32522, 34439, 40294, 42443, 46746, 48131) are the complete complement. This population was fixed before attempting the links. There is no selection by how well an individual object matches.

Number each file group by its own hash ordering. The reference is the merge by native page identifier. See `authoring/plates.json` for the complete population and crop boxes and `authoring/sources.json` for the two keys.

    C  01 02 03 04 05 06 07 08 09 10 11
    P  23 10 22 08 25 28 07 04 02 14 21
    C  12 13 14 15 16 17 18 19 20 21 22
    P  01 32 15 30 03 11 05 12 27 18 13
    C  23 24 25 26 27 28 29 30 31 32 33
    P  29 16 33 17 31 26 19 24 20 09 06

As a separate integrity check, decode each original raster through its PDF pixel buffer. Identify the channels, spectra and slit views independently by comparison to all 33 source plates at low resolution, excluding the strips containing the original velocity captions in the channel mosaics. They recover three bijections. The spectra and slits agree on every source. The minimum separation of the best and second mean absolute RGB differences is 6.19 levels or more for each of the three product types. This check uses the archive only for reference verification. The solver below has no access to it.

Earlier sheets retained the numerical velocity labels. Their spacing and offset correlate with the location of the vertical steps in the observed spectra, even without the sky emission. The current build empties the 21 original caption boxes on each sheet before resampling, independently reorders both collections and leaves the observational data beneath the plot annotations unavailable as in the source. The physical selection and pairing are unchanged.

## Reconstruction from the anonymous images

A channel image shows a slice of a cube with two spatial axes and one velocity axis. Two different reductions survive in each P image. The spectrum integrates in sky position, whereas the position–velocity diagram retains only a strip through the emission. The slit angle, sky extent and velocity extent differ between galaxies. The raster products are too coarse for exact flux conservation.

1. Extract coloured emission from the 21 panels, suppressing crosses, grey background, text and thin outlines. Make two relative line profiles using area and a green-channel intensity proxy. Digitize the red curve above the zero-flux line, using the green fill to locate the detection. Smooth the finely sampled spectrum by half a channel interval and compare normalized profiles with limited shift and dilation about the relative velocity grid. The sheet spans about 20 channel spacings. The spectrum covers about 600 km/s. Penalize departures from nominal alignment.
2. Estimate the projected major axis of the colour distribution. Also try nearby directions and the velocity gradient. For each proposed strip use Gaussian transverse weighting. Keep the coordinate along the strip and the velocity. Compare these maps to the slit plot after normalizing both axes and checking the direction. The calculation averages brightness and near-support representations as well as a major-axis and a freer search.
3. Combine mean spectral agreement with half the mean slit agreement, reflecting the more limited sky coverage and uncertain direction of the cut. Solve a maximum-weight one-to-one assignment. This is a diagnostic construction on a known archive, not a performance estimate on a held-out sky survey. The weights are heuristic. The robustness checks include alternative weights, changes of smoothing, and different saturation cuts.

## Closest competitor and checks

The best score is 48.27250. Forbid each selected edge in turn and optimize again. Every different permutation must omit at least one such edge. The best competing score is 48.26584 and exchanges C23 and C28. Both show a broad, double-peaked line and an inclined rotation pattern. C23 already has substantial blue-wing emission by channel 6 and strong emission at 7. Its emission bends into a ridge around the centre. P29 has a high left horn and a pronounced bend. C28 has a weaker onset in 6, with more weight in 13 and 14. P26 has its highest peak on the right and a more gradual run of bright knots along the slit. The original plates independently identify C23 as 11248 and C28 as 65887. The gap proves uniqueness for the stated matching score, without implying that arbitrary projections of a gas cube determine it uniquely.

Nearest independent choices give 19/33. With a bijection but only the two spectral proxies, 24 links are correct. The slit representation alone gives 21. Using file size, total coloured area, total brightness or support width gives at most 4. Joint recovery is 33/33 at all tested slit weights from 0.20 through 0.60, for spectral smoothing of 0.42 and 0.58 intervals, and for colour thresholds 32 and 42 in place of 37. Weights of 0.1, two thirds and 1 give 26, 30 and 30 respectively. A major-axis-only joint fit also recovers the solution on these images. The full audit lists every error as (C number, proposed P number, true P number).

## Reproduce

For source processing use PyMuPDF 1.26.5, Pillow 11.3 and NumPy. Put the native-resolution PDF in SOURCE. Plot dimensions and hash order are fixed. The solution and audit require no PDF library or external data.

    python authoring/build.py SOURCE new_build
    python authoring/confirm.py SOURCE
    python solution/infer.py environment/assets
    python authoring/audit.py environment/assets
